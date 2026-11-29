"""One training run, end to end, written to a run folder.

Folder name: ``<UTC timestamp>_<model>_<seed>`` (sweep runs add ``_lr<value>`` and live in
``runs/sweep/``). Contents:

    config.resolved.yaml     protocol + architecture + the settings this run actually used
    run_info.json            status, purpose, protocol compliance and deviations, git state,
                             dataset_version, timings, peak GPU memory, command
    environment.json         python/torch/torchvision/transformers/CUDA versions, GPU names
    run.log                  console log of the run
    train_log.csv            one row per epoch, including seconds per epoch
    checkpoints/best.pt      best checkpoint by validation image-level AUC
    checkpoints/last.pt      full training state after the latest epoch (for --resume)
    predictions/val_*.csv    validation predictions per patch and per image
    predictions/test_*.csv   test predictions (not for sweep runs: the sweep never sees test)
    metrics.json             metrics at the uncalibrated 0.5 threshold; ``evaluate`` adds the
                             calibrated threshold, bootstrap CIs and cost (evaluation.json)
"""

from __future__ import annotations

import json
import logging
import os
import sys
import tempfile
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

import torch
import yaml

from oscc_ml import __version__, journal
from oscc_ml.config import ResolvedConfig, resolve
from oscc_ml.data.datasets import EvalTransform, TrainTransform
from oscc_ml.data.identity import dataset_identity
from oscc_ml.data.processed import MemmapPatchDataset, read_dataset_info
from oscc_ml.data.synthetic import SYNTHETIC_DATASET_VERSION, write_synthetic_dataset
from oscc_ml.eval.metrics import aggregate_to_images, binary_metrics
from oscc_ml.models.factory import (
    DISPLAY_NAME,
    FAMILY,
    WEIGHTS_SOURCE,
    attention_implementation,
    build_model,
    parameter_count,
)
from oscc_ml.paths import ML_ROOT, SUPERSEDED_DIR_NAME
from oscc_ml.preprocess import PREPROCESS_VERSION
from oscc_ml.runinfo import environment_info, git_state
from oscc_ml.train import checkpoint, stop, trainer
from oscc_ml.train.trainer import epoch_generator, make_loader, predict, train
from oscc_ml.utils.io import iso, read_json, utc_now, write_json
from oscc_ml.utils.seeding import seed_everything

# Calibration of tau on validation happens in `oscc-ml evaluate`. metrics.json uses this fixed
# value and says so.
UNCALIBRATED_THRESHOLD = 0.5
Purpose = Literal["smoke", "sweep", "train"]
logger = logging.getLogger("oscc_ml.train")


class DatasetUnavailableError(RuntimeError):
    """Raised when a non-smoke run has no prepared dataset to read."""


def resolve_device(requested: str, smoke: bool) -> torch.device:
    if smoke:
        if requested not in {"auto", "cpu"}:
            raise ValueError("smoke runs are CPU-only (ADR-0001 G-e); use --device cpu or auto")
        return torch.device("cpu")
    if requested == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if requested == "cuda" and not torch.cuda.is_available():
        raise ValueError("--device cuda requested but CUDA is not available")
    return torch.device(requested)


def lr_tag(lr: float) -> str:
    return f"{lr:.0e}".replace("e-0", "e-")


def new_run_dir(runs_dir: Path, name: str, now: datetime) -> Path:
    base = f"{now.strftime('%Y%m%dT%H%M%SZ')}_{name}"
    candidate, n = runs_dir / base, 1
    while candidate.exists():  # two runs in the same second never share a folder
        candidate = runs_dir / f"{base}-{n}"
        n += 1
    candidate.mkdir(parents=True)
    return candidate


