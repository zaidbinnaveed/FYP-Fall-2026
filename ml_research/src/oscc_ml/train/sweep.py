"""Shared learning-rate sweep (SDS Appendix A; plan decision O1, primary analysis).

Every model is trained briefly with every LR in ``protocol.optimizer.lr_grid``. The chosen LR is
the one with the highest *mean over models* of each short run's best validation image-level AUC
(ties -> the lower LR), and it is applied to every model. Each model's own best LR is recorded too,
for the O1 secondary analysis. The sweep uses validation data only; test data are never read.

Output: ``runs/sweep/chosen_lr.json`` (plus one run folder per trial in ``runs/sweep/``).
Completed trials are skipped, so an interrupted sweep continues where it stopped.
"""

from __future__ import annotations

import logging
import math
from pathlib import Path
from typing import Any

from oscc_ml import journal, observe
from oscc_ml.catalog import ALL_ARCHITECTURES, is_synthetic
from oscc_ml.config import load_protocol
from oscc_ml.data.processed import read_dataset_info
from oscc_ml.paths import SWEEP_DIR_NAME
from oscc_ml.train.runner import run_training
from oscc_ml.utils.io import iso, read_json, utc_now, write_json

DEFAULT_SWEEP_EPOCHS = 5
CHOSEN_LR_FILE = "chosen_lr.json"
SELECTION_RULE = (
    "highest mean over models of the best validation image-level AUC within each short run; "
    "ties -> lower learning rate"
)
logger = logging.getLogger("oscc_ml.train")


class SweepIncompleteError(RuntimeError):
    """A trial failed or produced no validation AUC, so no LR can be chosen."""


def chosen_lr_path(runs_dir: Path) -> Path:
    return runs_dir / SWEEP_DIR_NAME / CHOSEN_LR_FILE


def select_lr(table: dict[float, dict[str, float]]) -> tuple[float, dict[float, float]]:
    means = {lr: sum(aucs.values()) / len(aucs) for lr, aucs in table.items()}
    best = max(means.values())
    chosen = min(lr for lr, m in means.items() if math.isclose(m, best, abs_tol=1e-12))
    return chosen, means


def run_sweep(
    data_root: Path,
    runs_dir: Path,
    *,
    epochs: int = DEFAULT_SWEEP_EPOCHS,
    models: tuple[str, ...] = ALL_ARCHITECTURES,
    seed: int | None = None,
    device: str = "auto",
    config_dir: Path | None = None,
    pretrained: bool = True,
) -> dict[str, Any]:
    protocol = load_protocol(config_dir)
    dataset_version = str(read_dataset_info(data_root)["dataset_version"])
    sweep_dir = runs_dir / SWEEP_DIR_NAME
    table: dict[float, dict[str, float]] = {}
    trials: list[dict[str, Any]] = []
    failures: list[str] = []
    for lr in protocol.optimizer.lr_grid:
        for model in models:
            label = f"{model} lr={lr:g}"
            try:
                run_dir = run_training(
                    model,
                    smoke=False,
                    runs_dir=sweep_dir,
                    data_root=data_root,
                    seed=seed,
                    device=device,
                    config_dir=config_dir,
                    purpose="sweep",
                    lr=lr,
                    lr_source="sweep grid",
                    epochs=epochs,
                    pretrained=pretrained,
                    resume=True,
                )
            except Exception as exc:  # keep going; report every failed trial at the end
                logger.exception("sweep trial %s failed", label)
                failures.append(f"{label}: {type(exc).__name__}: {exc}")
                continue
            metrics = read_json(run_dir / "metrics.json")
            auc = metrics.get("best_val_auc_image")
            trials.append(
                {
                    "model": model,
                    "lr": lr,
                    "best_val_auc": auc,
                    "best_epoch": metrics.get("best_epoch"),
                    "epochs_run": metrics.get("epochs_run"),
                    "training_time_seconds": metrics.get("training_time_seconds"),
                    "mean_epoch_seconds": metrics.get("mean_epoch_seconds"),
                    "run": run_dir.name,
                    "git_commit": read_json(run_dir / "run_info.json").get("git_commit"),
                    "per_epoch_record": f"{run_dir.name}/observations/epochs.jsonl",
                }
            )
            if auc is None:
                failures.append(f"{label}: no validation AUC (single-class validation split?)")
            else:
                table.setdefault(lr, {})[model] = float(auc)

    if failures:
        raise SweepIncompleteError("sweep incomplete:\n  " + "\n  ".join(failures))

    chosen, means = select_lr(table)
    ranked = sorted(means, key=lambda lr: (-means[lr], lr))
    lr_decisions = [
        {
            "lr": lr,
            "rank": rank,
            "mean_val_auc": means[lr],
            "val_auc_by_model": table[lr],
            "decision": "chosen" if lr == chosen else "rejected",
            "reason": (
                f"highest mean validation AUC over the {len(models)} models"
                + (
                    " (tie; the lower LR wins)"
                    if sum(math.isclose(m, means[chosen], abs_tol=1e-12) for m in means.values())
                    > 1
                    else ""
                )
                if lr == chosen
                else f"mean validation AUC {means[lr]:.4f} is {means[chosen] - means[lr]:.4f} "
                f"below the chosen LR {chosen:g} ({means[chosen]:.4f})"
                if not math.isclose(means[lr], means[chosen], abs_tol=1e-12)
                else f"ties with the chosen LR {chosen:g}; ties go to the lower LR"
            ),
        }
        for rank, lr in enumerate(ranked, start=1)
    ]

    def best_lr(model: str) -> float:
        # highest validation AUC for this model; ties -> lower LR
        return max(protocol.optimizer.lr_grid, key=lambda lr: (table[lr][model], -lr))

    per_model_best = {model: best_lr(model) for model in models}
    protocol_sweep = pretrained and not is_synthetic(dataset_version)
    result: dict[str, Any] = {
        "chosen_lr": chosen,
        "selection_rule": SELECTION_RULE,
        "lr_grid": list(protocol.optimizer.lr_grid),
        "epochs_per_trial": epochs,
        "models": list(models),
        "seed": protocol.seed if seed is None else seed,
        "dataset_version": dataset_version,
        "pretrained": pretrained,
        "protocol_sweep": protocol_sweep,
        "mean_val_auc_by_lr": {f"{lr:g}": means[lr] for lr in sorted(means)},
        "val_auc_table": {f"{lr:g}": table[lr] for lr in sorted(table)},
        "best_lr_per_model": {m: lr for m, lr in per_model_best.items()},
        "trials": trials,
        "lr_decisions": lr_decisions,
        "created_at": iso(utc_now()),
    }
    # Decisions first (each recorded once, even after a crash and re-run), chosen_lr.json last:
    # its presence means the sweep is complete.
    for row in lr_decisions:
        observe.record_decision_once(
            runs_dir,
            "sweep",
            f"{dataset_version} epochs={epochs} lr={row['lr']:g}",
            f"LR {row['lr']:g} {row['decision']}",
            reason=row["reason"],
            mean_val_auc=row["mean_val_auc"],
            val_auc_by_model=row["val_auc_by_model"],
            evidence=f"{SWEEP_DIR_NAME}/{CHOSEN_LR_FILE}",
        )
    write_json(chosen_lr_path(runs_dir), result)
    observe.snapshot_environment(runs_dir, device)
    journal.safely(journal.write_sweep_journal, runs_dir)
    journal.safely(journal.write_pipeline_journal, runs_dir)
    logger.info("sweep complete: chosen LR %g (mean val AUC %.4f)", chosen, means[chosen])
    return result
