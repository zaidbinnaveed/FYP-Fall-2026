"""Kaggle -> lab handoff: manifest identity, save/restore-progress, time limit, periodic saves."""

from __future__ import annotations

import json
import shutil
import time
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
import torch
import yaml

from oscc_ml.config import DEFAULT_CONFIG_DIR
from oscc_ml.data.identity import (
    EXPECTED_FILE,
    ManifestMismatchError,
    check_expected,
    load_expected,
    manifest_identity,
)
from oscc_ml.data.prepare import PrepareSettings, prepare
from oscc_ml.data.synthetic import write_synthetic_dataset
from oscc_ml.data.testzip import make_test_zip
from oscc_ml.pipeline import PipelineOptions, run_pipeline
from oscc_ml.progress import (
    PeriodicSaver,
    ProgressRefusedError,
    restore_progress,
    save_progress,
)
from oscc_ml.timeparse import TimeSpecError, deadline_from, parse_clock, parse_duration
from oscc_ml.train import checkpoint, runner, stop
from oscc_ml.train.runner import run_training

# --------------------------------------------------------------------------------------------
# Manifest identity and the recorded expectation
# --------------------------------------------------------------------------------------------


def test_the_recorded_manifest_matches_the_verified_dry_run() -> None:
    expected = load_expected(DEFAULT_CONFIG_DIR)
    assert expected is not None
    assert expected["dataset_version"] == "oscc-unified-v1"
    assert expected["kept_images"] == 1179
    assert expected["split_images"] == {"train": 829, "val": 174, "test": 176}
    assert expected["label_conflict_images_excluded"] == 35
    assert len(expected["manifest_identity_sha256"]) == 64


@pytest.fixture(scope="module")
def prepared(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """The same synthetic release as a zip (with a top folder) and as an extracted folder."""
    root = tmp_path_factory.mktemp("ident")
    raw_zip = make_test_zip(
        root / "raw.zip", originals_per_class=24, augmented_per_original=1, size=(300, 260)
    )
    folder = root / "extracted" / "nested" / "release"
    with zipfile.ZipFile(raw_zip) as archive:
        archive.extractall(folder)
    settings = PrepareSettings(dataset_version="synthetic-ident", reviewed_duplicates=None)
    out = {
        "zip_full": prepare(raw_zip, root / "zip_full", settings),
        "zip_dry": prepare(raw_zip, root / "zip_dry", settings, manifest_only=True),
        "folder_full": prepare(folder, root / "folder_full", settings),
    }
    return out


@pytest.mark.slow
def test_identity_is_the_same_for_zip_folder_and_dry_run(prepared: dict[str, Path]) -> None:
    ids = {k: manifest_identity(v / "manifest.csv") for k, v in prepared.items()}
    assert len(set(ids.values())) == 1, ids


def _config_with_expected(tmp_path: Path, version: str, identity: str) -> Path:
    folder = tmp_path / "cfg"
    shutil.copytree(DEFAULT_CONFIG_DIR, folder)
    (folder / EXPECTED_FILE).write_text(
        json.dumps({"dataset_version": version, "manifest_identity_sha256": identity}), "utf-8"
    )
    return folder


@pytest.mark.slow
def test_manifest_assert_passes_and_fails(prepared: dict[str, Path], tmp_path: Path) -> None:
    data = prepared["zip_full"]
    good = manifest_identity(data / "manifest.csv")
    ok_cfg = _config_with_expected(tmp_path / "ok", "synthetic-ident", good)
    assert "matches" in str(check_expected(data, "synthetic-ident", ok_cfg))
    bad_cfg = _config_with_expected(tmp_path / "bad", "synthetic-ident", "0" * 64)
    with pytest.raises(ManifestMismatchError, match="STOP"):
        check_expected(data, "synthetic-ident", bad_cfg)
    # one image moved to another split is a different dataset
    changed = tmp_path / "changed"
    shutil.copytree(data, changed)
    frame = pd.read_csv(changed / "manifest.csv", dtype=str, keep_default_na=False)
    row = frame.index[frame["split"] == "train"][0]
    frame.loc[row, "split"] = "test"
    frame.to_csv(changed / "manifest.csv", index=False)
    with pytest.raises(ManifestMismatchError):
        check_expected(changed, "synthetic-ident", ok_cfg)
    assert check_expected(data, "another-version", ok_cfg) is None  # nothing recorded for it


# --------------------------------------------------------------------------------------------
# Time limits
# --------------------------------------------------------------------------------------------


def test_time_specs() -> None:
    assert parse_duration("11h15m") == 11 * 3600 + 15 * 60
    assert parse_duration("90m") == 5400
    assert parse_duration("1.5h") == 5400
    with pytest.raises(TimeSpecError):
        parse_duration("soon")
    now = datetime(2026, 12, 1, 8, 0)
    assert parse_clock("15:40", now) == datetime(2026, 12, 1, 15, 40).timestamp()
    with pytest.raises(TimeSpecError, match="already past"):
        parse_clock("07:59", now)
    later = (datetime.now() + timedelta(hours=2)).strftime("%H:%M")
    if later > datetime.now().strftime("%H:%M"):  # not across midnight
        both = deadline_from(later, "30m")
        assert both is not None
        assert abs(both - (time.time() + 1800)) < 5  # the earlier of the two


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
        seed=7,
        patches_per_image=(1, 2),
        dataset_version="synthetic-progress",
    )