def find_run(
    runs_dir: Path,
    *,
    architecture: str,
    seed: int,
    dataset_version: str,
    purpose: Purpose,
    lr: float,
    epochs: int,
) -> tuple[Path | None, str | None]:
    """Latest run folder matching these settings and its status, or (None, None)."""
    if not runs_dir.is_dir():
        return None, None
    matches = []
    for info_path in runs_dir.glob("*/run_info.json"):
        try:
            info = read_json(info_path)
        except (OSError, json.JSONDecodeError):
            continue
        if (
            info.get("architecture") == architecture
            and info.get("seed") == seed
            and info.get("dataset_version") == dataset_version
            and info.get("purpose") == purpose
            and info.get("lr") == lr
            and info.get("epochs") == epochs
        ):
            matches.append((info_path.parent.name, info_path.parent, info.get("status")))
    if not matches:
        return None, None
    _, path, status = max(matches)
    return path, status


class _RunLog:
    """Mirror log records into ``run_dir/run.log`` for the duration of a run."""

    def __init__(self, run_dir: Path) -> None:
        self.handler = logging.FileHandler(run_dir / "run.log", encoding="utf-8")
        self.handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))

    def __enter__(self) -> None:
        logging.getLogger("oscc_ml").addHandler(self.handler)

    def __exit__(self, *exc: object) -> None:
        logging.getLogger("oscc_ml").removeHandler(self.handler)
        self.handler.close()


def run_training(
    model_name: str,
    *,
    smoke: bool,
    runs_dir: Path,
    data_root: Path | None = None,
    seed: int | None = None,
    device: str = "auto",
    config_dir: Path | None = None,
    purpose: Purpose | None = None,
    lr: float | None = None,
    lr_source: str | None = None,
    epochs: int | None = None,
    batch_size: int | None = None,
    pretrained: bool | None = None,
    resume: bool = False,
) -> Path:
    """Execute (or resume) one run and return its folder. Failures are recorded, then raised."""
    torch_device = resolve_device(device, smoke)
    # ignore_cleanup_errors: on Windows a memmap may still be open when the folder is removed.
    with tempfile.TemporaryDirectory(prefix="oscc-smoke-", ignore_cleanup_errors=True) as tmp:
        if smoke:
            from oscc_ml.config import load_protocol

            smoke_cfg = load_protocol(config_dir).smoke
            data_root = write_synthetic_dataset(
                Path(tmp),
                smoke_cfg.split,
                seed=42 if seed is None else seed,
                dataset_version=SYNTHETIC_DATASET_VERSION,
            )
        if data_root is None or not (data_root / "dataset.json").is_file():
            raise DatasetUnavailableError(
                f"No prepared dataset at {data_root}. Run `oscc-ml prepare` (Phase R1) or pass "
                "--data-root; use --smoke for the pipeline check."
            )
        dataset_info = read_dataset_info(data_root)
        cfg = resolve(
            model_name,
            smoke=smoke,
            seed=seed,
            device=str(torch_device),
            dataset_version=str(dataset_info["dataset_version"]),
            directory=config_dir,
            purpose=purpose,
            lr=lr,
            lr_source=lr_source,
            epochs=epochs,
            batch_size=batch_size,
            pretrained=pretrained,
        )
        return _execute(cfg, data_root, runs_dir, torch_device, resume, dataset_info)


def _checkpoint_present(run_dir: Path) -> bool:
    ckpt = run_dir / "checkpoints"
    return (ckpt / checkpoint.LAST).is_file() or (ckpt / checkpoint.LAST_PREV).is_file()


def supersede(run_dir: Path, reason: str) -> Path:
    """Move a run folder that will not be continued to ``<runs>/superseded/`` with the reason.

    Its logs stay available (they are packed with the results); training starts again in a new
    folder. Used for unfinished runs written before checkpoint format 2, which carry no
    provenance (config hash, commit, dataset) to check.
    """
    target_root = run_dir.parent / SUPERSEDED_DIR_NAME
    target_root.mkdir(exist_ok=True)
    target, n = target_root / run_dir.name, 1
    while target.exists():
        target = target_root / f"{run_dir.name}-{n}"
        n += 1
    (run_dir / "SUPERSEDED.md").write_text(
        f"# Superseded run\n\nMoved here on {iso(utc_now())}: {reason}.\n", "utf-8"
    )
    os.replace(run_dir, target)
    logger.warning("%s: %s; moved to %s and starting it again", run_dir.name, reason, target)
    return target


