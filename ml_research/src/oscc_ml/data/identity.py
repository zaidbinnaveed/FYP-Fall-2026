"""Identity of a prepared dataset that does not depend on where the raw data came from.

The same Kaggle release can arrive as our zip (``oscc_kaggle_kebede_v1.zip``, top folder
``kaggle_kebede/``), as the extracted folder, or as the Kaggle dataset attached to a notebook
(``/kaggle/input/...``). ``prepare`` makes the same decisions for all three; only
``original_path`` carries the location prefix. The **manifest identity** is the SHA-256 of
``manifest.csv`` with:

* ``original_path`` cut to start at its ``train/``, ``val/`` or ``test/`` folder;
* the patch-stage columns removed (``n_patches``, ``n_grid_tiles``, ``tiling_mode``), because a
  ``prepare --manifest-only`` dry run leaves them empty;
* rows sorted by ``image_id``, LF line endings.

It covers every hash, duplicate, label-conflict, group and split decision. The expected value for
the real dataset is recorded in ``configs/data/expected_manifest.json`` (from the verified dry run
of 22 Nov 2026, ADR-0005); ``check_expected`` refuses any other result.
"""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from typing import Any

import pandas as pd

from oscc_ml.config import config_dir

PATCH_COLUMNS = ("n_patches", "n_grid_tiles", "tiling_mode")
SPLIT_FOLDERS = ("train", "val", "test")
EXPECTED_FILE = Path("data") / "expected_manifest.json"


class ManifestMismatchError(RuntimeError):
    """The prepared dataset is not the one the protocol and the results were defined on."""


def _normalise_path(path: str) -> str:
    parts = path.replace("\\", "/").split("/")
    for i, part in enumerate(parts):
        if part in SPLIT_FOLDERS:
            return "/".join(parts[i:])
    return "/".join(parts)


def manifest_identity(manifest_csv: Path) -> str:
    frame = pd.read_csv(manifest_csv, dtype=str, keep_default_na=False)
    frame = frame.drop(columns=[c for c in PATCH_COLUMNS if c in frame.columns])
    frame["original_path"] = frame["original_path"].map(_normalise_path)
    frame = frame.sort_values("image_id", kind="mergesort").reset_index(drop=True)
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False, lineterminator="\n")
    return hashlib.sha256(buffer.getvalue().encode("utf-8")).hexdigest()


REVIEW_METADATA = ("reason", "evidence", "reviewer", "date")


def data_settings(settings: Any) -> Any:
    """Prepare settings without the review metadata of reviewed duplicate pairs (who reviewed and
    when does not change the data; the pair files and hashes do)."""
    if not isinstance(settings, dict):
        return settings
    out = dict(settings)
    reviewed = out.get("reviewed_duplicates")
    if isinstance(reviewed, dict) and isinstance(reviewed.get("pairs"), list):
        out["reviewed_duplicates"] = {
            **reviewed,
            "pairs": [
                {k: v for k, v in pair.items() if k not in REVIEW_METADATA}
                if isinstance(pair, dict)
                else pair
                for pair in reviewed["pairs"]
            ],
        }
    return out


def dataset_identity(data_root: Path, dataset_info: dict[str, Any]) -> str:
    """Identity used by the resume check: dataset version, prepare settings and the manifest
    identity (never input paths). Synthetic test datasets have no manifest: their dataset.json
    without timestamps is used instead."""
    manifest = data_root / "manifest.csv"
    if manifest.is_file():
        stable: dict[str, Any] = {
            "dataset_version": dataset_info.get("dataset_version"),
            "settings": data_settings(dataset_info.get("settings")),
            "manifest_identity": manifest_identity(manifest),
        }
    else:
        stable = {k: v for k, v in dataset_info.items() if not k.endswith("_at")}
    text = json.dumps(stable, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(text.encode()).hexdigest()


def load_expected(directory: Path | None = None) -> dict[str, Any] | None:
    path = (directory or config_dir()) / EXPECTED_FILE
    if not path.is_file():
        return None
    data: dict[str, Any] = json.loads(path.read_text("utf-8"))
    return data


def check_expected(
    data_root: Path, dataset_version: str, directory: Path | None = None
) -> str | None:
    """Compare the prepared manifest with the recorded expectation for this dataset version.

    Returns a one-line confirmation, None when no expectation is recorded for this version, and
    raises ManifestMismatchError on any difference.
    """
    expected = load_expected(directory)
    if expected is None or expected.get("dataset_version") != dataset_version:
        return None
    manifest = data_root / "manifest.csv"
    if not manifest.is_file():
        raise ManifestMismatchError(f"{manifest} not found: run prepare first")
    actual = manifest_identity(manifest)
    if actual != expected["manifest_identity_sha256"]:
        raise ManifestMismatchError(
            f"the prepared manifest identity is {actual}, but {dataset_version} is defined by "
            f"{expected['manifest_identity_sha256']} ({expected.get('source', 'see ')}"
            f"{EXPECTED_FILE}). This is a different dataset or a different prepare: STOP and "
            "check the raw data; do not train on it."
        )
    return (
        f"manifest identity {actual[:16]}... matches the recorded {dataset_version} "
        f"({expected.get('kept_images')} kept images)"
    )
