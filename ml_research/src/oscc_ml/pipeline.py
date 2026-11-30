"""``oscc-ml uni-run``: the whole university pipeline in one resumable command.

    prepare -> sweep -> train-all -> evaluate -> report -> pack-results

* Every step is skipped when its output is already complete (prepare: same input and settings;
  sweep: chosen_lr.json for this dataset; train-all: completed runs; evaluate: evaluation.json),
  so re-running after a crash, power cut or reboot continues where it stopped.
* Full tracebacks go to ``runs/uni_run.log``; the console shows progress.
* A step that fails stops the steps that depend on it; the summary lists every step as
  done / skipped / failed / not run, with times.
* At start it prints what is already done and where each unfinished part continues
  ("Resuming: ..."); the same command, with no extra flags, continues an interrupted run.
* Ctrl+C or closing the window stops at a safe point; the summary marks the step INTERRUPTED.
* Only one uni-run can run at a time (OS file lock, released automatically if the process dies).
* On Windows the machine is kept awake while the pipeline runs.
"""

from __future__ import annotations

import contextlib
import logging
import os
import sys
import time
import traceback
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import IO, Any

from oscc_ml.paths import EXPORT_DIR_NAME, REPORT_DIR_NAME, RUNS_DIR
from oscc_ml.utils.io import iso, read_json, utc_now

logger = logging.getLogger("oscc_ml")
LOG_NAME = "uni_run.log"
LOCK_NAME = "uni_run.lock"


class AlreadyRunningError(RuntimeError):
    pass


@dataclass
class StepResult:
    name: str
    status: str  # done | skipped | failed | not run
    seconds: float = 0.0
    detail: str = ""


@dataclass
class PipelineOptions:
    raw: Path
    data_root: Path
    runs_dir: Path = RUNS_DIR
    dataset_version: str = "oscc-unified-v1"
    device: str = "auto"
    sweep_epochs: int = 5
    max_tissue_threshold: int | None = None
    # Test-only overrides (make runs non-reportable; never used at the university).
    epochs: int | None = None
    random_init: bool = False
    bootstrap: int = 2000
    latency_warmup: int = 50
    latency_runs: int = 200
    config_dir: Path | None = None
    prepare_kwargs: dict[str, Any] = field(default_factory=dict)
    # Kaggle sessions and the lab's opening hours: stop at a safe point before this time
    # (time.time() seconds), save progress every N minutes (at committed epochs) and at the end.
    stop_at: float | None = None
    progress_out: Path | None = None
    save_progress_every_minutes: float = 20.0


def _try_lock(handle: IO[str]) -> None:
    if sys.platform == "win32":
        import msvcrt

        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