def cleanup_sweep_checkpoints(run_dir: Path) -> None:
    """A finished sweep trial keeps its metrics and logs; its checkpoints are deleted after their
    digests are recorded in run_info.json (``removed_checkpoints``)."""
    ckpt = run_dir / "checkpoints"
    if not ckpt.is_dir():
        return
    info = read_json(run_dir / "run_info.json")
    digests = checkpoint.remove_checkpoints(ckpt)
    if digests:
        info["removed_checkpoints"] = {
            **digests,
            "removed_at": iso(utc_now()),
            "reason": "sweep trial finished; only its metrics and logs are kept",
        }
        write_json(run_dir / "run_info.json", info)
    checkpoint.delete_folder(ckpt)


PLATFORM_KEYS = (
    "platform",
    "machine",
    "gpu_names",
    "python",
    "torch",
    "torchvision",
    "transformers",
    "cuda_version",
    "cudnn_version",
)


def _record_platform_change(run_dir: Path, info: dict[str, Any], device: torch.device) -> None:
    """A run continued on another machine (e.g. Kaggle T4 -> lab GPU) is valid but not bit-identical
    to a run on one GPU type: record it, never refuse for that reason."""
    now = {k: environment_info(device).get(k) for k in PLATFORM_KEYS}
    history = info.get("environments")
    if not history:
        first = (
            read_json(run_dir / "environment.json")
            if (run_dir / "environment.json").is_file()
            else {}
        )
        history = [{k: first.get(k) for k in PLATFORM_KEYS}]
    before = history[-1]
    if before != now:
        changed = {k: [before.get(k), now[k]] for k in PLATFORM_KEYS if before.get(k) != now[k]}
        trainer.record_event(
            run_dir,
            "platform_changed",
            changed=changed,
            detail="continued on a different machine/GPU/library build ("
            + "; ".join(f"{k}: {a} -> {b}" for k, (a, b) in changed.items())
            + "). Results stay valid under the same protocol but are not bit-identical to a run "
            "on a single GPU type",
        )
        logger.warning("%s: continuing on a different platform: %s", run_dir.name, changed)
        history = [*history, now]
    info["environments"] = history


