"""Local URIs must stay inside the configured folder (path traversal is rejected)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from inference_service.errors import InferenceError
from inference_service.uris import resolve_local_uri


@pytest.fixture
def root(tmp_path: Path) -> Path:
    folder = tmp_path / "uploads"
    (folder / "sub").mkdir(parents=True)
    (folder / "sub" / "a.png").write_bytes(b"x")
    (tmp_path / "secret.txt").write_bytes(b"x")
    return folder


def test_relative_absolute_and_file_uri_inside_root(root: Path) -> None:
    target = (root / "sub" / "a.png").resolve()
    assert resolve_local_uri("sub/a.png", root, "image_uri") == target
    assert resolve_local_uri(str(target), root, "image_uri") == target
    assert resolve_local_uri(target.as_uri(), root, "image_uri") == target


@pytest.mark.parametrize(
    "uri", ["../secret.txt", "sub/../../secret.txt", "sub/../../uploads/../secret.txt"]
)
def test_traversal_is_rejected(root: Path, uri: str) -> None:
    with pytest.raises(InferenceError) as info:
        resolve_local_uri(uri, root, "image_uri")
    assert info.value.status_code == 422
    assert info.value.error_code == "VALIDATION_ERROR"


def test_absolute_path_and_file_uri_outside_root_are_rejected(root: Path) -> None:
    outside = (root.parent / "secret.txt").resolve()
    for uri in (str(outside), outside.as_uri()):
        with pytest.raises(InferenceError) as info:
            resolve_local_uri(uri, root, "image_uri")
        assert info.value.status_code == 422


def test_sibling_folder_with_common_prefix_is_rejected(root: Path) -> None:
    sibling = root.parent / "uploads-evil"
    sibling.mkdir()
    (sibling / "x.png").write_bytes(b"x")
    with pytest.raises(InferenceError):
        resolve_local_uri(str(sibling / "x.png"), root, "image_uri")


@pytest.mark.skipif(os.name == "nt", reason="symlinks need extra privileges on Windows")
def test_symlink_escaping_root_is_rejected(root: Path) -> None:
    (root / "link.txt").symlink_to(root.parent / "secret.txt")
    with pytest.raises(InferenceError):
        resolve_local_uri("link.txt", root, "image_uri")


@pytest.mark.parametrize(
    "uri", ["s3://bucket/a.png", "http://example.org/a.png", "file://otherhost/a.png", "a\x00.png"]
)
def test_other_schemes_hosts_and_nul_are_rejected(root: Path, uri: str) -> None:
    with pytest.raises(InferenceError) as info:
        resolve_local_uri(uri, root, "image_uri")
    assert info.value.status_code == 422


def test_missing_file_is_not_found(root: Path) -> None:
    with pytest.raises(InferenceError) as info:
        resolve_local_uri("sub/missing.png", root, "image_uri")
    assert info.value.status_code == 404


def test_no_configured_folder_is_unavailable() -> None:
    with pytest.raises(InferenceError) as info:
        resolve_local_uri("a.png", None, "image_uri")
    assert info.value.status_code == 503