MODEL = "efficientnet_b0"


def _kwargs(config_dir: Path, data_root: Path) -> dict[str, Any]:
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
    }


@pytest.fixture(scope="module")
def reference(tmp_path_factory: pytest.TempPathFactory, config_dir: Path, data_root: Path) -> Path:
    runs = tmp_path_factory.mktemp("ref")
    return run_training(MODEL, runs_dir=runs, **_kwargs(config_dir, data_root))


def _same_results(a: Path, b: Path) -> None:
    assert (a / "checkpoints/best.pt").read_bytes() == (b / "checkpoints/best.pt").read_bytes()
    for name in ("val_patches.csv", "val_images.csv"):
        assert (a / "predictions" / name).read_bytes() == (b / "predictions" / name).read_bytes()


@pytest.mark.slow
def test_time_limit_stops_after_a_saved_epoch_and_the_run_continues_identically(
    tmp_path: Path, config_dir: Path, data_root: Path, reference: Path
) -> None:
    calls = {"n": 0}

    def expire_during_epoch_2(name: str) -> None:
        if name == "validated":
            calls["n"] += 1
            if calls["n"] == 2:
                stop.set_deadline(time.time() - 1)  # the deadline passes during epoch 2

    checkpoint.fault_hook = expire_during_epoch_2
    try:
        with pytest.raises(stop.StopRequested, match="time limit"):
            run_training(MODEL, runs_dir=tmp_path, **_kwargs(config_dir, data_root))
    finally:
        checkpoint.fault_hook = checkpoint._no_fault
        stop.set_deadline(None)
    (run_dir,) = [p for p in tmp_path.iterdir() if p.is_dir()]
    info = json.loads((run_dir / "run_info.json").read_text("utf-8"))
    assert info["status"] == "interrupted"
    assert info["interruptions"][-1]["reason"] == stop.TIME_LIMIT
    assert info["interruptions"][-1]["last_saved_epoch"] == 2  # epoch 2 was committed first
    resumed = run_training(MODEL, runs_dir=tmp_path, resume=True, **_kwargs(config_dir, data_root))
    _same_results(resumed, reference)


def test_no_time_for_another_epoch_stops_now() -> None:
    with stop.handlers():
        stop.set_deadline(time.time() + 60)
        try:
            stop.stop_if_no_time_for(30)  # fits: carries on
            with pytest.raises(stop.StopRequested, match="time limit"):
                stop.stop_if_no_time_for(120)
        finally:
            stop.set_deadline(None)


@pytest.mark.slow
def test_uni_run_stops_at_the_time_limit_and_saves_progress(
    tmp_path: Path, config_dir: Path
) -> None:
    raw = make_test_zip(
        tmp_path / "raw.zip", originals_per_class=24, augmented_per_original=1, size=(300, 260)
    )
    progress = tmp_path / "out" / "oscc_progress.zip"
    options = PipelineOptions(
        raw=raw,
        data_root=tmp_path / "data",
        runs_dir=tmp_path / "runs",
        dataset_version="synthetic-limit",
        device="cpu",
        sweep_epochs=1,
        epochs=1,
        random_init=True,
        config_dir=config_dir,
        stop_at=time.time() + 0.5,  # passes during prepare: no trial may start
        progress_out=progress,
    )
    statuses = {r.name: (r.status, r.detail) for r in run_pipeline(options)}
    assert statuses["prepare"][0] == "done"
    assert statuses["sweep"][0] == "stopped"
    assert statuses["train-all"] == ("not run", "time limit reached")
    assert "STOPPED AT THE TIME LIMIT" in (tmp_path / "runs" / "uni_run.log").read_text("utf-8")
    assert progress.is_file()
    digest = progress.with_name("oscc_progress.zip.sha256").read_text("utf-8").split()[0]
    assert digest == checkpoint.sha256_file(progress)
    assert stop.deadline() is None  # never leaks into a later run


