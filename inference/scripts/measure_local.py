"""Measure the service code path on real images, one model per child process (CPU).

Each model runs in its own process, one after the other (never two torch processes at once), so
the peak memory of a process is the peak for that model: imports + model load + inference on all
images + explanation maps. Requests go through ``POST /internal/infer`` of ``create_app`` built
from the environment (the same settings as ``uvicorn``), so the numbers are the service's own.

    uv run python scripts/measure_local.py --images test/Normal/a.jpg test/OSCC/b.jpg \
        --models vit_b_16 efficientnet_b0 --out E:/oscc-work/inference-check/results.json

Image paths are relative to INFERENCE_UPLOAD_DIR. The folder name above each image
(``Normal``/``OSCC``) is recorded as ``folder_label``.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def peak_memory_mb() -> float:
    """Peak resident memory of this process so far (Windows: peak working set)."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = Counters()
        counters.cb = ctypes.sizeof(Counters)
        kernel32, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(Counters),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        if not psapi.GetProcessMemoryInfo(
            kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb
        ):
            raise OSError(ctypes.get_last_error(), "GetProcessMemoryInfo failed")
        return counters.PeakWorkingSetSize / 2**20
    import resource

    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # Linux: KiB


def recorded_prediction(version_tag: str, image: str) -> dict[str, Any] | None:
    """This image's probability in the run's own val/test predictions (written by training and
    ``oscc-ml evaluate``, GPU + AMP), matched by ``image_id = <source>-<sha256[:16]>``."""
    runs_dir, upload_dir = os.environ.get("MODEL_RUNS_DIR"), os.environ.get("INFERENCE_UPLOAD_DIR")
    if not runs_dir or not upload_dir:
        return None
    digest = hashlib.sha256((Path(upload_dir) / image).read_bytes()).hexdigest()[:16]
    for split in ("val", "test"):
        path = Path(runs_dir) / version_tag / "predictions" / f"{split}_images.csv"
        if not path.is_file():
            continue
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["image_id"].endswith(f"-{digest}"):
                    return {
                        "split": split,
                        "image_id": row["image_id"],
                        "oscc_probability": float(row["oscc_probability"]),
                        "n_patches": int(row["n_patches"]),
                    }
    return None


def worker(architecture: str, images: list[str]) -> dict[str, Any]:
    from fastapi.testclient import TestClient

    from inference_service.main import create_app

    started = time.perf_counter()
    client = TestClient(create_app(), raise_server_exceptions=False)
    models = client.get("/internal/models").json()
    spec = next(m for m in models if m["architecture"] == architecture)
    peak_after_startup = peak_memory_mb()
    results = []
    for image in images:
        request_started = time.perf_counter()
        response = client.post(
            "/internal/infer",
            json={"image_uri": image, "model_version_ids": [spec["model_version_id"]]},
        )
        wall_ms = round((time.perf_counter() - request_started) * 1000)
        if response.status_code != 200:
            results.append(
                {"image": image, "status": response.status_code, "error": response.json()}
            )
            continue
        [item] = response.json()
        results.append(
            {
                "image": image,
                "folder_label": Path(image).parent.name,
                "status": 200,
                "oscc_probability": item["oscc_probability"],
                "outcome": item["outcome"],
                "patch_count": item["patch_count"],
                "tiling_mode": item["tiling_mode"],
                "he_check_passed": item["he_check"]["passed"],
                "inference_ms": item["inference_ms"],
                "explanation_ms": item["explanation_ms"],
                "model_load_ms": item["model_load_ms"],
                "request_wall_ms": wall_ms,
                "explanation_map_uri": item["explanation_map_uri"],
                "peak_memory_mb_so_far": round(peak_memory_mb(), 1),
                "recorded_in_run": recorded_prediction(spec["version_tag"], image),
            }
        )
    import torch

    return {
        "architecture": architecture,
        "model_version_id": spec["model_version_id"],
        "version_tag": spec["version_tag"],
        "decision_threshold": spec["decision_threshold"],
        "inconclusive_margin": spec["inconclusive_margin"],
        "is_default": spec["is_default"],
        "torch": torch.__version__,
        "torch_threads": torch.get_num_threads(),
        "peak_memory_mb_after_startup": round(peak_after_startup, 1),
        "peak_memory_mb": round(peak_memory_mb(), 1),
        "process_seconds": round(time.perf_counter() - started, 1),
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--images", nargs="+", required=True)
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--worker", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(worker(args.worker, args.images)))
        return
    if args.out is None:
        parser.error("--out is required")
    runs = []
    for architecture in args.models:
        command = [
            sys.executable,
            str(Path(__file__).resolve()),
            "--worker",
            architecture,
            "--images",
            *args.images,
            "--models",
            architecture,
        ]
        env = {**os.environ, "PYTHONPATH": str(ROOT), "LOG_LEVEL": "WARNING"}
        done = subprocess.run(  # noqa: S603
            command, cwd=ROOT, env=env, capture_output=True, text=True, check=True
        )
        runs.append(json.loads(done.stdout.strip().splitlines()[-1]))
    report = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "generated_by": "inference/scripts/measure_local.py",
        "machine": {
            "platform": platform.platform(),
            "processor": platform.processor(),
            "cpu_count": os.cpu_count(),
            "python": platform.python_version(),
        },
        "settings": {
            key: os.environ.get(key)
            for key in (
                "MODEL_CHECKPOINT_DIR",
                "MODEL_RUNS_DIR",
                "INFERENCE_UPLOAD_DIR",
                "EXPLANATION_DIR",
                "DEFAULT_MODEL",
                "MAX_LOADED_MODELS",
                "INFERENCE_BATCH_SIZE",
                "EXPLAIN_BATCH_SIZE",
            )
        },
        "notes": [
            "inference_ms = tiling + patch scoring (ViT: includes attention rollout hooks); "
            "explanation_ms = Grad-CAM pass (CNN) or stitching + PNG; model_load_ms only on the "
            "first request of a process.",
            "peak_memory_mb is the peak working set of the child process for that model.",
            "recorded_in_run: the same image in the run's val/test predictions (GPU, AMP); null "
            "means the image is not in val/test (training split or excluded).",
        ],
        "runs": runs,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", "utf-8")
    print(args.out)


if __name__ == "__main__":
    main()