def _execute(
    cfg: ResolvedConfig,
    data_root: Path,
    runs_dir: Path,
    device: torch.device,
    resume: bool,
    dataset_info: dict[str, Any],
) -> Path:
    protocol, run = cfg.protocol, cfg.run
    git = git_state(ML_ROOT)
    prov = checkpoint.provenance(
        cfg.model_dump(mode="json"),
        dataset_identity(data_root, dataset_info),
        str(git["git_commit"]),
        PREPROCESS_VERSION,
    )
    existing, status = (None, None)
    if resume:
        existing, status = find_run(
            runs_dir,
            architecture=cfg.architecture,
            seed=run.seed,
            dataset_version=run.dataset_version,
            purpose=run.purpose,
            lr=run.lr,
            epochs=run.epochs,
        )
        if existing is not None and status == "completed":
            logger.info("%s: already completed in %s, skipping", cfg.architecture, existing.name)
            if run.purpose == "sweep":
                cleanup_sweep_checkpoints(existing)
            # a stop between "completed" and the journal leaves it missing or stale: rebuild it
            journal.safely(journal.write_run_journal, existing)
            return existing
        stop.check_deadline()  # past the time limit: do not start or continue another run
        if existing is not None:
            saved_info = read_json(existing / "run_info.json")
            if saved_info.get("checkpoint_format") != checkpoint.FORMAT_VERSION:
                supersede(
                    existing,
                    f"unfinished (status {status!r}) and written before checkpoint format "
                    f"{checkpoint.FORMAT_VERSION}, with no config/commit/dataset record to check, "
                    "so it is not resumed",
                )
                existing = None
            else:
                saved = dict(saved_info.get("provenance") or {})
                resolved = existing / "config.resolved.yaml"
                if resolved.is_file():  # the full config, so a refusal names each changed value
                    saved["config"] = yaml.safe_load(resolved.read_text("utf-8"))
                problems = checkpoint.provenance_differences(saved, prov)
                if problems:
                    raise checkpoint.ResumeRefusedError(
                        checkpoint.refusal_message(existing, problems)
                    )

    started = utc_now()
    if existing is not None:
        run_dir = existing
        info = read_json(run_dir / "run_info.json")
        info["resumed_at"] = [*info.get("resumed_at", []), iso(started)]
        info.pop("error", None)
        info.pop("traceback", None)
        if not _checkpoint_present(run_dir):
            logger.info("%s: no checkpoint was saved yet; starting at epoch 1", run_dir.name)
    else:
        name = f"{cfg.architecture}_{run.seed}"
        if run.purpose == "sweep":
            name += f"_lr{lr_tag(run.lr)}"
        run_dir = new_run_dir(runs_dir, name, started)
        info = {
            "architecture": cfg.architecture,
            "display_name": DISPLAY_NAME.get(cfg.architecture),
            "family": FAMILY.get(cfg.architecture),
            "weights": WEIGHTS_SOURCE.get(cfg.architecture) if run.pretrained else "random",
            "seed": run.seed,
            "purpose": run.purpose,
            "smoke": run.smoke,
            "lr": run.lr,
            "lr_source": run.lr_source,
            "epochs": run.epochs,
            "batch_size": run.batch_size,
            "protocol_compliant": run.protocol_compliant,
            "deviations": list(run.deviations),
            "reportable": run.purpose == "train" and run.protocol_compliant,
            "dataset_version": run.dataset_version,
            "data_root": str(data_root) if not run.smoke else "temporary synthetic data",
            "protocol_version": protocol.protocol_version,
            "preprocess_version": PREPROCESS_VERSION,
            "oscc_ml_version": __version__,
            "amp_active": protocol.training.amp and device.type == "cuda",
            "started_at": iso(started),
            "command": sys.argv,
            "checkpoint_format": checkpoint.FORMAT_VERSION,
            "provenance": {k: v for k, v in prov.items() if k != "config"},
            **git,
        }
        (run_dir / "config.resolved.yaml").write_text(
            yaml.safe_dump(cfg.model_dump(mode="json"), sort_keys=False), "utf-8"
        )
        write_json(run_dir / "environment.json", environment_info(device))
    info["status"] = "running"
    write_json(run_dir / "run_info.json", info)
    if existing is None:
        trainer.record_event(run_dir, "started", git_commit=git["git_commit"])
    else:
        _record_platform_change(run_dir, info, device)
        if not _checkpoint_present(run_dir):
            trainer.record_event(
                run_dir, "restarted_from_epoch_1", reason="stopped before the first epoch was saved"
            )

    progress: dict[str, Any] = {}
    with _RunLog(run_dir), stop.handlers():
        try:
            _train_and_predict(
                cfg, data_root, run_dir, device, info, existing is not None, prov, progress
            )
        except KeyboardInterrupt:
            interruption = {
                "at": iso(utc_now()),
                "during_epoch": progress.get("interrupted_epoch", progress.get("epoch")),
                "last_saved_epoch": progress.get("last_saved_epoch"),
                "reason": progress.get("reason") or stop.reason() or "Ctrl+C",
            }
            info.update(
                status="interrupted",
                stopped_at=interruption["at"],
                interruptions=[*info.get("interruptions", []), interruption],
            )
            write_json(run_dir / "run_info.json", info)
            stop.acknowledge()
            raise
        except BaseException as exc:
            info.update(
                status="failed",
                stopped_at=iso(utc_now()),
                error=f"{type(exc).__name__}: {exc}",
                traceback=traceback.format_exc(),
            )
            write_json(run_dir / "run_info.json", info)
            logger.exception("%s failed", cfg.architecture)
            raise
    trainer.record_event(run_dir, "completed")
    checkpoint.fault_point("run:completed")
    if run.purpose == "sweep":
        cleanup_sweep_checkpoints(run_dir)
    journal.safely(journal.write_run_journal, run_dir)
    return run_dir