# --------------------------------------------------------------------------------------------
# Periodic saves
# --------------------------------------------------------------------------------------------


def test_periodic_saver_saves_at_most_every_interval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs = tmp_path / "runs"
    (runs / "a").mkdir(parents=True)
    (runs / "a" / "train_log.csv").write_text("epoch\n1\n", "utf-8")
    clock = {"t": 1000.0}
    saver = PeriodicSaver(runs, tmp_path / "p.zip", 20 * 60, None, None)
    monkeypatch.setattr(saver, "_time", lambda: clock["t"])
    saver.last = clock["t"]
    for minutes in (5, 10, 19):  # commits before 20 minutes: no save
        clock["t"] = 1000.0 + minutes * 60
        saver.maybe_save()
    assert saver.saves == 0
    clock["t"] = 1000.0 + 20 * 60
    saver.maybe_save()
    assert saver.saves == 1
    clock["t"] += 60
    saver.maybe_save()
    assert saver.saves == 1
    clock["t"] += 20 * 60
    saver.maybe_save()
    assert saver.saves == 2
    with zipfile.ZipFile(tmp_path / "p.zip") as archive:
        assert "a/train_log.csv" in archive.namelist()


@pytest.mark.slow
def test_progress_saved_after_every_committed_epoch_holds_only_committed_state(
    tmp_path: Path, config_dir: Path, data_root: Path
) -> None:
    zips: list[set[str]] = []
    saver = PeriodicSaver(tmp_path / "runs", tmp_path / "p.zip", 0, data_root, config_dir)

    def save_and_list() -> None:
        saver.maybe_save()
        with zipfile.ZipFile(tmp_path / "p.zip") as archive:
            zips.append(set(archive.namelist()))

    checkpoint.after_commit.append(save_and_list)
    try:
        run_training(MODEL, runs_dir=tmp_path / "runs", **_kwargs(config_dir, data_root))
    finally:
        checkpoint.after_commit.clear()
    assert len(zips) == 3  # one per committed epoch
    for names in zips:
        ckpt = {n.split("/", 1)[1] for n in names if "/checkpoints/" in n}
        assert ckpt == {"checkpoints/best.pt", "checkpoints/last.pt", "checkpoints/last.pt.json"}
        assert not any(n.endswith((".tmp", ".pending", "last.prev.pt")) for n in names)


# --------------------------------------------------------------------------------------------
# Restore on another machine
# --------------------------------------------------------------------------------------------


def _interrupted_run(runs: Path, config_dir: Path, data_root: Path) -> Path:
    calls = {"n": 0}

    def hook(name: str) -> None:
        if name == "validated":
            calls["n"] += 1
            if calls["n"] == 2:
                raise KeyboardInterrupt

    checkpoint.fault_hook = hook
    try:
        with pytest.raises(KeyboardInterrupt):
            run_training(MODEL, runs_dir=runs, **_kwargs(config_dir, data_root))
    finally:
        checkpoint.fault_hook = checkpoint._no_fault
    (run_dir,) = [p for p in runs.iterdir() if p.is_dir()]
    return run_dir


