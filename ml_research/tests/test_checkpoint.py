"""Checkpoint format 2: atomic commits, corrupt/partial-checkpoint fallback, the resume refusals,
runs from before format 2, the stop handlers and the uni-run "Resuming" summary (Part 1)."""

from __future__ import annotations

import json
import logging
import shutil
import threading
import time
from pathlib import Path
from typing import Any

import pytest
import torch
import yaml

from oscc_ml.config import DEFAULT_CONFIG_DIR
from oscc_ml.data.synthetic import write_synthetic_dataset
from oscc_ml.pipeline import PipelineOptions, progress_lines
from oscc_ml.train import checkpoint, runner, stop
from oscc_ml.train.runner import run_training

# --------------------------------------------------------------------------------------------
# Unit level: commits, fallback, best reconciliation
# --------------------------------------------------------------------------------------------


class _Crash(Exception):
    pass


def _state(epoch: int, best_sha: str | None = None) -> dict[str, Any]:
    return {
        "epoch": epoch,
        "finished": False,
        "best_epoch": 1,
        "best_sha256": best_sha,
        "model": {"w": torch.full((4,), float(epoch))},
    }


PROV = {"checkpoint_format": checkpoint.FORMAT_VERSION, "config_hash": "abc"}


def _crash_at(monkeypatch: pytest.MonkeyPatch, point: str) -> None:
    def hook(name: str) -> None:
        if name == point:
            raise _Crash(point)

    monkeypatch.setattr(checkpoint, "fault_hook", hook)


def test_commit_and_load_roundtrip(tmp_path: Path) -> None:
    checkpoint.commit_last(tmp_path, _state(1), PROV)
    checkpoint.commit_last(tmp_path, _state(2), PROV)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["last.pt", "last.pt.json"]
    record = json.loads((tmp_path / "last.pt.json").read_text("utf-8"))
    assert record["epoch"] == 2
    assert record["sha256"] == checkpoint.sha256_file(tmp_path / "last.pt")
    state, notes = checkpoint.load_last(tmp_path, "run")
    assert state is not None
    assert state["epoch"] == 2
    assert notes == []