def _train_and_predict(
    cfg: ResolvedConfig,
    data_root: Path,
    run_dir: Path,
    device: torch.device,
    info: dict[str, Any],
    resume: bool,
    prov: dict[str, Any] | None = None,
    progress: dict[str, Any] | None = None,
) -> None:
    protocol, run = cfg.protocol, cfg.run
    seed_everything(run.seed, run.deterministic)
    norm = protocol.data.normalization
    train_ds = MemmapPatchDataset(data_root, "train", TrainTransform(protocol.augmentation, norm))
    val_ds = MemmapPatchDataset(data_root, "val", EvalTransform(norm))

    model = build_model(cfg.architecture, pretrained=run.pretrained)
    info["attention_implementation"] = attention_implementation(model)
    result = train(
        model,
        cfg,
        train_ds,
        val_ds,
        device,
        run_dir,
        {
            "architecture": cfg.architecture,
            "preprocess_version": PREPROCESS_VERSION,
            "protocol_version": protocol.protocol_version,
            "dataset_version": run.dataset_version,
        },
        resume=resume,
        prov=prov,
        progress=progress,
    )

    state = torch.load(run_dir / "checkpoints" / "best.pt", map_location=device, weights_only=True)
    model.load_state_dict(state["state_dict"])
    use_amp = bool(info["amp_active"])
    predictions_dir = run_dir / "predictions"
    predictions_dir.mkdir(exist_ok=True)
    metrics: dict[str, Any] = {
        "architecture": cfg.architecture,
        "seed": run.seed,
        "purpose": run.purpose,
        "smoke": run.smoke,
        "dataset_version": run.dataset_version,
        "parameter_count": parameter_count(model),
        "best_epoch": result.best_epoch,
        "best_val_auc_image": result.best_val_auc,
        "epochs_run": result.epochs_run,
        "stopped_early": result.stopped_early,
        "training_time_seconds": round(result.training_seconds, 3),
        "mean_epoch_seconds": (
            round(sum(r["epoch_seconds"] for r in result.history) / len(result.history), 3)
            if result.history
            else None
        ),
        "peak_gpu_memory_train_mb": result.peak_gpu_memory_mb,
        "decision_threshold": UNCALIBRATED_THRESHOLD,
        "threshold_note": "fixed 0.5, uncalibrated; see evaluation.json for tau from validation",
        "primary_unit": "image (mean of patch probabilities)",
    }
    # Training never opens the test split (audit M2): test predictions are made by
    # `oscc-ml evaluate` from checkpoints/best.pt. Only validation predictions are written here.
    metrics["test_predictions"] = "made by `oscc-ml evaluate` from checkpoints/best.pt"
    for split in ("val",):
        dataset = val_ds
        loader = make_loader(
            dataset, run.batch_size, False, run.num_workers, epoch_generator(run.seed, 0)
        )
        patches, _ = predict(model, loader, dataset, device, use_amp)
        images = aggregate_to_images(patches)
        patches.to_csv(predictions_dir / f"{split}_patches.csv", index=False)
        images.to_csv(predictions_dir / f"{split}_images.csv", index=False)
        metrics[split] = {
            "image": binary_metrics(
                images["label"].tolist(),
                images["oscc_probability"].tolist(),
                UNCALIBRATED_THRESHOLD,
            ),
            "patch": binary_metrics(
                patches["label"].tolist(),
                patches["oscc_probability"].tolist(),
                UNCALIBRATED_THRESHOLD,
            ),
        }
    write_json(run_dir / "metrics.json", metrics)
    info.update(
        status="completed",
        finished_at=iso(utc_now()),
        peak_gpu_memory_train_mb=result.peak_gpu_memory_mb,
        training_time_seconds=round(result.training_seconds, 3),
    )
    write_json(run_dir / "run_info.json", info)
