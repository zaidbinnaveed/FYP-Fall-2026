"""Move an unfinished uni-run between machines (Kaggle sessions -> lab PC).

``save-progress`` packs the runs folder into one zip: every run folder's logs and committed
checkpoints (``last.pt`` + record, ``best.pt``), the sweep, ``decisions.jsonl`` and the journals,
plus ``PROGRESS.json``. That record lists every file with its SHA-256, the git commit, the SHA-256
of every config file (protocol and model configs), the dataset version and manifest identity, and
the machine. Temporary files, ``last.prev.pt``, ``best.pt.pending`` and earlier exports are left
out, so only committed state travels.

``restore-progress`` refuses unless:
* the zip's own SHA-256 equals ``--sha256`` (when given: the value printed when it was saved);
* every file matches its recorded SHA-256;
* the local git commit, every config file, the dataset version and (once the dataset is prepared
  here) the manifest identity equal the recorded ones.
A different GPU or platform is allowed: training continues and the change is recorded in each
run's ``events.jsonl`` and journal (results stay valid but are not bit-identical to a run on one
GPU type). An existing runs folder with run folders in it is moved aside first, never mixed in.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from oscc_ml.config import config_dir
from oscc_ml.paths import EXPORT_DIR_NAME, ML_ROOT
from oscc_ml.utils.gitinfo import git_state
from oscc_ml.utils.io import iso, utc_now

PROGRESS_FILE = "PROGRESS.json"
FORMAT = 1
_CHUNK = 1 << 20
_SKIP_NAMES = {"last.prev.pt", "last.prev.pt.json", "best.pt.pending", "uni_run.lock"}

logger = logging.getLogger("oscc_ml")


class ProgressRefusedError(RuntimeError):
    """The progress zip does not belong to this code, configuration or dataset."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def config_digests(directory: Path | None = None) -> dict[str, str]:
    """SHA-256 of every config file (protocol.yaml, model configs, data/*), keyed by path."""
    root = directory or config_dir()
    out = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix in {".yaml", ".yml", ".json"}:
            # line endings normalised: a Windows checkout (CRLF) equals a Linux one (LF)
            data = path.read_bytes().replace(b"\r\n", b"\n")
            out[path.relative_to(root).as_posix()] = hashlib.sha256(data).hexdigest()
    return out


def _dataset_record(data_root: Path | None) -> dict[str, Any]:
    from oscc_ml.data.identity import manifest_identity

    if data_root is None or not (data_root / "dataset.json").is_file():
        return {}
    info = json.loads((data_root / "dataset.json").read_text("utf-8"))
    record: dict[str, Any] = {"dataset_version": info.get("dataset_version")}
    if (data_root / "manifest.csv").is_file():
        record["manifest_identity"] = manifest_identity(data_root / "manifest.csv")
    return record


def _files_to_pack(runs_dir: Path) -> list[Path]:
    files = []
    for path in sorted(runs_dir.rglob("*")):
        rel = path.relative_to(runs_dir)
        if not path.is_file() or rel.parts[0] == EXPORT_DIR_NAME:
            continue
        if path.name.endswith(".tmp") or path.name in _SKIP_NAMES or ".staging" in rel.parts:
            continue  # only committed checkpoint state travels
        files.append(path)
    return files


def save_progress(
    runs_dir: Path,
    out_zip: Path,
    *,
    data_root: Path | None = None,
    directory: Path | None = None,
) -> tuple[Path, str]:
    """Write the progress zip atomically; return its path and SHA-256."""
    import torch

    from oscc_ml.runinfo import environment_info

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_zip.with_name(out_zip.name + ".tmp")
    entries = []
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
        for path in _files_to_pack(runs_dir):
            name = path.relative_to(runs_dir).as_posix()
            archive.write(path, name)
            entries.append({"path": name, "size": path.stat().st_size, "sha256": sha256_file(path)})
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        record = {
            "format": FORMAT,
            "kind": "oscc-progress",
            "created_at": iso(utc_now()),
            **git_state(ML_ROOT),
            "config_sha256": config_digests(directory),
            "dataset": _dataset_record(data_root),
            "machine": environment_info(device),
            "files": entries,
        }
        archive.writestr(PROGRESS_FILE, json.dumps(record, indent=2, sort_keys=True) + "\n")
    with tmp.open("rb+") as handle:
        os.fsync(handle.fileno())
    os.replace(tmp, out_zip)
    digest = sha256_file(out_zip)
    out_zip.with_name(out_zip.name + ".sha256").write_text(f"{digest}  {out_zip.name}\n", "utf-8")
    logger.info(
        "progress saved: %s (%.1f MB, %d files), SHA-256 %s",
        out_zip,
        out_zip.stat().st_size / 2**20,
        len(entries),
        digest,
    )
    return out_zip, digest


@dataclass
class RestoreResult:
    written: list[str] = field(default_factory=list)
    moved_aside: Path | None = None
    record: dict[str, Any] = field(default_factory=dict)


