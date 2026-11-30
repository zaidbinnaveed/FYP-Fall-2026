"""Crash-safe training checkpoints and the resume checks (checkpoint format 2).

Files in ``<run>/checkpoints/``:

    last.pt            full training state after the latest completed epoch
    last.pt.json       its record: SHA-256, size, epoch, finished flag and provenance
    best.pt            weights of the best epoch (same content as checkpoint format 1, so the
                       fingerprint of an uninterrupted run is unchanged)
    last.prev.pt(.json)  the previous last.pt; exists only while a new one is being committed
    best.pt.pending    a new best checkpoint, staged until the matching last.pt is committed
    .staging/<name>    a write in progress, under its final file name; never read

Commit order for epoch N (every step survives a hard power-off):

1. ``best.pt.pending`` (only if epoch N improved): written as ``.staging/best.pt``, flushed to
   disk, read back and checked, then renamed. ``last.pt`` records its SHA-256.
2. ``.staging/last.pt``: written, flushed, read back and checked (SHA-256 + ``torch.load``).
3. ``last.pt`` -> ``last.prev.pt``; new record written; ``.staging/last.pt`` -> ``last.pt``.
4. ``last.prev.pt`` deleted; ``best.pt.pending`` -> ``best.pt``.

Files are written under their final names because ``torch.save`` names the records inside the
file after the file name: ``best.pt`` written this way is byte-identical to the format-1
``best.pt`` (the fingerprint of an uninterrupted run is unchanged).

Loading tries ``last.pt`` and then ``last.prev.pt``; a file whose SHA-256 does not match its record
or that cannot be read is rejected with a clear log line. ``best.pt`` is then reconciled with the
SHA-256 recorded in the chosen state (a pending best is promoted, a stale one deleted).

Data order needs no saved sampler: each epoch's shuffling generator is seeded from
``(seed, epoch)`` (``trainer.epoch_generator``) and DataLoader worker seeds come from it, so the
state stores the scheme and the next epoch's generator state, and resume checks they agree.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import torch

from oscc_ml.utils.io import iso, utc_now, write_json

FORMAT_VERSION = 2
LAST, LAST_PREV, BEST, BEST_PENDING = "last.pt", "last.prev.pt", "best.pt", "best.pt.pending"
RECORD_SUFFIX = ".json"
_CHUNK = 1 << 20

logger = logging.getLogger("oscc_ml.train")


class ResumeRefusedError(RuntimeError):
    """The saved run cannot be continued with the current code, configuration or dataset."""


# ------------------------------------------------------------------------------------------------
# Fault-injection point (tests only)
# ------------------------------------------------------------------------------------------------


def _no_fault(name: str) -> None:
    del name


# Tests replace this (in a subprocess) to kill the process at a named point; never set otherwise.
fault_hook: Callable[[str], None] = _no_fault


def fault_point(name: str) -> None:
    fault_hook(name)


# Called after every committed epoch, outside the commit (uni-run's periodic save-progress).
after_commit: list[Callable[[], None]] = []


# ------------------------------------------------------------------------------------------------
# Hashes and digests
# ------------------------------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def tensors_digest(tensors: dict[str, torch.Tensor]) -> str:
    """SHA-256 over sorted names and raw tensor bytes (same rule as the audit fingerprint)."""
    digest = hashlib.sha256()
    for key in sorted(tensors):
        digest.update(key.encode())
        digest.update(tensors[key].detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()


def _flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in value.items():
            out.update(_flatten(item, f"{prefix}.{key}" if prefix else str(key)))
        return out
    return {prefix: value}


def config_hash(config: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical(config)).hexdigest()


def best_digests(path: Path) -> dict[str, str]:
    state = torch.load(path, map_location="cpu", weights_only=True)
    return {"file_sha256": sha256_file(path), "state_sha256": tensors_digest(state["state_dict"])}


def training_state_digest(state: dict[str, Any]) -> str:
    """Digest of everything in last.pt that must be reproducible (no timings or provenance)."""
    digest = hashlib.sha256()
    digest.update(tensors_digest(state["model"]).encode())
    for key in ("optimizer", "scheduler", "scaler"):
        tensors: dict[str, torch.Tensor] = {}
        rest = _strip_tensors(state[key], key, tensors)
        digest.update(tensors_digest(tensors).encode())
        digest.update(_canonical(rest))
    for key in ("epoch", "global_step", "best_auc", "best_epoch", "stale_epochs", "finished"):
        digest.update(_canonical({key: state.get(key)}))
    rng = state["rng"]
    digest.update(rng["torch"].numpy().tobytes())
    digest.update(_canonical([str(x) for x in rng["numpy"]]))
    digest.update(_canonical(rng["python"]))
    return digest.hexdigest()


def _strip_tensors(value: Any, where: str, tensors: dict[str, torch.Tensor]) -> Any:
    if isinstance(value, torch.Tensor):
        tensors[where] = value
        return f"<tensor {where}>"
    if isinstance(value, dict):
        return {str(k): _strip_tensors(v, f"{where}.{k}", tensors) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_strip_tensors(v, f"{where}.{i}", tensors) for i, v in enumerate(value)]
    return value


# ------------------------------------------------------------------------------------------------
# Provenance and the resume check
# ------------------------------------------------------------------------------------------------


def provenance(
    config: dict[str, Any],
    dataset_id: str,
    git_commit: str,
    preprocess_version: str,
) -> dict[str, Any]:
    return {
        "checkpoint_format": FORMAT_VERSION,
        "config_hash": config_hash(config),
        "config": config,
        "protocol_version": config["protocol"]["protocol_version"],
        "dataset_version": config["run"]["dataset_version"],
        "dataset_identity": dataset_id,  # oscc_ml.data.identity.dataset_identity
        "git_commit": git_commit,
        "preprocess_version": preprocess_version,
        "architecture": config["architecture"],
    }


def provenance_differences(saved: dict[str, Any], current: dict[str, Any]) -> list[str]:
    """Human-readable reasons why a saved run must not be continued (empty = compatible)."""
    problems: list[str] = []
    if saved.get("checkpoint_format") != current["checkpoint_format"]:
        problems.append(
            f"checkpoint format {saved.get('checkpoint_format')} != {current['checkpoint_format']}"
        )
    labels = {
        "git_commit": "code version (git commit)",
        "protocol_version": "protocol version",
        "dataset_version": "dataset version",
        "dataset_identity": "dataset content (manifest identity and prepare settings)",
        "preprocess_version": "preprocessing version",
    }
    for key, label in labels.items():
        if saved.get(key) != current[key]:
            problems.append(f"{label}: saved {saved.get(key)!r}, now {current[key]!r}")
    if saved.get("config_hash") != current["config_hash"]:
        before, after = _flatten(saved.get("config") or {}), _flatten(current["config"])
        changed = [
            f"{key}: {before.get(key, '<absent>')!r} -> {after.get(key, '<absent>')!r}"
            for key in sorted(set(before) | set(after))
            if before.get(key) != after.get(key)
        ]
        problems.append(
            "configuration changed (configs/protocol.yaml, model config or run options): "
            + ("; ".join(changed) if changed else "hash differs")
        )
    return problems


def refusal_message(run_dir: Path, problems: list[str]) -> str:
    return (
        f"Refusing to resume {run_dir.name}: it was started with different settings, so "
        "continuing it would mix two configurations in one run.\n  - "
        + "\n  - ".join(problems)
        + "\nTo continue this run, restore the original code/configuration (for example "
        "`git checkout <commit>` and the original configs/protocol.yaml). To start it again "
        f"with the current settings instead, move the folder {run_dir} out of the runs folder "
        "and run the same command again."
    )


# ------------------------------------------------------------------------------------------------
# Atomic, verified writes
# ------------------------------------------------------------------------------------------------


def _fsync_dir(folder: Path) -> None:
    if os.name == "nt":
        return  # NTFS renames are journalled; directories cannot be opened for fsync on Windows
    fd = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


STAGING = ".staging"


def _write_verified(obj: dict[str, Any], tmp: Path, check: Callable[[dict[str, Any]], bool]) -> str:
    """torch.save to ``tmp`` (a path, so the records inside are named after its stem), flush
    it to disk, read it back and check it. Returns the SHA-256."""
    tmp.parent.mkdir(exist_ok=True)
    torch.save(obj, str(tmp))
    with tmp.open("rb+") as handle:
        os.fsync(handle.fileno())
    sha = sha256_file(tmp)
    try:
        loaded = torch.load(tmp, map_location="cpu", weights_only=False)
    except Exception as exc:
        tmp.unlink(missing_ok=True)
        raise OSError(f"checkpoint {tmp.name} could not be read back: {exc}") from exc
    if not check(loaded):
        tmp.unlink(missing_ok=True)
        raise OSError(f"checkpoint {tmp.name} read back with different content")
    return sha


def stage_best(ckpt_dir: Path, payload: dict[str, Any]) -> str:
    """Write the new best checkpoint as ``best.pt.pending``; return its SHA-256."""
    tmp = ckpt_dir / STAGING / BEST
    sha = _write_verified(payload, tmp, lambda x: x.get("epoch") == payload["epoch"])
    os.replace(tmp, ckpt_dir / BEST_PENDING)
    _fsync_dir(ckpt_dir)
    fault_point("best:staged")
    return sha


def commit_last(ckpt_dir: Path, state: dict[str, Any], prov: dict[str, Any]) -> dict[str, Any]:
    """Atomically replace ``last.pt`` with ``state``; keeps the previous one until verified."""
    last, prev = ckpt_dir / LAST, ckpt_dir / LAST_PREV
    tmp = ckpt_dir / STAGING / LAST
    sha = _write_verified(state, tmp, lambda x: x.get("epoch") == state["epoch"])
    record = {
        "sha256": sha,
        "size": tmp.stat().st_size,
        "epoch": state["epoch"],
        "finished": state["finished"],
        "best_epoch": state["best_epoch"],
        "best_sha256": state["best_sha256"],
        "saved_at": iso(utc_now()),
        "provenance": {k: v for k, v in prov.items() if k != "config"},
        "config_hash": prov["config_hash"],
    }
    fault_point("last:tmp_written")
    if last.is_file():
        os.replace(last, prev)
        record_path = _record(last)
        if record_path.is_file():
            os.replace(record_path, _record(prev))
        fault_point("last:rotated")
    write_json(_record(last), record)
    os.replace(tmp, last)
    _fsync_dir(ckpt_dir)
    fault_point("last:committed")
    prev.unlink(missing_ok=True)
    _record(prev).unlink(missing_ok=True)
    pending = ckpt_dir / BEST_PENDING
    if pending.is_file() and state["best_sha256"] == sha256_file(pending):
        os.replace(pending, ckpt_dir / BEST)
        _fsync_dir(ckpt_dir)
    _remove_staging(ckpt_dir)
    fault_point("best:promoted")
    return record


def _record(path: Path) -> Path:
    return path.with_name(path.name + RECORD_SUFFIX)


def read_record(ckpt_dir: Path) -> dict[str, Any] | None:
    """The record of the newest committed checkpoint (``last.pt``, else ``last.prev.pt``)."""
    for name in (LAST, LAST_PREV):
        path = _record(ckpt_dir / name)
        if path.is_file() and (ckpt_dir / name).is_file():
            with contextlib.suppress(OSError, json.JSONDecodeError):
                data: dict[str, Any] = json.loads(path.read_text("utf-8"))
                return data
    return None


# ------------------------------------------------------------------------------------------------
# Loading with fallback
# ------------------------------------------------------------------------------------------------


def _try_load(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    if not path.is_file():
        return None, "missing"
    record_path = _record(path)
    if not record_path.is_file():
        return None, f"{path.name} has no checksum record (partial write)"
    try:
        record = json.loads(record_path.read_text("utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"{record_path.name} is unreadable ({exc})"
    if path.stat().st_size != record.get("size") or sha256_file(path) != record.get("sha256"):
        return None, f"{path.name} does not match its SHA-256 record (corrupt or partial)"
    try:
        # Always to CPU: RNG states must be CPU tensors; load_state_dict moves weights to device.
        state = torch.load(path, map_location="cpu", weights_only=False)
    except Exception as exc:
        return None, f"{path.name} cannot be read ({type(exc).__name__}: {exc})"
    if state.get("epoch") != record.get("epoch"):
        return None, f"{path.name} epoch {state.get('epoch')} != record {record.get('epoch')}"
    return state, None


def clear_temporary(ckpt_dir: Path) -> None:
    for tmp in [*ckpt_dir.glob("*.tmp"), *(ckpt_dir / STAGING).glob("*")]:
        tmp.unlink(missing_ok=True)
    _remove_staging(ckpt_dir)


def _remove_staging(ckpt_dir: Path) -> None:
    with contextlib.suppress(FileNotFoundError, OSError):
        (ckpt_dir / STAGING).rmdir()  # only when empty


def load_last(ckpt_dir: Path, run_name: str) -> tuple[dict[str, Any] | None, list[str]]:
    """Newest usable training state (last.pt, else last.prev.pt) and the events to record.

    The returned list explains every rejected file and any fallback. If a fallback is used, the
    rejected newer file is deleted and the previous one becomes ``last.pt`` again, so the next
    commit can never rotate a corrupt file into ``last.prev.pt``.
    """
    clear_temporary(ckpt_dir)
    notes: list[str] = []
    for name in (LAST, LAST_PREV):
        state, problem = _try_load(ckpt_dir / name)
        if state is not None:
            if name == LAST_PREV:
                notes.append(
                    f"{run_name}: falling back to the previous checkpoint {LAST_PREV} "
                    f"(epoch {state['epoch']}); epoch {state['epoch'] + 1} will be trained again"
                )
                for path in (ckpt_dir / LAST, _record(ckpt_dir / LAST)):
                    path.unlink(missing_ok=True)
                os.replace(_record(ckpt_dir / LAST_PREV), _record(ckpt_dir / LAST))
                os.replace(ckpt_dir / LAST_PREV, ckpt_dir / LAST)
            else:  # a crash after the commit but before the old file was deleted
                (ckpt_dir / LAST_PREV).unlink(missing_ok=True)
                _record(ckpt_dir / LAST_PREV).unlink(missing_ok=True)
            for note in notes:
                logger.warning(note)
            return state, notes
        if problem != "missing":
            notes.append(f"{run_name}: checkpoint rejected: {problem}")
    for note in notes:
        logger.warning(note)
    return None, notes


def reconcile_best(ckpt_dir: Path, expected_sha: str | None) -> str | None:
    """Make ``best.pt`` match the SHA-256 recorded in the loaded state.

    Returns None when consistent, else a reason (the run must then restart from epoch 1).
    """
    best, pending = ckpt_dir / BEST, ckpt_dir / BEST_PENDING
    if expected_sha is None:
        best.unlink(missing_ok=True)
        pending.unlink(missing_ok=True)
        return None
    if pending.is_file():
        if sha256_file(pending) == expected_sha:
            os.replace(pending, best)
            logger.info("%s: promoted the staged best checkpoint", ckpt_dir.parent.name)
            return None
        pending.unlink()  # staged for an epoch that was never committed
    if best.is_file() and sha256_file(best) == expected_sha:
        return None
    return f"{BEST} is missing or does not match the SHA-256 recorded in last.pt"


def reset(ckpt_dir: Path) -> None:
    """Delete every checkpoint file (restart from epoch 1)."""
    clear_temporary(ckpt_dir)
    for path in ckpt_dir.glob("*"):
        if path.is_file():
            path.unlink()


def remove_checkpoints(ckpt_dir: Path) -> dict[str, Any]:
    """Digests of best.pt and last.pt, then delete the folder (finished sweep trials)."""
    digests: dict[str, Any] = {}
    best, last = ckpt_dir / BEST, ckpt_dir / LAST
    if best.is_file():
        digests[BEST] = best_digests(best)
    if last.is_file():
        state = torch.load(last, map_location="cpu", weights_only=False)
        digests[LAST] = {
            "file_sha256": sha256_file(last),
            "training_state_sha256": training_state_digest(state)
            if "global_step" in state
            else None,
            "epoch": state.get("epoch"),
        }
    return digests


def delete_folder(ckpt_dir: Path) -> None:
    if ckpt_dir.is_dir():
        reset(ckpt_dir)
        ckpt_dir.rmdir()
