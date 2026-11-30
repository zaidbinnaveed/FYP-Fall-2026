"""Independent sanity checks of the FYP-I results (Part 3), from the saved run folders only.

It imports nothing from ``oscc_ml``. Inputs: the runs folder after ``oscc-ml import-results``
(image runs + sweep + tabular runs), the pack's ``results_small.zip`` (file times), the tabular
shortcut cues CSV and the run log. Every metric is recomputed with scikit-learn / NumPy from the
prediction CSVs and compared with what ``oscc-ml evaluate`` recorded:

1. image probability = mean of its patch probabilities (image runs);
2. AUC, accuracy, precision, recall, F1, specificity and the confusion matrix at the recorded tau;
3. tau recomputed from the validation predictions (max F1 among thresholds with recall >= 0.95,
   ties -> lower threshold);
4. outcome counts (oscc_suspected / inconclusive / non_oscc with margin m);
5. ECE (10 equal-width bins), per-magnification AUC / recall / specificity;
6. an independent grouped bootstrap of the test AUC (different RNG; CIs must be close, not equal);
7. split hygiene: same 176 test images and labels in every run, no image or group shared between
   validation and test;
8. test-set access: sweep trials hold no test files, ``metrics.json`` (written by training) has no
   test keys, test files are dated after training ended and come from ``best.pt``;
9. determinism: the first two training epochs vs the sweep trial at the chosen LR (every logged
   field except wall-clock time);
10. colour shortcut: the colour-histogram baseline is refitted (HistGradientBoosting, defaults,
    train only) and the image models are scored where colour alone fails.

    python -I scripts/audit/verify_results_independent.py --runs <runs> \
        --results-zip <results_small.zip> --cues data/processed/tabular/oscc_shortcut_cues_v1.csv \
        --out <folder>
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

TOL = 1e-9
TARGET_RECALL = 0.95
NAMES = {
    "resnet50": "ResNet50",
    "efficientnet_b0": "EfficientNet-B0",
    "densenet121": "DenseNet121",
    "vit_b_16": "ViT-B/16",
    "tab_logreg": "Logistic regression (tabular)",
    "tab_random_forest": "Random forest (tabular)",
    "tab_gradient_boosting": "Gradient boosting (tabular)",
}
IMAGE_ARCHS = ("resnet50", "efficientnet_b0", "densenet121", "vit_b_16")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def arrays(rows: list[dict[str, str]]) -> tuple[np.ndarray, np.ndarray]:
    return (
        np.array([int(r["label"]) for r in rows]),
        np.array([float(r["oscc_probability"]) for r in rows]),
    )


def at_tau(y: np.ndarray, p: np.ndarray, tau: float) -> dict[str, Any]:
    pred = (p >= tau).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "accuracy": accuracy_score(y, pred),
        "precision": precision_score(y, pred, zero_division=0),
        "recall": recall_score(y, pred),
        "f1": f1_score(y, pred),
        "specificity": tn / (tn + fp),
        "confusion": {"tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn)},
    }


def tau_from_val(y: np.ndarray, p: np.ndarray) -> float:
    best_t, best_f1 = None, -1.0
    for t in np.unique(p):  # ascending, so a tie keeps the lower threshold
        pred = (p >= t).astype(int)
        if recall_score(y, pred) < TARGET_RECALL:
            continue
        f1 = f1_score(y, pred)
        if f1 > best_f1 + 1e-15:
            best_t, best_f1 = float(t), f1
    if best_t is None:
        raise ValueError("no threshold reaches the target recall")
    return best_t


def ece(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    total = 0.0
    for i in range(bins):
        lo, hi = i / bins, (i + 1) / bins
        sel = (p >= lo) & ((p < hi) if i < bins - 1 else (p <= hi))
        if sel.any():
            total += sel.sum() / len(p) * abs(p[sel].mean() - y[sel].mean())
    return total


def outcomes(y: np.ndarray, p: np.ndarray, tau: float, m: float) -> dict[str, dict[str, int]]:
    def label(v: float) -> str:
        if v >= tau + m:
            return "oscc_suspected"
        if v >= tau - m:
            return "inconclusive"
        return "non_oscc"

    out: dict[str, dict[str, int]] = {"oscc": {}, "non_oscc": {}}
    for yi, pi in zip(y, p, strict=True):
        key = "oscc" if yi == 1 else "non_oscc"
        out[key][label(pi)] = out[key].get(label(pi), 0) + 1
    return out


def grouped_bootstrap_auc(
    y: np.ndarray, p: np.ndarray, groups: list[str], n: int = 2000
) -> tuple[float, float]:
    rng = np.random.default_rng(20261130)
    uniq = sorted(set(groups))
    idx_by_group = {g: [i for i, gi in enumerate(groups) if gi == g] for g in uniq}
    stats = []
    for _ in range(n):
        pick = rng.integers(0, len(uniq), len(uniq))
        idx = np.concatenate([idx_by_group[uniq[k]] for k in pick])
        if len(set(y[idx])) == 2:
            stats.append(roc_auc_score(y[idx], p[idx]))
    return float(np.percentile(stats, 2.5)), float(np.percentile(stats, 97.5))


def close(a: float, b: float, tol: float = TOL) -> bool:
    return abs(float(a) - float(b)) <= tol


def parse_time(value: str) -> dt.datetime:
    return dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


class Checks:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, bool, str]] = []

    def add(self, section: str, name: str, ok: bool, detail: str = "") -> None:
        self.rows.append((section, name, bool(ok), detail))

    @property
    def failures(self) -> int:
        return sum(1 for r in self.rows if not r[2])


def find_runs(runs: Path) -> dict[str, Path]:
    found: dict[str, Path] = {}
    for d in sorted(runs.iterdir()):
        if not (d / "evaluation.json").is_file() or d.name.endswith("_mag"):
            continue
        arch = json.loads((d / "evaluation.json").read_text("utf-8"))["architecture"]
        if arch in found:
            raise SystemExit(f"two runs for {arch}: {found[arch].name}, {d.name}")
        found[arch] = d
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--results-zip", type=Path, required=True)
    ap.add_argument("--cues", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    checks = Checks()
    runs = find_runs(args.runs)
    summary: dict[str, Any] = {"runs": {k: v.name for k, v in runs.items()}, "models": {}}
    for arch in NAMES:
        checks.add("inputs", f"run present: {NAMES[arch]}", arch in runs)

    test_sets: dict[str, dict[str, int]] = {}
    test_probs: dict[str, dict[str, float]] = {}
    taus: dict[str, float] = {}
    for arch, run in runs.items():
        name = NAMES[arch]
        ev = json.loads((run / "evaluation.json").read_text("utf-8"))
        test_rows = read_csv(run / "predictions" / "test_images.csv")
        val_rows = read_csv(run / "predictions" / "val_images.csv")
        y, p = arrays(test_rows)
        yv, pv = arrays(val_rows)
        test_sets[arch] = {r["image_id"]: int(r["label"]) for r in test_rows}
        test_probs[arch] = {r["image_id"]: float(r["oscc_probability"]) for r in test_rows}

        # 1. image = mean of patches
        if arch in IMAGE_ARCHS:
            for split, rows in (("test", test_rows), ("val", val_rows)):
                acc: dict[str, list[float]] = {}
                for r in read_csv(run / "predictions" / f"{split}_patches.csv"):
                    acc.setdefault(r["image_id"], []).append(float(r["oscc_probability"]))
                worst = max(
                    abs(np.mean(acc[r["image_id"]]) - float(r["oscc_probability"])) for r in rows
                )
                n_ok = all(len(acc[r["image_id"]]) == int(r["n_patches"]) for r in rows)
                checks.add(
                    "aggregation",
                    f"{name} {split}: image prob = mean of patch probs",
                    worst <= 1e-6 and n_ok and len(acc) == len(rows),
                    f"max |diff| {worst:.2e}",
                )

        # 2. metrics at tau
        tau = float(ev["threshold"]["threshold"])
        taus[arch] = tau
        auc = roc_auc_score(y, p)
        m = at_tau(y, p, tau)
        rec = ev["test"]
        checks.add(
            "metrics",
            f"{name}: AUC",
            close(auc, rec["auc_roc"]["estimate"]),
            f"sklearn {auc:.6f} vs recorded {rec['auc_roc']['estimate']:.6f}",
        )
        for key in ("accuracy", "precision", "recall", "f1", "specificity"):
            checks.add(
                "metrics",
                f"{name}: {key} at tau",
                close(m[key], rec[key]["estimate"]),
                f"{m[key]:.6f} vs {rec[key]['estimate']:.6f}",
            )
        checks.add(
            "metrics",
            f"{name}: confusion matrix",
            m["confusion"]
            == {k: ev["test_at_tau"]["confusion_matrix"][k] for k in ("tp", "fp", "fn", "tn")},
            json.dumps(m["confusion"]),
        )

        # 3. tau from validation
        tau_ind = tau_from_val(yv, pv)
        checks.add(
            "threshold",
            f"{name}: tau from validation",
            close(tau_ind, tau, 1e-12),
            f"independent {tau_ind:.6f} vs recorded {tau:.6f}",
        )

        # 4. outcomes
        mrg = float(ev["inconclusive_margin"])
        out = outcomes(y, p, tau, mrg)
        rec_out = {
            k: {kk: vv for kk, vv in v.items() if vv} for k, v in ev["test_outcomes"].items()
        }
        checks.add(
            "outcomes",
            f"{name}: outcome counts (m = {mrg})",
            out == rec_out,
            json.dumps(out, sort_keys=True),
        )

        # 5. calibration, per magnification
        e_t, e_v = ece(y, p), ece(yv, pv)
        cal = ev["calibration"]
        checks.add(
            "calibration",
            f"{name}: ECE test / val",
            close(e_t, cal["test"]["ece"], 1e-6) and close(e_v, cal["validation"]["ece"], 1e-6),
            f"{e_t:.4f} / {e_v:.4f} vs {cal['test']['ece']:.4f} / {cal['validation']['ece']:.4f}",
        )
        mags = {}
        for mag in sorted({r["magnification"] for r in test_rows}):
            sel = np.array([r["magnification"] == mag for r in test_rows])
            mm = at_tau(y[sel], p[sel], tau)
            mags[mag] = {
                "n": int(sel.sum()),
                "auc": roc_auc_score(y[sel], p[sel]),
                "recall": mm["recall"],
                "specificity": mm["specificity"],
                "fn": mm["confusion"]["fn"],
                "fp": mm["confusion"]["fp"],
            }
            r_mag = ev["test_by_magnification"][mag]
            checks.add(
                "magnification",
                f"{name} {mag}: AUC / recall / specificity",
                close(mags[mag]["auc"], r_mag["auc_roc"])
                and close(mm["recall"], r_mag["recall"])
                and close(mm["specificity"], r_mag["specificity"]),
                f"n {sel.sum()}, AUC {mags[mag]['auc']:.4f}",
            )

        # 6. independent bootstrap
        lo, hi = grouped_bootstrap_auc(y, p, [r["group_id"] for r in test_rows])
        r_lo, r_hi = rec["auc_roc"]["ci_low"], rec["auc_roc"]["ci_high"]
        checks.add(
            "bootstrap",
            f"{name}: AUC 95% CI close to recorded (|diff| <= 0.015)",
            abs(lo - r_lo) <= 0.015 and abs(hi - r_hi) <= 0.015,
            f"independent [{lo:.3f}, {hi:.3f}] vs recorded [{r_lo:.3f}, {r_hi:.3f}]",
        )

        # 7. hygiene
        val_ids = {r["image_id"] for r in val_rows}
        val_groups = {r["group_id"] for r in val_rows}
        checks.add(
            "hygiene",
            f"{name}: no image or group in both val and test",
            not (val_ids & set(test_sets[arch]))
            and not (val_groups & {r["group_id"] for r in test_rows}),
        )

        summary["models"][arch] = {
            "name": name,
            "tau": tau,
            "tau_independent": tau_ind,
            "auc": auc,
            **{k: m[k] for k in ("accuracy", "precision", "recall", "f1", "specificity")},
            "confusion": m["confusion"],
            "ece_test": e_t,
            "ece_val": e_v,
            "auc_ci_independent": [lo, hi],
            "auc_ci_recorded": [r_lo, r_hi],
            "by_magnification": mags,
            "outcomes": out,
            "checkpoint_epoch": ev.get("test_predictions", {}).get("checkpoint_epoch"),
            "test_source": ev.get("test_predictions", {}).get("source"),
        }

    ref = test_sets[next(iter(test_sets))]
    checks.add(
        "hygiene",
        "all runs: same test images and labels",
        all(s == ref for s in test_sets.values()),
        f"{len(ref)} images",
    )

    # 8. test access
    with zipfile.ZipFile(args.results_zip) as z:
        names = z.namelist()
        times = {i.filename: dt.datetime(*i.date_time) for i in z.infolist()}
    sweep_test = [n for n in names if n.startswith("sweep/") and "test" in n.rsplit("/", 1)[-1]]
    checks.add(
        "test access", "sweep trials hold no test files", not sweep_test, f"{len(sweep_test)} found"
    )
    for arch in IMAGE_ARCHS:
        run = runs[arch]
        metrics = json.loads((run / "metrics.json").read_text("utf-8"))
        # the only allowed test key is the runner's note that evaluate makes the test predictions
        note = "made by `oscc-ml evaluate` from checkpoints/best.pt"
        test_keys = [
            k
            for k in metrics
            if "test" in k.lower() and not (k == "test_predictions" and metrics[k] == note)
        ]
        checks.add(
            "test access",
            f"{NAMES[arch]}: training metrics.json has no test results",
            not test_keys,
            ",".join(test_keys) or f"only the note '{note}'",
        )
        events = [
            json.loads(line)
            for line in (run / "events.jsonl").read_text("utf-8").splitlines()
            if line.strip()
        ]
        done = max(parse_time(e["time"]) for e in events if e["event"] == "completed")
        t_test = times[f"{run.name}/predictions/test_images.csv"]
        checks.add(
            "test access",
            f"{NAMES[arch]}: test predictions written after training ended",
            t_test > done,
            f"training completed {done:%H:%M:%S}, test file {t_test:%H:%M:%S}",
        )
        checks.add(
            "test access",
            f"{NAMES[arch]}: test predictions from best.pt",
            summary["models"][arch]["test_source"] == "checkpoints/best.pt",
        )
        log = (run / "run.log").read_text("utf-8").lower()
        checks.add(
            "test access", f"{NAMES[arch]}: training run.log never mentions test", "test" not in log
        )

    # 9. determinism: training epochs 1-2 vs the sweep trial at the chosen LR
    chosen = json.loads((args.runs / "sweep" / "chosen_lr.json").read_text("utf-8"))
    lr = chosen["chosen_lr"]
    det: dict[str, Any] = {}
    for arch in IMAGE_ARCHS:
        trial = next(t for t in chosen["trials"] if t["model"] == arch and t["lr"] == lr)
        sweep_ep = [
            json.loads(x)
            for x in (args.runs / "sweep" / trial["per_epoch_record"])
            .read_text("utf-8")
            .splitlines()
            if x.strip()
        ]
        train_ep = [
            json.loads(x)
            for x in (runs[arch] / "observations" / "epochs.jsonl").read_text("utf-8").splitlines()
            if x.strip()
        ]
        diffs = []
        for a, b in zip(sweep_ep[:2], train_ep[:2], strict=True):
            for key in sorted(set(a) | set(b)):
                if key == "epoch_seconds":
                    continue
                if a.get(key) != b.get(key):
                    diffs.append(f"epoch {a['epoch']} {key}")
        det[arch] = {
            "sweep_trial": trial["run"],
            "epochs_compared": 2,
            "fields_compared": sorted(set(sweep_ep[0]) - {"epoch_seconds"}),
            "differences": diffs,
            "train_loss": [e["train_loss"] for e in train_ep[:2]],
            "val_auc": [e["val_auc"] for e in train_ep[:2]],
        }
        checks.add(
            "determinism",
            f"{NAMES[arch]}: epochs 1-2 identical to sweep trial {trial['run']}",
            not diffs,
            "; ".join(diffs) or "all logged fields bit-identical except wall time",
        )
    summary["determinism"] = det

    # 10. colour shortcut
    cues = read_csv(args.cues)
    cols = [c for c in cues[0] if c.startswith("ghist_")]
    tr = [r for r in cues if r["split"] == "train"]
    te = [r for r in cues if r["split"] == "test"]
    clf = HistGradientBoostingClassifier().fit(
        np.array([[float(r[c]) for c in cols] for r in tr]), np.array([int(r["label"]) for r in tr])
    )
    yc = np.array([int(r["label"]) for r in te])
    pc = clf.predict_proba(np.array([[float(r[c]) for c in cols] for r in te]))[:, 1]
    colour_auc = roc_auc_score(yc, pc)
    checks.add(
        "shortcut",
        "colour-histogram baseline reproduced (recorded test AUC 0.904)",
        round(colour_auc, 3) == 0.904,
        f"refit AUC {colour_auc:.4f}",
    )
    checks.add(
        "shortcut",
        "cues test images = run test images",
        {r["image_id"]: int(r["label"]) for r in te} == ref,
    )
    colour = {r["image_id"]: float(v) for r, v in zip(te, pc, strict=True)}
    ids = sorted(ref)
    yy = np.array([ref[i] for i in ids])
    cc = np.array([colour[i] for i in ids])
    wrong = (cc >= 0.5).astype(int) != yy
    sc: dict[str, Any] = {
        "colour_auc": colour_auc,
        "n_colour_wrong_at_0_5": int(wrong.sum()),
        "colour_wrong_by_class": {
            "oscc": int((wrong & (yy == 1)).sum()),
            "non_oscc": int((wrong & (yy == 0)).sum()),
        },
        "models": {},
    }
    for arch in runs:
        pp = np.array([test_probs[arch][i] for i in ids])
        pred = (pp >= taus[arch]).astype(int)
        rho = spearmanr(pp, cc).statistic
        sc["models"][arch] = {
            "spearman_with_colour": float(rho),
            "accuracy_where_colour_wrong": float((pred[wrong] == yy[wrong]).mean()),
            "auc_where_colour_wrong": (
                float(roc_auc_score(yy[wrong], pp[wrong])) if len(set(yy[wrong])) == 2 else None
            ),
            "accuracy_where_colour_right": float((pred[~wrong] == yy[~wrong]).mean()),
        }
    summary["shortcut"] = sc

    summary["checks"] = [
        {"section": s, "check": n, "pass": ok, "detail": d} for s, n, ok, d in checks.rows
    ]
    summary["failures"] = checks.failures
    (args.out / "results_sanity.json").write_text(json.dumps(summary, indent=2), "utf-8")
    write_markdown(args.out / "RESULTS_SANITY_CHECKS.md", summary, checks)
    print(f"{len(checks.rows) - checks.failures}/{len(checks.rows)} checks passed")
    for s, n, ok, d in checks.rows:
        if not ok:
            print(f"FAIL [{s}] {n}: {d}")
    return 1 if checks.failures else 0


def write_markdown(path: Path, s: dict[str, Any], checks: Checks) -> None:
    L = [
        "# FYP-I results: independent sanity checks",
        "",
        "_Generated by `ml_research/scripts/audit/verify_results_independent.py` from the run "
        "folders (no `oscc_ml` import); do not edit by hand._",
        "",
        f"**{len(checks.rows) - checks.failures} of {len(checks.rows)} checks passed.**",
        "",
        "## Headline test metrics recomputed with scikit-learn (image level, at each tau)",
        "",
        "| Model | AUC-ROC | Accuracy | Precision | Recall | Specificity | F1 | tau (recorded = "
        "recomputed) | TP / FP / FN / TN |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for m in s["models"].values():
        c = m["confusion"]
        same = "yes" if close(m["tau"], m["tau_independent"], 1e-12) else "NO"
        L.append(
            f"| {m['name']} | {m['auc']:.3f} | {m['accuracy']:.3f} | {m['precision']:.3f} | "
            f"{m['recall']:.3f} | {m['specificity']:.3f} | {m['f1']:.3f} | {m['tau']:.3f} "
            f"({same}) | {c['tp']} / {c['fp']} / {c['fn']} / {c['tn']} |"
        )
    L += [
        "",
        "## Per magnification (test, at tau)",
        "",
        "| Model | Magnification | n | AUC | Recall | Specificity | FN | FP |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for m in s["models"].values():
        for mag, v in m["by_magnification"].items():
            L.append(
                f"| {m['name']} | {mag} | {v['n']} | {v['auc']:.3f} | {v['recall']:.3f} | "
                f"{v['specificity']:.3f} | {v['fn']} | {v['fp']} |"
            )
    L += [
        "",
        "## Calibration and outcome bands (test)",
        "",
        "| Model | ECE val | ECE test | OSCC: suspected / inconclusive / non_oscc | "
        "non-OSCC: suspected / inconclusive / non_oscc |",
        "| --- | ---: | ---: | --- | --- |",
    ]
    for m in s["models"].values():
        o = m["outcomes"]

        def trio(d: dict[str, int]) -> str:
            return " / ".join(
                str(d.get(k, 0)) for k in ("oscc_suspected", "inconclusive", "non_oscc")
            )

        L.append(
            f"| {m['name']} | {m['ece_val']:.3f} | {m['ece_test']:.3f} | {trio(o['oscc'])} | "
            f"{trio(o['non_oscc'])} |"
        )
    sc = s["shortcut"]
    L += [
        "",
        "## Colour shortcut",
        "",
        f"Colour-histogram baseline refitted on train only: test AUC **{sc['colour_auc']:.3f}**. "
        f"At 0.5 it misclassifies {sc['n_colour_wrong_at_0_5']} test images "
        f"({sc['colour_wrong_by_class']['oscc']} OSCC, {sc['colour_wrong_by_class']['non_oscc']} "
        "non-OSCC).",
        "",
        "| Model | Spearman with colour score | Accuracy where colour is wrong | AUC where colour "
        "is wrong | Accuracy where colour is right |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for arch, v in sc["models"].items():
        a = "n/a" if v["auc_where_colour_wrong"] is None else f"{v['auc_where_colour_wrong']:.3f}"
        L.append(
            f"| {NAMES[arch]} | {v['spearman_with_colour']:.3f} | "
            f"{v['accuracy_where_colour_wrong']:.3f} | {a} | "
            f"{v['accuracy_where_colour_right']:.3f} |"
        )
    L += [
        "",
        "## Determinism (GPU): training epochs 1-2 vs the sweep trial at the chosen LR",
        "",
        "| Model | Sweep trial | Epoch 1-2 train loss | Epoch 1-2 val AUC | Differences |",
        "| --- | --- | --- | --- | --- |",
    ]
    for arch, d in s["determinism"].items():
        L.append(
            f"| {NAMES[arch]} | `{d['sweep_trial']}` | "
            f"{d['train_loss'][0]:.10f}, {d['train_loss'][1]:.10f} | "
            f"{d['val_auc'][0]:.10f}, {d['val_auc'][1]:.10f} | "
            f"{', '.join(d['differences']) or 'none'} |"
        )
    if s["determinism"]:
        first = next(iter(s["determinism"].values()))
        L += [
            "",
            "Fields compared per epoch (all except `epoch_seconds`): "
            + ", ".join(f"`{f}`" for f in first["fields_compared"])
            + ".",
        ]
    L += [
        "",
        "## All checks",
        "",
        "| Section | Check | Result | Detail |",
        "| --- | --- | --- | --- |",
    ]
    for sec, n, ok, d in checks.rows:
        L.append(f"| {sec} | {n} | {'pass' if ok else '**FAIL**'} | {d} |")
    path.write_text("\n".join(L) + "\n", "utf-8")


if __name__ == "__main__":
    sys.exit(main())