def _safe(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if not name or path.is_absolute() or ".." in path.parts or ":" in name or "\\" in name:
        raise ProgressRefusedError(f"unsafe path in progress zip: {name!r}")
    return path


def _compare(record: dict[str, Any], data_root: Path | None, directory: Path | None) -> list[str]:
    problems = []
    here = git_state(ML_ROOT)
    if record.get("git_commit") != here["git_commit"]:
        problems.append(
            f"git commit: progress {record.get('git_commit')}, here {here['git_commit']} "
            f"(run `git checkout {record.get('git_commit')}` first)"
        )
    saved, local = record.get("config_sha256") or {}, config_digests(directory)
    for name in sorted(set(saved) | set(local)):
        if saved.get(name) != local.get(name):
            problems.append(f"config file {name} differs from the one the progress was made with")
    dataset = record.get("dataset") or {}
    current = _dataset_record(data_root)
    if current:
        for key in ("dataset_version", "manifest_identity"):
            if key in dataset and dataset.get(key) != current.get(key):
                problems.append(
                    f"dataset {key}: progress {dataset.get(key)}, here {current.get(key)}"
                )
    if dataset.get("manifest_identity"):
        from oscc_ml.data.identity import load_expected

        expected = load_expected(directory)
        if (
            expected is not None
            and expected.get("dataset_version") == dataset.get("dataset_version")
            and expected["manifest_identity_sha256"] != dataset["manifest_identity"]
        ):
            problems.append(
                "the progress was made on a dataset whose manifest is not the recorded one"
            )
    return problems


def restore_progress(
    archive_path: Path,
    runs_dir: Path,
    *,
    expected_sha256: str | None = None,
    data_root: Path | None = None,
    directory: Path | None = None,
) -> RestoreResult:
    if expected_sha256 is not None:
        actual = sha256_file(archive_path)
        if actual.lower() != expected_sha256.strip().lower():
            raise ProgressRefusedError(
                f"{archive_path.name}: SHA-256 {actual} does not match the expected "
                f"{expected_sha256} (incomplete download?)"
            )
    result = RestoreResult()
    with zipfile.ZipFile(archive_path) as archive:
        try:
            record = json.loads(archive.read(PROGRESS_FILE))
        except KeyError as exc:
            raise ProgressRefusedError(f"{archive_path.name} has no {PROGRESS_FILE}") from exc
        if record.get("kind") != "oscc-progress" or record.get("format") != FORMAT:
            raise ProgressRefusedError(f"{archive_path.name} is not an oscc progress zip")
        result.record = record
        expected = {e["path"]: e for e in record["files"]}
        members = {i.filename for i in archive.infolist() if not i.is_dir()} - {PROGRESS_FILE}
        if members != set(expected):
            raise ProgressRefusedError("the zip's contents do not match its PROGRESS.json")
        for name in expected:
            _safe(name)
        problems = _compare(record, data_root, directory)
        if problems:
            raise ProgressRefusedError(
                "Refusing to restore progress made with different code, configuration or "
                "dataset:\n  - " + "\n  - ".join(problems)
            )
        # verify every file before writing anything
        for name, entry in expected.items():
            digest = hashlib.sha256()
            with archive.open(name) as src:
                while chunk := src.read(_CHUNK):
                    digest.update(chunk)
            if digest.hexdigest() != entry["sha256"]:
                raise ProgressRefusedError(f"checksum mismatch for {name}: the zip is corrupt")
        has_runs = runs_dir.is_dir() and any(
            p.name != EXPORT_DIR_NAME and p.is_dir() for p in runs_dir.iterdir()
        )
        if has_runs:
            aside = runs_dir.with_name(f"{runs_dir.name}_before_restore_{utc_now():%Y%m%dT%H%M%SZ}")
            os.replace(runs_dir, aside)
            result.moved_aside = aside
            logger.warning("existing %s moved aside to %s (not mixed in)", runs_dir, aside)
        for name in expected:
            target = runs_dir.joinpath(*_safe(name).parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(target.name + ".restoring")
            with archive.open(name) as src, tmp.open("wb") as dst:
                while chunk := src.read(_CHUNK):
                    dst.write(chunk)
            os.replace(tmp, target)
            result.written.append(name)
    (runs_dir / "restored_from.json").write_text(
        json.dumps(
            {
                "restored_at": iso(utc_now()),
                "archive": archive_path.name,
                "archive_sha256": sha256_file(archive_path),
                "made_on": record.get("machine"),
                "made_at": record.get("created_at"),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        "utf-8",
    )
    return result


class PeriodicSaver:
    """Save progress at most every ``interval`` seconds, at committed epochs (uni-run)."""

    def __init__(
        self,
        runs_dir: Path,
        out_zip: Path,
        interval_seconds: float,
        data_root: Path | None,
        directory: Path | None,
    ) -> None:
        import time

        self._time = time.monotonic
        self.runs_dir, self.out_zip, self.interval = runs_dir, out_zip, interval_seconds
        self.data_root, self.directory = data_root, directory
        self.last = self._time()
        self.saves = 0

    def maybe_save(self) -> None:
        if self._time() - self.last >= self.interval:
            self.save()

    def save(self) -> None:
        try:
            save_progress(
                self.runs_dir, self.out_zip, data_root=self.data_root, directory=self.directory
            )
            self.saves += 1
        except OSError as exc:  # never stop training because a save failed; say so loudly
            logger.error("save-progress FAILED (training continues): %s", exc)
        self.last = self._time()