@contextlib.contextmanager
def single_instance(lock_path: Path, wait_seconds: float = 60.0) -> Iterator[None]:
    """Exclusive OS lock on ``lock_path`` (msvcrt on Windows, fcntl elsewhere).

    After a crash or hard kill on Linux, the dead run's DataLoader worker processes (forked, so
    they share the lock) can hold it for a few seconds until they notice their parent is gone;
    the lock is therefore retried for up to ``wait_seconds`` before giving up."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    handle: IO[str] = lock_path.open("a+")
    try:
        deadline = time.monotonic() + wait_seconds
        while True:
            try:
                _try_lock(handle)
                break
            except OSError as exc:
                if time.monotonic() >= deadline:
                    raise AlreadyRunningError(
                        f"another uni-run is already running (lock {lock_path}); wait for it to "
                        "finish or stop it before starting a new one"
                    ) from exc
                print("waiting for a previous uni-run to release its lock ...", flush=True)
                time.sleep(2)
        handle.seek(0)
        handle.truncate()
        handle.write(f"pid {os.getpid()} started {iso(utc_now())}\n")
        handle.flush()
        yield
    finally:
        handle.close()


@contextlib.contextmanager
def keep_awake() -> Iterator[None]:
    """Ask Windows not to sleep while the pipeline runs (no effect elsewhere)."""
    if sys.platform != "win32":
        yield
        return
    import ctypes

    es_continuous, es_system_required = 0x80000000, 0x00000001
    kernel32 = ctypes.windll.kernel32
    kernel32.SetThreadExecutionState(es_continuous | es_system_required)
    try:
        yield
    finally:
        kernel32.SetThreadExecutionState(es_continuous)


def _attach_log(runs_dir: Path) -> logging.Handler:
    handler = logging.FileHandler(runs_dir / LOG_NAME, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger.addHandler(handler)
    if logger.level == logging.NOTSET or logger.level > logging.INFO:
        logger.setLevel(logging.INFO)
    return handler


def _run_step(results: list[StepResult], name: str, action: Callable[[], tuple[str, str]]) -> str:
    """Run one step; record done/skipped/failed/stopped. Returns ok, failed or stopped."""
    from oscc_ml.train import stop

    logger.info("===== step %s: start =====", name)
    started = time.perf_counter()
    try:
        status, detail = action()
    except KeyboardInterrupt:
        if stop.time_limit_reached():
            results.append(
                StepResult(
                    name,
                    "stopped",
                    time.perf_counter() - started,
                    "time limit reached at a safe point; run the same command to continue",
                )
            )
            logger.warning("time limit reached during %s: stopped at a safe point", name)
            return "stopped"
        results.append(
            StepResult(
                name,
                "interrupted",
                time.perf_counter() - started,
                "stopped at a safe point; run the same command to continue",
            )
        )
        raise
    except Exception as exc:
        seconds = time.perf_counter() - started
        logger.error("step %s FAILED: %s\n%s", name, exc, traceback.format_exc())
        lines = [ln.strip() for ln in str(exc).splitlines() if ln.strip()]
        reason = " | ".join(lines[:2])[:200]
        results.append(StepResult(name, "failed", seconds, f"{type(exc).__name__}: {reason}"))
        return "failed"
    seconds = time.perf_counter() - started
    results.append(StepResult(name, status, seconds, detail))
    logger.info("===== step %s: %s (%.0f s) %s =====", name, status, seconds, detail)
    return "ok"


def run_pipeline(options: PipelineOptions) -> list[StepResult]:
    from oscc_ml.data.identity import check_expected
    from oscc_ml.data.prepare import PrepareSettings, prepare, protocol_tiling
    from oscc_ml.data.processed import read_dataset_info
    from oscc_ml.eval.evaluate import evaluate_all
    from oscc_ml.progress import PeriodicSaver
    from oscc_ml.report import build_report
    from oscc_ml.results import pack_results
    from oscc_ml.train import checkpoint, stop
    from oscc_ml.train.sweep import chosen_lr_path, run_sweep
    from oscc_ml.train.train_all import train_all

    runs = options.runs_dir
    runs.mkdir(parents=True, exist_ok=True)
    handler = _attach_log(runs)
    results: list[StepResult] = []
    total_start = time.perf_counter()
    saver: PeriodicSaver | None = None
    locked = False  # the final save runs only if this process held the lock
    if options.stop_at is not None:
        stop.set_deadline(options.stop_at)
        logger.info(
            "time limit: stops at a safe point before %s (local time)",
            datetime.fromtimestamp(options.stop_at).strftime("%Y-%m-%d %H:%M"),
        )
    if options.progress_out is not None:
        saver = PeriodicSaver(
            runs,
            options.progress_out,
            60.0 * options.save_progress_every_minutes,
            options.data_root,
            options.config_dir,
        )
        checkpoint.after_commit.append(saver.maybe_save)
    try:
        with single_instance(runs / LOCK_NAME), keep_awake():
            locked = True
            logger.info(
                "uni-run started: raw=%s data=%s runs=%s", options.raw, options.data_root, runs
            )
            pretrained = not options.random_init
            announce_progress(options)

            def step_prepare() -> tuple[str, str]:
                info_path = options.data_root / "dataset.json"
                before = read_json(info_path).get("created_at") if info_path.is_file() else None
                settings = PrepareSettings(
                    dataset_version=options.dataset_version,
                    tiling=protocol_tiling(options.max_tissue_threshold),
                    **options.prepare_kwargs,
                )
                prepare(options.raw, options.data_root, settings)
                info = read_dataset_info(options.data_root)
                # The real dataset must be exactly the recorded one (any input route; ADR-0005).
                confirmed = check_expected(
                    options.data_root, str(info["dataset_version"]), options.config_dir
                )
                if confirmed:
                    logger.info("prepare: %s", confirmed)
                counts = ", ".join(f"{s} {c['images']} img" for s, c in info["counts"].items())
                # prepare() leaves an identical dataset untouched, so created_at is unchanged
                return ("skipped" if before == info.get("created_at") else "done", counts)

            def step_sweep() -> tuple[str, str]:
                path = chosen_lr_path(runs)
                version = str(read_dataset_info(options.data_root)["dataset_version"])
                if path.is_file():
                    existing = read_json(path)
                    if (
                        existing.get("dataset_version") == version
                        and existing.get("pretrained") == pretrained
                    ):
                        if existing.get("epochs_per_trial") != options.sweep_epochs:
                            logger.warning(
                                "the completed sweep used %s epochs per trial; this command asks "
                                "for %s. Keeping the completed sweep (delete %s to sweep again).",
                                existing.get("epochs_per_trial"),
                                options.sweep_epochs,
                                path,
                            )
                        return "skipped", f"chosen LR {existing['chosen_lr']:g} (already swept)"
                result = run_sweep(
                    options.data_root,
                    runs,
                    epochs=options.sweep_epochs,
                    device=options.device,
                    config_dir=options.config_dir,
                    pretrained=pretrained,
                )
                return "done", f"chosen LR {result['chosen_lr']:g}"

            def step_train() -> tuple[str, str]:
                result = train_all(
                    options.data_root,
                    runs,
                    resume=True,
                    device=options.device,
                    config_dir=options.config_dir,
                    epochs=options.epochs,
                    pretrained=pretrained,
                )
                if result.failed:
                    raise RuntimeError("; ".join(result.failed))
                return "done", f"{len(result.completed)} model(s) trained or already complete"

            def step_evaluate() -> tuple[str, str]:
                done, failed = evaluate_all(
                    runs,
                    data_root=options.data_root,
                    device=options.device,
                    n_bootstrap=options.bootstrap,
                    warmup=options.latency_warmup,
                    latency_runs=options.latency_runs,
                    config_dir=options.config_dir,
                )
                if failed:
                    raise RuntimeError("; ".join(failed))
                return "done", f"{len(done)} run(s) evaluated"

            def step_report() -> tuple[str, str]:
                paths = build_report(runs, runs / REPORT_DIR_NAME)
                return "done", str(paths["markdown"])

            def step_pack() -> tuple[str, str]:
                paths = pack_results(runs, runs / EXPORT_DIR_NAME)
                sizes = ", ".join(
                    f"{p.name} {p.stat().st_size / 2**20:.1f} MB" for p in paths.values()
                )
                return "done", sizes

            plan: list[tuple[str, Callable[[], tuple[str, str]], bool]] = [
                ("prepare", step_prepare, True),
                ("sweep", step_sweep, True),
                ("train-all", step_train, False),
                ("evaluate", step_evaluate, False),
                ("report", step_report, False),
                ("pack-results", step_pack, False),
            ]
            blocked: str | None = None
            for name, action, required in plan:
                if blocked:
                    results.append(StepResult(name, "not run", 0.0, blocked))
                    continue
                outcome = _run_step(results, name, action)
                if outcome == "stopped":
                    blocked = "time limit reached"
                elif outcome == "failed" and required:
                    blocked = "an earlier required step failed"
    finally:
        checkpoint.after_commit.clear()
        stop.set_deadline(None)
        if saver is not None and locked:
            saver.save()  # at the time limit, at the end, after Ctrl+C or a failure
        total = time.perf_counter() - total_start
        write_summary(results, total, runs)
        logger.removeHandler(handler)
        handler.close()
    return results


def _trial_state(run_dir: Path | None, status: str | None, total: int) -> tuple[str, str]:
    """(state, text) for one sweep trial or training run: done / partial / old / new."""
    from oscc_ml.train import checkpoint

    if run_dir is None:
        return "new", "not started"
    if status == "completed":
        return "done", "complete"
    info = read_json(run_dir / "run_info.json")
    if info.get("checkpoint_format") != checkpoint.FORMAT_VERSION:
        return "old", "unfinished, from before checkpoint format 2: starts again"
    record = checkpoint.read_record(run_dir / "checkpoints")
    if record is None:
        return "partial", "started, no epoch saved yet: starts again at epoch 1"
    return "partial", f"continues after epoch {record['epoch']} of {total}"


def _epoch_seconds(runs: Path) -> dict[str, float]:
    """Mean measured seconds per epoch for each architecture (all run folders, sweep included)."""
    import csv

    from oscc_ml.paths import SWEEP_DIR_NAME

    seconds: dict[str, list[float]] = {}
    for info_path in [
        *runs.glob("*/run_info.json"),
        *(runs / SWEEP_DIR_NAME).glob("*/run_info.json"),
    ]:
        log = info_path.parent / "train_log.csv"
        if not log.is_file():
            continue
        arch = str(read_json(info_path).get("architecture"))
        with log.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                with contextlib.suppress(KeyError, ValueError):
                    seconds.setdefault(arch, []).append(float(row["epoch_seconds"]))
    return {arch: sum(v) / len(v) for arch, v in seconds.items() if v}


def _saved_epochs(run_dir: Path | None, status: str | None, total: int) -> int:
    from oscc_ml.train import checkpoint

    if run_dir is None:
        return 0
    if status == "completed":
        return total
    record = checkpoint.read_record(run_dir / "checkpoints")
    return int(record["epoch"]) if record else 0


def _hours(seconds: float) -> str:
    return f"{seconds / 3600:.1f} h"


def progress_lines(options: PipelineOptions) -> list[str]:
    """What is already done and where each unfinished part continues (empty = fresh start)."""
    from oscc_ml.catalog import ALL_ARCHITECTURES, EVALUATION_FILE
    from oscc_ml.config import load_protocol
    from oscc_ml.paths import SWEEP_DIR_NAME
    from oscc_ml.train.runner import find_run
    from oscc_ml.train.sweep import chosen_lr_path

    runs = options.runs_dir
    info_path = options.data_root / "dataset.json"
    if not info_path.is_file() and not (runs / SWEEP_DIR_NAME).is_dir():
        return []
    protocol = load_protocol(options.config_dir)
    version = (
        str(read_json(info_path)["dataset_version"])
        if info_path.is_file()
        else options.dataset_version
    )
    prepared = "dataset present (re-checked; skipped if the input is unchanged)"
    lines = ["prepare:   " + (prepared if info_path.is_file() else "not done")]
    chosen = chosen_lr_path(runs)
    remaining: dict[str, dict[str, int]] = {}  # arch -> {"sweep": epochs, "train": epochs}
    lr: float | None = None
    if chosen.is_file():
        lr = float(read_json(chosen)["chosen_lr"])
        lines.append(f"sweep:     complete, chosen LR {lr:g}")
    else:
        counts = {"done": 0, "partial": 0, "old": 0, "new": 0}
        detail: list[str] = []
        for trial_lr in protocol.optimizer.lr_grid:
            for model in ALL_ARCHITECTURES:
                path, status = find_run(
                    runs / SWEEP_DIR_NAME,
                    architecture=model,
                    seed=protocol.seed,
                    dataset_version=version,
                    purpose="sweep",
                    lr=trial_lr,
                    epochs=options.sweep_epochs,
                )
                state, text = _trial_state(path, status, options.sweep_epochs)
                left = options.sweep_epochs - (
                    0 if state == "old" else _saved_epochs(path, status, options.sweep_epochs)
                )
                remaining.setdefault(model, {"sweep": 0, "train": 0})["sweep"] += left
                counts[state] += 1
                if state in {"partial", "old"}:
                    detail.append(f"           {model} lr={trial_lr:g}: {text}")
        unfinished = counts["partial"] + counts["old"]
        lines.append(
            f"sweep:     {counts['done']} of {sum(counts.values())} trials complete, "
            f"{unfinished} unfinished, {counts['new']} not started"
        )
        lines += detail
    epochs = protocol.training.max_epochs if options.epochs is None else options.epochs
    if lr is None:
        lines.append("train-all: waits for the sweep")
        for model in ALL_ARCHITECTURES:
            remaining.setdefault(model, {"sweep": 0, "train": 0})["train"] = epochs
    else:
        for model in ALL_ARCHITECTURES:
            path, status = find_run(
                runs,
                architecture=model,
                seed=protocol.seed,
                dataset_version=version,
                purpose="train",
                lr=lr,
                epochs=epochs,
            )
            state, text = _trial_state(path, status, epochs)
            done = 0 if state == "old" else _saved_epochs(path, status, epochs)
            remaining.setdefault(model, {"sweep": 0, "train": 0})["train"] = epochs - done
            evaluated = path is not None and (path / EVALUATION_FILE).is_file()
            lines.append(f"train-all: {model}: {text}" + ("; evaluated" if evaluated else ""))
    lines.append("report, pack-results: rebuilt at the end from the run folders")
    lines += _estimate_lines(remaining, _epoch_seconds(runs))
    return lines


def _estimate_lines(remaining: dict[str, dict[str, int]], measured: dict[str, float]) -> list[str]:
    """ESTIMATE of the time left from the measured seconds per epoch on this run's machine(s).
    Training is an upper bound: early stopping usually ends a model sooner."""
    sweep_s = train_s = 0.0
    unknown = []
    for model, left in remaining.items():
        if model not in measured:
            if left["sweep"] or left["train"]:
                unknown.append(model)
            continue
        sweep_s += left["sweep"] * measured[model]
        train_s += left["train"] * measured[model]
    lines = [
        "estimate:  left (from measured s/epoch; training is an upper bound because early "
        f"stopping usually ends sooner): sweep {_hours(sweep_s)}, training <= {_hours(train_s)}"
        + ("" if not unknown else f"; not yet measured: {', '.join(unknown)}"),
        "           measured s/epoch: "
        + (", ".join(f"{m} {v:.0f}" for m, v in sorted(measured.items())) or "none yet"),
    ]
    return lines


def announce_progress(options: PipelineOptions) -> None:
    try:
        lines = progress_lines(options)
    except Exception as exc:  # the summary must never stop the run
        logger.warning("could not summarise earlier progress: %s", exc)
        return
    if not lines:
        text = "Starting a new run (nothing done yet)."
    else:
        head = "Resuming: completed work is kept and skipped; unfinished work continues."
        text = "\n".join([head, *lines])
    print(text, flush=True)
    logger.info(text)


def write_summary(results: list[StepResult], total_seconds: float, runs: Path) -> None:
    lines = ["", "=" * 72, "uni-run summary", "=" * 72]
    for r in results:
        lines.append(f"  {r.name:<13} {r.status.upper():<8} {r.seconds / 60:7.1f} min  {r.detail}")
    hours, rem = divmod(int(total_seconds), 3600)
    lines.append(f"  total time: {hours} h {rem // 60:02d} min")
    failed = [r for r in results if r.status == "failed"]
    if any(r.status == "stopped" for r in results):
        lines.append(
            "  RESULT: STOPPED AT THE TIME LIMIT. Work up to the last saved epoch is kept."
        )
        lines.append("  Run the same command again (next session / next day) to continue.")
    elif any(r.status == "interrupted" for r in results):
        lines.append("  RESULT: INTERRUPTED. Work up to the last saved epoch is kept.")
        lines.append("  Run the same command again to continue where it stopped.")
    elif failed:
        lines.append(f"  RESULT: {len(failed)} step(s) FAILED. Full tracebacks: {runs / LOG_NAME}")
        lines.append("  Fix the cause and run uni_run again: completed work is kept and skipped.")
    else:
        lines.append(
            f"  RESULT: all steps completed. Results to take home: {runs / EXPORT_DIR_NAME}"
        )
    lines.append("=" * 72)
    text = "\n".join(lines)
    print(text, flush=True)
    logger.info(text)
