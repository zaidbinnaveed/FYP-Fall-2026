"""Subprocess driver for the kill tests (tests/test_resume_kill.py); not a test module.

Runs sweep -> train-all -> evaluate on a prepared dataset, exactly as uni-run does, and can stop
itself at a named checkpoint fault point (``checkpoint.fault_point``):

    python resume_driver.py --runs R --data D --configs C --models resnet50 vit_b_16 \
        [--kill STAGE/POINT:N:KIND]

STAGE is ``sweep``, ``train`` or ``any`` (train = after chosen_lr.json exists); POINT is a fault
point name (batch, validated, best:staged, last:tmp_written, last:rotated, last:committed,
best:promoted, run:completed); N counts calls in this process; KIND is ``hard`` (the process is
killed with no clean-up: TerminateProcess / SIGKILL, like a power cut) or ``sigint`` (a real
Ctrl+C signal, handled by the stop handlers). Before killing it appends the point to
``<runs>/../kills.log`` so the test can check that every planned kill really happened.
"""

from __future__ import annotations

import argparse
import os
import signal
import sys
from pathlib import Path


def hard_kill() -> None:
    """Kill this process with no clean-up (Windows: TerminateProcess; POSIX: SIGKILL)."""
    os.kill(os.getpid(), 9 if os.name == "nt" else signal.SIGKILL)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--configs", type=Path, required=True)
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--sweep-epochs", type=int, default=2)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--kill", default=None)
    parser.add_argument(
        "--single", action="store_true", help="one training run of --models[0] (no sweep)"
    )
    args = parser.parse_args()

    from oscc_ml.eval.evaluate import evaluate_all
    from oscc_ml.train import checkpoint
    from oscc_ml.train.sweep import chosen_lr_path, run_sweep
    from oscc_ml.train.train_all import train_all

    if args.kill:
        # point names contain ':' themselves (last:rotated), so parse from the right
        parts = args.kill.split(":")
        kind, count = parts[-1], int(parts[-2])
        stage, point = ":".join(parts[:-2]).split("/", 1)
        calls = {"n": 0}
        chosen = chosen_lr_path(args.runs)
        log = args.runs.parent / "kills.log"

        def hook(name: str) -> None:
            if name != point:
                return
            in_train = chosen.is_file()
            if (stage == "sweep" and in_train) or (stage == "train" and not in_train):
                return
            calls["n"] += 1
            if calls["n"] != count:
                return
            with log.open("a", encoding="utf-8") as handle:
                handle.write(f"{args.kill}\n")
            if kind == "hard":
                hard_kill()
            elif kind == "sigint":
                signal.raise_signal(signal.SIGINT)
            else:
                raise ValueError(kind)

        checkpoint.fault_hook = hook

    common = {"device": "cpu", "config_dir": args.configs, "pretrained": False}
    if args.single:
        from oscc_ml.train.runner import run_training

        run_training(
            args.models[0],
            smoke=False,
            runs_dir=args.runs,
            data_root=args.data,
            purpose="train",
            lr=1e-4,
            lr_source="test",
            epochs=args.epochs,
            resume=True,
            **common,
        )
        return 0
    models = tuple(args.models)
    run_sweep(args.data, args.runs, epochs=args.sweep_epochs, models=models, **common)
    result = train_all(
        args.data, args.runs, models=models, epochs=args.epochs, resume=True, **common
    )
    if result.failed:
        print("\n".join(result.failed), file=sys.stderr)
        return 1
    _, failed = evaluate_all(
        args.runs,
        n_bootstrap=100,
        warmup=1,
        latency_runs=2,
        measure_gpu=False,
        config_dir=args.configs,
    )
    if failed:
        print("\n".join(failed), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:  # Ctrl+C / StopRequested reached the top: the run stopped safely
        sys.exit(130)