@pytest.mark.slow
def test_restore_on_a_different_machine_continues_and_logs_the_change(
    tmp_path: Path,
    config_dir: Path,
    data_root: Path,
    reference: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    kaggle_runs = tmp_path / "kaggle" / "runs"
    run_dir = _interrupted_run(kaggle_runs, config_dir, data_root)
    archive, digest = save_progress(
        kaggle_runs,
        tmp_path / "out" / "oscc_progress.zip",
        data_root=data_root,
        directory=config_dir,
    )

    lab_runs = tmp_path / "lab" / "runs"
    (lab_runs / "old_run_from_an_earlier_visit").mkdir(parents=True)
    result = restore_progress(
        archive, lab_runs, expected_sha256=digest, data_root=data_root, directory=config_dir
    )
    assert result.moved_aside is not None  # earlier lab work is set aside, never mixed in
    assert (result.moved_aside / "old_run_from_an_earlier_visit").is_dir()
    assert (lab_runs / run_dir.name / "checkpoints" / "last.pt").is_file()

    real_env = runner.environment_info

    def lab_gpu(device: torch.device) -> dict[str, Any]:
        return {**real_env(device), "gpu_names": ["Lab GPU 24GB"], "platform": "Windows-11"}

    monkeypatch.setattr(runner, "environment_info", lab_gpu)
    resumed = run_training(MODEL, runs_dir=lab_runs, resume=True, **_kwargs(config_dir, data_root))
    assert resumed == lab_runs / run_dir.name
    _same_results(resumed, reference)  # same CPU here, so even bit-identical
    events = [json.loads(x) for x in (resumed / "events.jsonl").read_text("utf-8").splitlines()]
    changed = [e for e in events if e["event"] == "platform_changed"]
    assert len(changed) == 1
    assert "not bit-identical" in changed[0]["detail"]
    assert "platform_changed" in (resumed / "TRAINING_JOURNAL.md").read_text("utf-8")
    info = json.loads((resumed / "run_info.json").read_text("utf-8"))
    assert info["environments"][-1]["gpu_names"] == ["Lab GPU 24GB"]


@pytest.mark.slow
def test_restore_refuses_wrong_sha_corruption_config_and_commit(
    tmp_path: Path, config_dir: Path, data_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs = tmp_path / "runs"
    _interrupted_run(runs, config_dir, data_root)
    archive, digest = save_progress(
        runs, tmp_path / "p.zip", data_root=data_root, directory=config_dir
    )
    target = tmp_path / "target"
    with pytest.raises(ProgressRefusedError, match="incomplete download"):
        restore_progress(archive, target, expected_sha256="0" * 64, directory=config_dir)

    corrupt = tmp_path / "corrupt.zip"
    with zipfile.ZipFile(archive) as src, zipfile.ZipFile(corrupt, "w") as dst:
        for item in src.infolist():
            data = src.read(item)
            if item.filename.endswith("train_log.csv"):
                data = data + b"tampered\n"
            dst.writestr(item, data)
    with pytest.raises(ProgressRefusedError, match="checksum mismatch"):
        restore_progress(corrupt, target, directory=config_dir)

    changed = tmp_path / "changed"
    shutil.copytree(config_dir, changed)
    protocol = yaml.safe_load((changed / "protocol.yaml").read_text("utf-8"))
    # any change counts; +1 so the edit never equals the committed value (E19 set 3)
    protocol["training"]["early_stopping"]["patience"] += 1
    (changed / "protocol.yaml").write_text(yaml.safe_dump(protocol), "utf-8")
    with pytest.raises(ProgressRefusedError, match=r"protocol.yaml differs"):
        restore_progress(archive, target, directory=changed)

    from oscc_ml import progress

    real = progress.git_state
    monkeypatch.setattr(progress, "git_state", lambda d: {**real(d), "git_commit": "f" * 40})
    with pytest.raises(ProgressRefusedError, match="git checkout"):
        restore_progress(archive, target, directory=config_dir)
    monkeypatch.setattr(progress, "git_state", real)

    other = write_synthetic_dataset(
        tmp_path / "other", (8, 8, 8), seed=7, dataset_version="synthetic-other"
    )
    with pytest.raises(ProgressRefusedError, match="dataset_version"):
        restore_progress(archive, target, data_root=other, directory=config_dir)
    assert not target.exists()  # nothing was written by any refusal
    assert restore_progress(archive, target, expected_sha256=digest, directory=config_dir).written


def test_review_metadata_does_not_change_the_dataset_identity(tmp_path: Path) -> None:
    """Confirming a reviewed pair (reviewer/date text) must not make Kaggle-prepared and
    lab-prepared copies of the same data look different."""
    from oscc_ml.data.identity import dataset_identity
    from oscc_ml.data.prepare import settings_record

    record = settings_record(PrepareSettings())
    confirmed = json.loads(json.dumps(record))
    for pair in confirmed["reviewed_duplicates"]["pairs"]:
        pair["reviewer"], pair["date"] = "Zaid Bin Naveed (visual confirmation)", "2026-11-24"
    (tmp_path / "manifest.csv").write_text("image_id,original_path\nx,train/a.jpg\n", "utf-8")
    a = dataset_identity(tmp_path, {"dataset_version": "v", "settings": record})
    b = dataset_identity(tmp_path, {"dataset_version": "v", "settings": confirmed})
    assert a == b
    moved = json.loads(json.dumps(record))
    moved["duplicate_threshold"] = 6
    assert dataset_identity(tmp_path, {"dataset_version": "v", "settings": moved}) != a