def test_loading_always_maps_to_cpu(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Regression (main before Part 1): last.pt was loaded with map_location=<cuda device>, which
    moves the saved RNG states to the GPU; torch.set_rng_state then raises TypeError."""
    checkpoint.commit_last(tmp_path, _state(1), PROV)
    seen: list[Any] = []
    real = torch.load

    def spy(*args: Any, **kwargs: Any) -> Any:
        seen.append(kwargs.get("map_location"))
        return real(*args, **kwargs)

    monkeypatch.setattr(checkpoint.torch, "load", spy)
    checkpoint.load_last(tmp_path, "run")
    assert seen == ["cpu"]
    with pytest.raises(TypeError, match="ByteTensor"):
        torch.set_rng_state(torch.get_rng_state().to("meta"))  # what a GPU tensor would do


@pytest.mark.parametrize("point", ["last:tmp_written", "last:rotated", "last:committed"])
def test_a_crash_during_a_commit_never_loses_the_previous_epoch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, point: str
) -> None:
    checkpoint.commit_last(tmp_path, _state(1), PROV)
    _crash_at(monkeypatch, point)
    with pytest.raises(_Crash):
        checkpoint.commit_last(tmp_path, _state(2), PROV)
    monkeypatch.setattr(checkpoint, "fault_hook", checkpoint._no_fault)
    state, notes = checkpoint.load_last(tmp_path, "run")
    assert state is not None
    expected = 2 if point == "last:committed" else 1
    assert state["epoch"] == expected
    if point == "last:rotated":
        assert any("falling back to the previous checkpoint" in n for n in notes)
    # afterwards exactly one committed checkpoint remains, and no temp file
    assert sorted(p.name for p in tmp_path.iterdir()) == ["last.pt", "last.pt.json"]


def test_corrupt_last_falls_back_to_previous_with_a_clear_log_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    checkpoint.commit_last(tmp_path, _state(1), PROV)
    _crash_at(monkeypatch, "last:committed")  # keep last.prev.pt (epoch 1) on disk
    with pytest.raises(_Crash):
        checkpoint.commit_last(tmp_path, _state(2), PROV)
    monkeypatch.setattr(checkpoint, "fault_hook", checkpoint._no_fault)
    data = bytearray((tmp_path / "last.pt").read_bytes())
    data[len(data) // 2] ^= 0xFF
    (tmp_path / "last.pt").write_bytes(bytes(data))
    with caplog.at_level(logging.WARNING, logger="oscc_ml.train"):
        state, notes = checkpoint.load_last(tmp_path, "myrun")
    assert state is not None
    assert state["epoch"] == 1
    assert "does not match its SHA-256 record" in notes[0]
    assert "falling back to the previous checkpoint last.prev.pt (epoch 1)" in caplog.text
    assert not (tmp_path / "last.prev.pt").exists()  # the corrupt file can never become prev
    again, _ = checkpoint.load_last(tmp_path, "myrun")
    assert again is not None
    assert again["epoch"] == 1


def test_truncated_or_unrecorded_checkpoints_are_rejected(tmp_path: Path) -> None:
    checkpoint.commit_last(tmp_path, _state(1), PROV)
    data = (tmp_path / "last.pt").read_bytes()
    (tmp_path / "last.pt").write_bytes(data[: len(data) // 3])  # partial write
    state, notes = checkpoint.load_last(tmp_path, "run")
    assert state is None
    assert "corrupt or partial" in notes[0]
    (tmp_path / "last.pt").write_bytes(data)
    (tmp_path / "last.pt.json").unlink()
    state, notes = checkpoint.load_last(tmp_path, "run")
    assert state is None
    assert "no checksum record" in notes[0]


def test_best_is_staged_then_promoted_and_stale_stages_are_dropped(tmp_path: Path) -> None:
    sha = checkpoint.stage_best(tmp_path, {"state_dict": {"w": torch.ones(2)}, "epoch": 1})
    assert checkpoint.reconcile_best(tmp_path, sha) is None  # promoted from pending
    assert (tmp_path / "best.pt").is_file()
    assert not (tmp_path / "best.pt.pending").exists()
    checkpoint.stage_best(tmp_path, {"state_dict": {"w": torch.zeros(2)}, "epoch": 2})
    assert checkpoint.reconcile_best(tmp_path, sha) is None  # epoch 2 was never committed
    assert not (tmp_path / "best.pt.pending").exists()
    assert checkpoint.sha256_file(tmp_path / "best.pt") == sha
    (tmp_path / "best.pt").write_bytes(b"broken")
    assert "does not match" in str(checkpoint.reconcile_best(tmp_path, sha))


def test_provenance_differences_name_the_changed_setting() -> None:
    config = {
        "architecture": "resnet50",
        "protocol": {"protocol_version": "v1", "training": {"patience": 7}},
        "run": {"dataset_version": "d"},
    }
    saved = checkpoint.provenance(config, "data-1", "aaa", "pp")
    changed = json.loads(json.dumps(config))
    changed["protocol"]["training"]["patience"] = 3
    now = checkpoint.provenance(changed, "data-1", "bbb", "pp")
    problems = checkpoint.provenance_differences(saved, now)
    assert any("protocol.training.patience: 7 -> 3" in p for p in problems)
    assert any("git commit" in p for p in problems)
    assert checkpoint.provenance_differences(saved, saved) == []


# --------------------------------------------------------------------------------------------
# Stop handlers
# --------------------------------------------------------------------------------------------


def _commit_with_a_stop_request(steps: list[str]) -> None:
    with stop.critical():
        stop._request("test")
        stop.check()  # held: inside the commit
        steps.append("committed")


def test_a_stop_request_is_held_during_a_commit() -> None:
    steps: list[str] = []
    with stop.handlers(), pytest.raises(stop.StopRequested):
        _commit_with_a_stop_request(steps)
    assert steps == ["committed"]  # the commit finished before the stop took effect


def _training_loop() -> None:
    for _ in range(1000):
        time.sleep(0.01)
        stop.check()


def test_console_close_stops_at_the_next_safe_point() -> None:
    """Window close (Windows CTRL_CLOSE_EVENT) arrives on another thread; the loop stops at its
    next check and the handler waits until the interruption has been recorded."""
    with stop.handlers():
        result: dict[str, Any] = {}
        thread = threading.Thread(
            target=lambda: result.setdefault("handled", stop.console_event(stop.CTRL_CLOSE_EVENT))
        )
        started = time.perf_counter()
        thread.start()
        with pytest.raises(stop.StopRequested, match="console window closed"):
            _training_loop()
        stop.acknowledge()
        thread.join(5)
        assert result["handled"] is True
        assert time.perf_counter() - started < stop.CLOSE_GRACE_SECONDS
        assert stop.console_event(stop.CTRL_C_EVENT) is False  # Ctrl+C goes to Python's handler


# --------------------------------------------------------------------------------------------
# Run level (CPU, random init, tiny synthetic data)
# --------------------------------------------------------------------------------------------

MODEL = "efficientnet_b0"


@pytest.fixture(scope="module")
def config_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("configs")
    for path in DEFAULT_CONFIG_DIR.glob("*.yaml"):
        shutil.copy(path, folder / path.name)
    protocol = yaml.safe_load((folder / "protocol.yaml").read_text("utf-8"))
    protocol["optimizer"]["lr_grid"] = [1.0e-4, 1.0e-3]
    protocol["data"]["num_workers"] = 0
    (folder / "protocol.yaml").write_text(yaml.safe_dump(protocol), "utf-8")
    return folder


@pytest.fixture(scope="module")
def data_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return write_synthetic_dataset(
        tmp_path_factory.mktemp("data"),
        (8, 8, 8),
        seed=5,
        patches_per_image=(1, 2),
        dataset_version="synthetic-ckpt",
    )


def _kwargs(config_dir: Path, data_root: Path, **extra: Any) -> dict[str, Any]:
    return {
        "smoke": False,
        "data_root": data_root,
        "device": "cpu",
        "config_dir": config_dir,
        "purpose": "train",
        "lr": 1e-3,
        "lr_source": "test",
        "epochs": 3,
        "pretrained": False,
        **extra,
    }


@pytest.fixture(scope="module")
def reference(tmp_path_factory: pytest.TempPathFactory, config_dir: Path, data_root: Path) -> Path:
    return run_training(
        MODEL, runs_dir=tmp_path_factory.mktemp("ref"), **_kwargs(config_dir, data_root)
    )


def _interrupt(
    runs: Path, config_dir: Path, data_root: Path, point: str, count: int, **extra: Any
) -> Path:
    calls = {"n": 0}

    def hook(name: str) -> None:
        if name == point:
            calls["n"] += 1
            if calls["n"] == count:
                raise KeyboardInterrupt

    checkpoint.fault_hook = hook
    try:
        with pytest.raises(KeyboardInterrupt):
            run_training(MODEL, runs_dir=runs, **_kwargs(config_dir, data_root, **extra))
    finally:
        checkpoint.fault_hook = checkpoint._no_fault
    (run_dir,) = [p for p in runs.iterdir() if p.is_dir()]
    return run_dir


def _same_results(a: Path, b: Path) -> None:
    assert (a / "checkpoints/best.pt").read_bytes() == (b / "checkpoints/best.pt").read_bytes()
    for name in ("val_patches.csv", "val_images.csv"):
        assert (a / "predictions" / name).read_bytes() == (b / "predictions" / name).read_bytes()
    states = [
        checkpoint.training_state_digest(
            torch.load(d / "checkpoints/last.pt", map_location="cpu", weights_only=False)
        )
        for d in (a, b)
    ]
    assert states[0] == states[1]


@pytest.mark.slow
def test_corrupt_checkpoint_falls_back_and_the_result_is_identical(
    tmp_path: Path, config_dir: Path, data_root: Path, reference: Path
) -> None:
    run_dir = _interrupt(tmp_path, config_dir, data_root, "last:committed", 2)
    ckpt = run_dir / "checkpoints"
    assert (ckpt / "last.prev.pt").is_file()  # stopped before the old one was deleted
    (ckpt / "last.pt").write_bytes((ckpt / "last.pt").read_bytes()[:1000])  # corrupt it
    resumed = run_training(MODEL, runs_dir=tmp_path, resume=True, **_kwargs(config_dir, data_root))
    assert resumed == run_dir
    _same_results(resumed, reference)
    events = (run_dir / "events.jsonl").read_text("utf-8")
    assert "falling back to the previous checkpoint last.prev.pt (epoch 1)" in events
    epochs = (run_dir / "observations" / "epochs.jsonl").read_text("utf-8").splitlines()
    assert [json.loads(x)["epoch"] for x in epochs] == [1, 2, 3]


@pytest.mark.slow
def test_no_usable_checkpoint_restarts_from_epoch_one(
    tmp_path: Path, config_dir: Path, data_root: Path, reference: Path
) -> None:
    run_dir = _interrupt(tmp_path, config_dir, data_root, "validated", 3)
    ckpt = run_dir / "checkpoints"
    (ckpt / "last.pt").write_bytes(b"garbage")
    resumed = run_training(MODEL, runs_dir=tmp_path, resume=True, **_kwargs(config_dir, data_root))
    _same_results(resumed, reference)
    assert "restarted_from_epoch_1" in (run_dir / "events.jsonl").read_text("utf-8")
    # the records of the two epochs trained before are kept, not lost or duplicated
    discarded = (run_dir / "observations" / "discarded_epochs.jsonl").read_text("utf-8")
    assert [json.loads(x)["record"]["epoch"] for x in discarded.splitlines()] == [1, 2]
    epochs = (run_dir / "observations" / "epochs.jsonl").read_text("utf-8").splitlines()
    assert [json.loads(x)["epoch"] for x in epochs] == [1, 2, 3]


@pytest.mark.slow
def test_resume_is_refused_when_config_commit_or_dataset_changed(
    tmp_path: Path, config_dir: Path, data_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run_dir = _interrupt(tmp_path / "runs", config_dir, data_root, "validated", 2)
    before = {p.name: p.read_bytes() for p in (run_dir / "checkpoints").iterdir()}
    info_before = (run_dir / "run_info.json").read_bytes()

    changed = tmp_path / "changed"
    shutil.copytree(config_dir, changed)
    protocol = yaml.safe_load((changed / "protocol.yaml").read_text("utf-8"))
    protocol["training"]["early_stopping"]["patience"] = 3
    (changed / "protocol.yaml").write_text(yaml.safe_dump(protocol), "utf-8")
    with pytest.raises(checkpoint.ResumeRefusedError) as refused:
        run_training(MODEL, runs_dir=tmp_path / "runs", resume=True, **_kwargs(changed, data_root))
    message = str(refused.value)
    assert "protocol.training.early_stopping.patience: 7 -> 3" in message
    assert "move the folder" in message

    real = runner.git_state
    monkeypatch.setattr(runner, "git_state", lambda d: {**real(d), "git_commit": "0" * 40})
    with pytest.raises(checkpoint.ResumeRefusedError, match="git commit"):
        run_training(
            MODEL, runs_dir=tmp_path / "runs", resume=True, **_kwargs(config_dir, data_root)
        )
    monkeypatch.setattr(runner, "git_state", real)

    other = tmp_path / "data2"
    shutil.copytree(data_root, other)
    info = json.loads((other / "dataset.json").read_text("utf-8"))
    info["note"] = "prepared again with different input"
    (other / "dataset.json").write_text(json.dumps(info), "utf-8")
    with pytest.raises(checkpoint.ResumeRefusedError, match="dataset content"):
        run_training(MODEL, runs_dir=tmp_path / "runs", resume=True, **_kwargs(config_dir, other))

    # nothing was touched by the refusals
    assert {p.name: p.read_bytes() for p in (run_dir / "checkpoints").iterdir()} == before
    assert (run_dir / "run_info.json").read_bytes() == info_before


def _make_format_1(run_dir: Path) -> None:
    """Turn a run folder into what the code before Part 1 wrote: no checkpoint_format/provenance
    in run_info.json, last.pt without a record, no events."""
    info = json.loads((run_dir / "run_info.json").read_text("utf-8"))
    for key in ("checkpoint_format", "provenance"):
        info.pop(key)
    (run_dir / "run_info.json").write_text(json.dumps(info), "utf-8")
    (run_dir / "checkpoints" / "last.pt.json").unlink(missing_ok=True)
    (run_dir / "events.jsonl").unlink(missing_ok=True)


@pytest.mark.slow
def test_unfinished_runs_from_before_format_2_are_set_aside_and_restarted(
    tmp_path: Path, config_dir: Path, data_root: Path, reference: Path
) -> None:
    old = _interrupt(tmp_path, config_dir, data_root, "validated", 2)
    _make_format_1(old)
    new = run_training(MODEL, runs_dir=tmp_path, resume=True, **_kwargs(config_dir, data_root))
    assert new != old
    assert not old.exists()
    moved = tmp_path / "superseded" / old.name
    assert "written before checkpoint format 2" in (moved / "SUPERSEDED.md").read_text("utf-8")
    assert (moved / "train_log.csv").is_file()  # its logs are kept
    _same_results(new, reference)


@pytest.mark.slow
def test_completed_sweep_trials_from_before_format_2_are_kept_and_cleaned(
    tmp_path: Path, config_dir: Path, data_root: Path
) -> None:
    kwargs = _kwargs(config_dir, data_root, purpose="sweep", lr=1e-4, lr_source="sweep grid")
    kwargs["epochs"] = 1
    trial = run_training(MODEL, runs_dir=tmp_path, **kwargs)
    info = json.loads((trial / "run_info.json").read_text("utf-8"))
    assert not (trial / "checkpoints").exists()
    assert set(info["removed_checkpoints"]) >= {"best.pt", "last.pt"}
    # rebuild old-format checkpoints (as main left them) and drop the format markers
    (trial / "checkpoints").mkdir()
    torch.save({"state_dict": {"w": torch.ones(3)}, "epoch": 1}, trial / "checkpoints/best.pt")
    torch.save({"model": {}, "epoch": 1, "finished": True}, trial / "checkpoints/last.pt")
    info.pop("removed_checkpoints")
    (trial / "run_info.json").write_text(json.dumps(info), "utf-8")
    _make_format_1(trial)
    again = run_training(MODEL, runs_dir=tmp_path, resume=True, **kwargs)
    assert again == trial  # completed work is never redone
    info = json.loads((trial / "run_info.json").read_text("utf-8"))
    assert not (trial / "checkpoints").exists()
    assert info["removed_checkpoints"]["last.pt"]["training_state_sha256"] is None
    assert len(info["removed_checkpoints"]["best.pt"]["file_sha256"]) == 64


@pytest.mark.slow
def test_resuming_summary_says_where_each_part_continues(
    tmp_path: Path, config_dir: Path, data_root: Path
) -> None:
    runs = tmp_path / "runs"
    kwargs = _kwargs(config_dir, data_root, purpose="sweep", lr=1e-4, lr_source="sweep grid")
    kwargs["epochs"] = 2
    _interrupt(
        runs / "sweep",
        config_dir,
        data_root,
        "validated",
        2,
        **{
            k: v
            for k, v in kwargs.items()
            if k not in {"smoke", "data_root", "device", "config_dir"}
        },
    )
    options = PipelineOptions(
        raw=tmp_path / "raw.zip",
        data_root=data_root,
        runs_dir=runs,
        device="cpu",
        sweep_epochs=2,
        config_dir=config_dir,
    )
    text = "\n".join(progress_lines(options))
    assert "sweep:     0 of 8 trials complete, 1 unfinished, 7 not started" in text
    assert f"{MODEL} lr=0.0001: continues after epoch 1 of 2" in text
    assert "train-all: waits for the sweep" in text
    empty = PipelineOptions(
        raw=tmp_path / "r", data_root=tmp_path / "none", runs_dir=tmp_path / "x"
    )
    assert progress_lines(empty) == []
