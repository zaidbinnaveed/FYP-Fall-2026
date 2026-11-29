"""Kill tests (Part 1): stop the pipeline at many points, re-run the same command, and prove the
final results are byte-identical to an uninterrupted run.

Settings are the CPU smoke settings of ``configs/protocol.yaml`` (batch 8, 2 DataLoader workers,
strict deterministic algorithms, random init, synthetic images) applied to the uni-run sequence
sweep -> train-all -> evaluate for ResNet50 in every kill scenario; the ViT is checked in one
scenario (Ctrl+C mid-epoch during a training run). Every interruption runs in a subprocess
(``resume_driver.py``) so a hard kill is a real process kill with no clean-up.

Compared between the interrupted and the uninterrupted run:
* chosen LR and the sweep's validation-AUC table;
* every sweep trial's best.pt (file and tensors) and last.pt training state, from the digests
  recorded before the trial's checkpoints were deleted;
* every training run's best.pt (file and tensors) and last.pt training state (model, optimizer,
  scheduler, scaler, epoch, global step, early stopping, RNG states);
* tau, validation and test predictions, test metrics with CIs, per magnification and outcomes.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
import torch
import yaml

from oscc_ml.config import DEFAULT_CONFIG_DIR
from oscc_ml.data.synthetic import write_synthetic_dataset
from oscc_ml.train import checkpoint

pytestmark = pytest.mark.slow

MODELS = ["resnet50"]
DRIVER = Path(__file__).with_name("resume_driver.py")
FINGERPRINT = Path(__file__).parents[1] / "scripts" / "audit" / "m2_fingerprint.py"

# Planned interruptions, in order. Each must really happen (checked in kills.log).
KILLS = [
    # ResNet50, 2 sweep trials x 2 epochs, then training 2 epochs; 3 training batches per epoch.
    # The order guarantees that every kill lands where its comment says.
    "sweep/batch:2:sigint",  # real Ctrl+C mid-epoch 1 of trial 1 (nothing saved yet)
    "sweep/batch:5:hard",  # power cut mid-epoch 2 of trial 1 (epoch 1 saved)
    "sweep/last:rotated:1:hard",  # mid-commit: old last.pt moved aside, new not in place
    "sweep/best:staged:1:hard",  # new best staged, its last.pt never committed
    "sweep/run:completed:1:hard",  # trial finished, checkpoints not yet cleaned up
    "train/batch:3:hard",  # training, end of epoch 1 before its commit
    "train/last:tmp_written:1:sigint",  # Ctrl+C while a checkpoint is written (held until saved)
    "train/last:committed:1:hard",  # after the commit, before the old last.pt was deleted
]


def _load_fingerprint_module() -> Any:
    spec = importlib.util.spec_from_file_location("m2_fingerprint", FINGERPRINT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def setup(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    root = tmp_path_factory.mktemp("kill")
    configs = root / "configs"
    configs.mkdir()
    for path in DEFAULT_CONFIG_DIR.glob("*.yaml"):
        shutil.copy(path, configs / path.name)
    protocol = yaml.safe_load((configs / "protocol.yaml").read_text("utf-8"))
    smoke = protocol["smoke"]
    protocol["optimizer"]["lr_grid"] = [1.0e-4, 1.0e-3]
    protocol["training"]["batch_size"] = smoke["batch_size"]
    protocol["data"]["num_workers"] = smoke["num_workers"]
    protocol["training"]["deterministic"] = smoke["deterministic"]
    (configs / "protocol.yaml").write_text(yaml.safe_dump(protocol), "utf-8")
    data = write_synthetic_dataset(
        root / "data",
        (16, 8, 8),
        seed=11,
        patches_per_image=(1, 2),
        dataset_version="synthetic-kill",
    )
    return {"root": root, "configs": configs, "data": data}


def _drive(
    setup: dict[str, Path], runs: Path, kill: str | None = None, single: str | None = None
) -> int:
    command = [
        sys.executable,
        str(DRIVER),
        "--runs",
        str(runs),
        "--data",
        str(setup["data"]),
        "--configs",
        str(setup["configs"]),
        "--models",
        *([single] if single else MODELS),
    ]
    if single:
        command.append("--single")
    if kill:
        command += ["--kill", kill]
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run(command, env=env, capture_output=True, text=True, timeout=1800)  # noqa: S603
    if kill is None and done.returncode != 0:
        raise AssertionError(done.stdout[-4000:] + done.stderr[-4000:])
    return done.returncode


@pytest.fixture(scope="module")
def reference(setup: dict[str, Path]) -> Path:
    runs = setup["root"] / "reference" / "runs"
    runs.mkdir(parents=True)
    assert _drive(setup, runs) == 0
    return runs


@pytest.fixture(scope="module")
def reference_again(setup: dict[str, Path]) -> Path:
    """A second uninterrupted run in its own process: the control for the comparison below."""
    runs = setup["root"] / "reference_again" / "runs"
    runs.mkdir(parents=True)
    assert _drive(setup, runs) == 0
    return runs


@pytest.fixture(scope="module")
def interrupted(setup: dict[str, Path]) -> Path:
    runs = setup["root"] / "interrupted" / "runs"
    runs.mkdir(parents=True)
    for kill in KILLS:
        code = _drive(setup, runs, kill)
        # a hard kill ends with exit code 9 (TerminateProcess) or -9 (SIGKILL); a Ctrl+C that
        # stopped the run at a safe point ends with the driver's 130
        expected = {9, -9} if kill.endswith(":hard") else {130}
        assert code in expected, f"{kill}: exit code {code}, expected one of {expected}"
    assert _drive(setup, runs) == 0  # the same command, no kill: continues and finishes
    return runs


def _training_states(runs: Path) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for info_path in sorted(runs.glob("*/run_info.json")):
        info = json.loads(info_path.read_text("utf-8"))
        state = torch.load(
            info_path.parent / "checkpoints" / "last.pt", map_location="cpu", weights_only=False
        )
        out[info["architecture"]] = checkpoint.training_state_digest(state)
    for info_path in sorted((runs / "sweep").glob("*/run_info.json")):
        info = json.loads(info_path.read_text("utf-8"))
        removed = info["removed_checkpoints"]["last.pt"]
        out[f"sweep {info['architecture']} lr={info['lr']:g}"] = removed["training_state_sha256"]
    return out


def test_every_planned_interruption_happened(interrupted: Path) -> None:
    fired = (interrupted.parent / "kills.log").read_text("utf-8").splitlines()
    assert fired == KILLS


def test_control_two_uninterrupted_runs_are_byte_identical(
    reference: Path, reference_again: Path
) -> None:
    """If this fails, the platform itself is not reproducible across processes (not resume)."""
    fp = _load_fingerprint_module()
    assert fp.fingerprint(reference) == fp.fingerprint(reference_again)
    assert _training_states(reference) == _training_states(reference_again)


def test_results_are_byte_identical_to_an_uninterrupted_run(
    reference: Path, interrupted: Path, tmp_path: Path
) -> None:
    fp = _load_fingerprint_module()
    before, after = fp.fingerprint(reference), fp.fingerprint(interrupted)
    assert len(before["sweep_best_pt"]) == 2
    assert len(before["runs"]) == 1
    assert before == after
    assert _training_states(reference) == _training_states(interrupted)
    (tmp_path / "a.json").write_text(json.dumps(before), "utf-8")
    (tmp_path / "b.json").write_text(json.dumps(after), "utf-8")
    assert fp.compare(tmp_path / "a.json", tmp_path / "b.json") == 0


def _all_run_dirs(runs: Path) -> list[Path]:
    return [p.parent for p in sorted(runs.glob("*/run_info.json"))] + [
        p.parent for p in sorted((runs / "sweep").glob("*/run_info.json"))
    ]


def test_logs_have_no_duplicates_or_gaps_and_record_every_resume(
    reference: Path, interrupted: Path
) -> None:
    resumed_runs = 0
    for run_dir in _all_run_dirs(interrupted):
        info = json.loads((run_dir / "run_info.json").read_text("utf-8"))
        assert info["status"] == "completed"
        epochs = [
            json.loads(x)
            for x in (run_dir / "observations" / "epochs.jsonl").read_text("utf-8").splitlines()
        ]
        log = pd.read_csv(run_dir / "train_log.csv")
        expected = list(range(1, len(log) + 1))
        assert list(log["epoch"]) == expected
        assert [e["epoch"] for e in epochs] == expected
        events = [json.loads(x) for x in (run_dir / "events.jsonl").read_text("utf-8").splitlines()]
        kinds = [e["event"] for e in events]
        assert kinds[0] == "started"
        assert kinds[-1] == "completed"
        assert kinds.count("started") == 1
        restarts = kinds.count("resumed") + kinds.count("restarted_from_epoch_1")
        assert restarts == len(info.get("resumed_at", []))
        # every interruption is followed by a resume (or, before the first saved epoch, a restart)
        assert kinds.count("interrupted") <= restarts
        resumed_runs += bool(info.get("resumed_at"))
        journal = (run_dir / "TRAINING_JOURNAL.md").read_text("utf-8")
        if info.get("resumed_at"):
            assert "## Interruptions and resumes" in journal
        # the same per-epoch numbers as the uninterrupted run (timings aside)
        ref_dir = next(
            p
            for p in _all_run_dirs(reference)
            if json.loads((p / "run_info.json").read_text("utf-8"))["architecture"]
            == info["architecture"]
            and json.loads((p / "run_info.json").read_text("utf-8"))["lr"] == info["lr"]
            and json.loads((p / "run_info.json").read_text("utf-8"))["purpose"] == info["purpose"]
        )
        pd.testing.assert_frame_equal(
            log.drop(columns="epoch_seconds"),
            pd.read_csv(ref_dir / "train_log.csv").drop(columns="epoch_seconds"),
        )
    assert resumed_runs >= 2
    # guaranteed by the schedule: sweep trial 1 (lr 1e-4) and the training run were resumed
    resumed = {
        (i["purpose"], i["lr"])
        for i in (
            json.loads((d / "run_info.json").read_text("utf-8")) for d in _all_run_dirs(interrupted)
        )
        if i.get("resumed_at")
    }
    assert ("sweep", 1e-4) in resumed
    assert any(purpose == "train" for purpose, _ in resumed)
    decisions = [
        json.loads(x) for x in (interrupted / "decisions.jsonl").read_text("utf-8").splitlines()
    ]
    keys = Counter((d["step"], d.get("key") or d.get("run") or d["decision"]) for d in decisions)
    assert max(keys.values()) == 1, [k for k, n in keys.items() if n > 1]
    ref_decisions = (reference / "decisions.jsonl").read_text("utf-8").splitlines()
    assert len(decisions) == len(ref_decisions)


def test_fallback_and_safe_stops_were_recorded(interrupted: Path) -> None:
    events = []
    for run_dir in _all_run_dirs(interrupted):
        path = run_dir / "events.jsonl"
        events += [json.loads(x) for x in path.read_text("utf-8").splitlines()]
    details = " | ".join(str(e.get("detail", "")) for e in events)
    assert "falling back to the previous checkpoint" in details
    stops = [e for e in events if e["event"] == "interrupted"]
    assert any(e["reason"] == "SIGINT" for e in stops)
    # The deferred Ctrl+C stopped only after the epoch had been saved.
    assert any(
        e["reason"] == "SIGINT" and e["during_epoch"] == e["last_saved_epoch"] for e in stops
    )


def test_disk_rule_only_last_and_best_are_kept(interrupted: Path) -> None:
    for info_path in (interrupted / "sweep").glob("*/run_info.json"):
        assert not (info_path.parent / "checkpoints").exists()
        removed = json.loads(info_path.read_text("utf-8"))["removed_checkpoints"]
        assert set(removed) >= {"best.pt", "last.pt"}
    for info_path in interrupted.glob("*/run_info.json"):
        files = sorted(p.name for p in (info_path.parent / "checkpoints").iterdir())
        assert files == ["best.pt", "last.pt", "last.pt.json"]
    assert not (interrupted / "superseded").exists()
    assert not (interrupted / "sweep" / "superseded").exists()


def test_vit_ctrl_c_mid_epoch_resumes_byte_identically(setup: dict[str, Path]) -> None:
    """ViT-B/16, one scenario: a real Ctrl+C in the middle of epoch 2, then the same command."""
    ref_runs = setup["root"] / "vit_ref"
    int_runs = setup["root"] / "vit_int"
    for runs in (ref_runs, int_runs):
        runs.mkdir()
    assert _drive(setup, ref_runs, single="vit_b_16") == 0
    # batch 4 is in epoch 2 (3 training batches per epoch with these settings)
    assert _drive(setup, int_runs, kill="any/batch:4:sigint", single="vit_b_16") == 130
    (stopped,) = [p for p in int_runs.iterdir() if p.is_dir()]
    info = json.loads((stopped / "run_info.json").read_text("utf-8"))
    assert info["status"] == "interrupted"
    assert info["interruptions"][-1]["reason"] == "SIGINT"
    assert info["interruptions"][-1]["last_saved_epoch"] == 1
    assert _drive(setup, int_runs, single="vit_b_16") == 0
    (ref,) = [p for p in ref_runs.iterdir() if p.is_dir()]
    a, b = ref / "checkpoints", stopped / "checkpoints"
    assert (a / "best.pt").read_bytes() == (b / "best.pt").read_bytes()
    states = [
        checkpoint.training_state_digest(
            torch.load(d / "last.pt", map_location="cpu", weights_only=False)
        )
        for d in (a, b)
    ]
    assert states[0] == states[1]
    for name in ("val_patches.csv", "val_images.csv"):
        assert (ref / "predictions" / name).read_bytes() == (
            stopped / "predictions" / name
        ).read_bytes()
