"""``oscc-ml``: one CLI for the laptop, the university GPU machine and Colab/Kaggle.

Pipeline (each step resumable; see docs and scripts/uni_*):
    sweep -> train-all -> evaluate -> report -> pack-results  (import-results at home)
Data: prepare (raw zip/folder -> manifest, dedup, split, patches), make-sample, check-leakage.
University: uni-run (prepare -> sweep -> train-all -> evaluate -> report -> pack-results).
Utilities: train (single model), check (machine readiness), make-test-zip, make-synthetic-data, env.

Exit codes: 0 success, 1 a step failed, 2 refused or invalid input.
"""

from __future__ import annotations

import json
import logging
import sys
import time
from pathlib import Path
from typing import Annotated

import typer

from oscc_ml.config import model_config_names
from oscc_ml.paths import (
    DEFAULT_DATA_ROOT,
    REPORT_DIR_NAME,
    RUNS_DIR,
    SAMPLE_DIR,
    configure_caches,
)

configure_caches()
app = typer.Typer(no_args_is_help=True, add_completion=False, help=__doc__)
logger = logging.getLogger("oscc_ml")

RunsDir = Annotated[Path, typer.Option(help="Folder holding run folders")]
DataRoot = Annotated[Path, typer.Option(help="Prepared dataset folder (from `oscc-ml prepare`)")]
Device = Annotated[str, typer.Option(help="auto | cpu | cuda")]
ConfigDir = Annotated[
    Path | None,
    typer.Option(help="Folder with protocol.yaml and model configs (default: configs/)"),
]
RandomInit = Annotated[
    bool,
    typer.Option(
        "--random-init", help="Random weights instead of ImageNet (tests only; not reportable)"
    ),
]


def _setup_logging() -> None:
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%H:%M:%S"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)


def _models(value: str | None) -> tuple[str, ...]:
    from oscc_ml.catalog import ALL_ARCHITECTURES

    if not value:
        return ALL_ARCHITECTURES
    names = tuple(v.strip() for v in value.split(",") if v.strip())
    unknown = [n for n in names if n not in ALL_ARCHITECTURES]
    if unknown:
        typer.echo(f"error: unknown model(s) {unknown}; choose from {ALL_ARCHITECTURES}", err=True)
        raise typer.Exit(code=2)
    return names


def _fail(message: str, code: int = 2) -> typer.Exit:
    typer.echo(f"error: {message}", err=True)
    return typer.Exit(code=code)


@app.command("train")
def train_command(
    model: Annotated[str, typer.Option("--model", help="Model config name, e.g. resnet50")],
    smoke: Annotated[
        bool, typer.Option("--smoke", help="CPU pipeline check on 32 synthetic images")
    ] = False,
    seed: Annotated[int | None, typer.Option(help="Override the protocol seed (42)")] = None,
    runs_dir: RunsDir = RUNS_DIR,
    data_root: DataRoot = DEFAULT_DATA_ROOT,
    device: Device = "auto",
    resume: Annotated[
        bool, typer.Option(help="Continue the latest unfinished matching run")
    ] = False,
    lr: Annotated[float | None, typer.Option(help="Manual LR (not reportable)")] = None,
    epochs: Annotated[int | None, typer.Option(help="Override max epochs (not reportable)")] = None,
    batch_size: Annotated[int | None, typer.Option(help="Uniform batch-size reduction")] = None,
    random_init: RandomInit = False,
    config_dir: ConfigDir = None,
) -> None:
    """Train one model under the shared protocol and write a run folder."""
    from oscc_ml.train.checkpoint import ResumeRefusedError
    from oscc_ml.train.runner import DatasetUnavailableError, run_training
    from oscc_ml.utils.io import read_json

    _setup_logging()
    names = model_config_names(config_dir)
    if model not in names:
        raise _fail(f"unknown model {model!r}; configs available: {names}")
    started = time.perf_counter()
    try:
        run_dir = run_training(
            model,
            smoke=smoke,
            runs_dir=runs_dir,
            data_root=None if smoke else data_root,
            seed=seed,
            device=device,
            config_dir=config_dir,
            lr=lr,
            lr_source=None if lr is None else "manual",
            epochs=epochs,
            batch_size=batch_size,
            pretrained=False if random_init else None,
            resume=resume,
        )
    except (DatasetUnavailableError, ValueError, ResumeRefusedError) as exc:
        raise _fail(str(exc)) from exc
    elapsed = time.perf_counter() - started
    info = read_json(run_dir / "run_info.json")
    typer.echo(f"run folder: {run_dir}")
    typer.echo(f"wall time: {elapsed:.1f} s")
    if info.get("smoke"):
        typer.echo("smoke run: synthetic data, pipeline check only, not reportable")
    elif not info.get("protocol_compliant"):
        typer.echo("not reportable: " + "; ".join(info.get("deviations", [])))


@app.command("sweep")
def sweep_command(
    data_root: DataRoot = DEFAULT_DATA_ROOT,
    runs_dir: RunsDir = RUNS_DIR,
    epochs: Annotated[int, typer.Option(help="Epochs per short trial")] = 5,
    models: Annotated[
        str | None, typer.Option(help="Comma-separated subset (default: all 4)")
    ] = None,
    seed: Annotated[int | None, typer.Option()] = None,
    device: Device = "auto",
    random_init: RandomInit = False,
    config_dir: ConfigDir = None,
) -> None:
    """Shared LR sweep over protocol.yaml's grid; writes runs/sweep/chosen_lr.json."""
    from oscc_ml.train.sweep import SweepIncompleteError, chosen_lr_path, run_sweep

    _setup_logging()
    try:
        result = run_sweep(
            data_root,
            runs_dir,
            epochs=epochs,
            models=_models(models),
            seed=seed,
            device=device,
            config_dir=config_dir,
            pretrained=not random_init,
        )
    except FileNotFoundError as exc:
        raise _fail(str(exc)) from exc
    except SweepIncompleteError as exc:
        raise _fail(str(exc), code=1) from exc
    typer.echo(f"chosen LR: {result['chosen_lr']:g}  ->  {chosen_lr_path(runs_dir)}")


@app.command("train-all")
def train_all_command(
    data_root: DataRoot = DEFAULT_DATA_ROOT,
    runs_dir: RunsDir = RUNS_DIR,
    resume: Annotated[
        bool, typer.Option(help="Skip completed runs, continue interrupted ones")
    ] = False,
    seeds: Annotated[str, typer.Option(help="Comma-separated seeds (baseline: 42)")] = "42",
    models: Annotated[
        str | None, typer.Option(help="Comma-separated subset (default: all 4)")
    ] = None,
    device: Device = "auto",
    lr: Annotated[
        float | None, typer.Option(help="Manual LR instead of the sweep (not reportable)")
    ] = None,
    epochs: Annotated[int | None, typer.Option(help="Override max epochs (not reportable)")] = None,
    batch_size: Annotated[int | None, typer.Option(help="Uniform batch-size reduction")] = None,
    random_init: RandomInit = False,
    config_dir: ConfigDir = None,
) -> None:
    """Train all four models with the chosen LR (seed 42 by default)."""
    from oscc_ml.train.train_all import NoChosenLearningRateError, train_all

    _setup_logging()
    try:
        seed_values = tuple(int(s) for s in seeds.split(",") if s.strip())
    except ValueError as exc:
        raise _fail(f"--seeds must be integers, got {seeds!r}") from exc
    try:
        result = train_all(
            data_root,
            runs_dir,
            models=_models(models),
            seeds=seed_values,
            resume=resume,
            device=device,
            config_dir=config_dir,
            lr=lr,
            epochs=epochs,
            batch_size=batch_size,
            pretrained=not random_init,
        )
    except (NoChosenLearningRateError, FileNotFoundError) as exc:
        raise _fail(str(exc)) from exc
    for path in result.completed:
        typer.echo(f"completed: {path.name}")
    for failure in result.failed:
        typer.echo(f"FAILED: {failure}", err=True)
    if result.failed:
        raise typer.Exit(code=1)


@app.command("evaluate")
def evaluate_command(
    runs_dir: RunsDir = RUNS_DIR,
    bootstrap: Annotated[int, typer.Option(help="Bootstrap resamples")] = 2000,
    warmup: Annotated[int, typer.Option(help="Latency warm-up runs")] = 50,
    latency_runs: Annotated[int, typer.Option(help="Timed latency runs")] = 200,
    gpu: Annotated[bool, typer.Option(help="Also measure GPU latency if a GPU exists")] = True,
    force: Annotated[bool, typer.Option(help="Re-evaluate runs that already have results")] = False,
    config_dir: ConfigDir = None,
    data_root: Annotated[
        Path | None,
        typer.Option(help="Prepared dataset for the test predictions (default: from run_info)"),
    ] = None,
    device: Annotated[
        str, typer.Option(help="auto, cpu or cuda (use the training device)")
    ] = "auto",
) -> None:
    """Test predictions from best.pt (the only step that reads the test split), tau from
    validation, test metrics with grouped bootstrap CIs, calibration, errors, paired model
    comparisons, params, GFLOPs, latency."""
    from oscc_ml.eval.evaluate import evaluate_all

    _setup_logging()
    done, failed = evaluate_all(
        runs_dir,
        force=force,
        n_bootstrap=bootstrap,
        warmup=warmup,
        latency_runs=latency_runs,
        measure_gpu=gpu,
        config_dir=config_dir,
        data_root=data_root,
        device=device,
    )
    typer.echo(f"evaluated: {len(done)} run(s)")
    for failure in failed:
        typer.echo(f"FAILED: {failure}", err=True)
    if failed:
        raise typer.Exit(code=1)
    if not done:
        raise _fail(f"no completed training runs in {runs_dir}")


@app.command("report")
def report_command(
    runs_dir: RunsDir = RUNS_DIR,
    out_dir: Annotated[Path | None, typer.Option(help="Default: runs/report/")] = None,
    copy_to: Annotated[
        Path | None,
        typer.Option(help="Also copy the Markdown table here, e.g. docs/results/baseline_fyp1.md"),
    ] = None,
    seed: Annotated[int, typer.Option()] = 42,
    dataset_info: Annotated[
        Path | None,
        typer.Option(
            help="dataset.json (prepare) or extraction.json (tabular) for the dataset table; "
            "default: the prepared dataset, else the tabular extraction"
        ),
    ] = None,
    docs_dir: Annotated[
        Path | None,
        typer.Option(
            help="Also copy MODEL_SELECTION.md, FYP1_RESULTS_TEMPLATE.md, cost.md, dataset.md "
            "and figures/ here, e.g. ../docs/results"
        ),
    ] = None,
) -> None:
    """Baseline table and the FYP-I results package (model selection, cost, dataset, figures,
    results template), built only from run folders (smoke and synthetic runs are refused)."""
    import shutil

    from oscc_ml.report import ReportRefusedError, build_report

    if dataset_info is None:
        for candidate in (
            DEFAULT_DATA_ROOT / "dataset.json",
            DEFAULT_DATA_ROOT.parent / "tabular" / "extraction.json",
        ):
            if candidate.is_file():
                dataset_info = candidate
                break
    try:
        paths = build_report(
            runs_dir, out_dir or runs_dir / REPORT_DIR_NAME, seed=seed, dataset_info=dataset_info
        )
    except ReportRefusedError as exc:
        raise _fail(str(exc)) from exc
    if copy_to is not None:
        copy_to.parent.mkdir(parents=True, exist_ok=True)
        copy_to.write_text(paths["markdown"].read_text("utf-8"), "utf-8")
        typer.echo(f"copied: {copy_to}")
    if docs_dir is not None:
        docs_dir.mkdir(parents=True, exist_ok=True)
        for key in ("model_selection", "results_template", "cost", "dataset"):
            if key in paths:
                shutil.copyfile(paths[key], docs_dir / paths[key].name)
        figs = paths.get("figures")
        if figs is not None and figs.is_dir():
            target = docs_dir / "figures"
            target.mkdir(exist_ok=True)
            for fig in sorted(figs.glob("*.png")):
                shutil.copyfile(fig, target / fig.name)
        typer.echo(f"copied the results package to {docs_dir}")
    for kind, path in paths.items():
        typer.echo(f"{kind}: {path}")


@app.command("pack-results")
def pack_results_command(
    runs_dir: RunsDir = RUNS_DIR,
    out_dir: Annotated[Path | None, typer.Option(help="Default: runs/export/")] = None,
    data_root: Annotated[
        Path | None,
        typer.Option(
            help="Prepared dataset whose metadata (dataset.json, manifest, summaries; no patches) "
            "goes into results_small.zip. Default: found through the runs' run_info.json"
        ),
    ] = None,
) -> None:
    """results_small.zip (no checkpoints) and checkpoints.zip, each with a SHA-256 manifest."""
    from oscc_ml.results import pack_results

    if data_root is not None and not (data_root / "dataset.json").is_file():
        raise _fail(f"{data_root} has no dataset.json")
    try:
        paths = pack_results(runs_dir, out_dir, None if data_root is None else [data_root])
    except FileNotFoundError as exc:
        raise _fail(str(exc)) from exc
    for kind, path in paths.items():
        typer.echo(f"{kind}: {path} ({path.stat().st_size / 2**20:.1f} MB)")


@app.command("import-results")
def import_results_command(
    archive: Annotated[Path, typer.Argument(help="results_small.zip or checkpoints.zip")],
    runs_dir: RunsDir = RUNS_DIR,
    overwrite: Annotated[bool, typer.Option(help="Replace files that differ")] = False,
) -> None:
    """Verify and unpack an archive from pack-results into runs/."""
    import zipfile

    from oscc_ml.results import ImportRefusedError, import_results

    if not archive.is_file():
        raise _fail(f"{archive} not found")
    try:
        result = import_results(archive, runs_dir, overwrite=overwrite)
    except (ImportRefusedError, zipfile.BadZipFile) as exc:
        raise _fail(str(exc)) from exc
    typer.echo(f"imported {len(result.written)} file(s), {len(result.unchanged)} already present")


@app.command("check")
def check_command(
    allow_cpu: Annotated[bool, typer.Option(help="Do not fail without a GPU (CI only)")] = False,
    skip_download: Annotated[bool, typer.Option(help="Skip the pretrained-weight check")] = False,
    min_free_gb: Annotated[float, typer.Option(help="Required free disk space")] = 40.0,
    budget_seconds: Annotated[float, typer.Option(help="Time budget of the GPU smoke run")] = 120.0,
    batch_size: Annotated[
        int | None, typer.Option(help="Smoke batch (default: protocol, 32)")
    ] = None,
) -> None:
    """Machine readiness: Python, GPU/VRAM, disk, write access, weights, 2-minute GPU smoke run."""
    from oscc_ml.check import run_checks

    report = run_checks(
        allow_cpu=allow_cpu,
        skip_download=skip_download,
        min_free_gb=min_free_gb,
        budget_seconds=budget_seconds,
        batch_size=batch_size,
    )
    if report.failures:
        raise typer.Exit(code=1)


@app.command("make-synthetic-data")
def make_synthetic_command(
    out: Annotated[Path, typer.Option(help="Output folder")],
    images: Annotated[str, typer.Option(help="Images per split train,val,test")] = "16,8,8",
    patches: Annotated[str, typer.Option(help="Min,max patches per image")] = "1,3",
    seed: Annotated[int, typer.Option()] = 42,
) -> None:
    """Write a synthetic prepared dataset (pipeline tests only; never reportable)."""
    from oscc_ml.data.synthetic import write_synthetic_dataset

    try:
        counts = tuple(int(v) for v in images.split(","))
        low, high = (int(v) for v in patches.split(","))
        if len(counts) != 3:
            raise ValueError
    except ValueError as exc:
        raise _fail("--images needs three integers and --patches two") from exc
    write_synthetic_dataset(
        out,
        (counts[0], counts[1], counts[2]),
        seed,
        patches_per_image=(low, high),
        dataset_version="synthetic-pipeline",
    )
    typer.echo(f"synthetic dataset written to {out}")


@app.command("prepare")
def prepare_command(
    raw: Annotated[Path, typer.Option(help="Raw dataset: the Kaggle zip or an extracted folder")],
    out: Annotated[Path, typer.Option(help="Output folder")] = DEFAULT_DATA_ROOT,
    dataset_version: Annotated[
        str, typer.Option(help="Tag recorded in every run")
    ] = "oscc-unified-v1",
    duplicate_threshold: Annotated[
        int, typer.Option(help="pHash distance for copies (ADR-0005)")
    ] = 4,
    group_threshold: Annotated[int, typer.Option(help="pHash distance for grouping")] = 10,
    group_regex: Annotated[
        str | None, typer.Option(help="Regex extracting a patient ID from the path (group 1)")
    ] = None,
    max_tissue_threshold: Annotated[
        int | None,
        typer.Option(
            help="Override the Otsu cap (0-255; protocol default 40, ADR-0002; 255 = plain Otsu)"
        ),
    ] = None,
    seed: Annotated[int, typer.Option()] = 42,
    force: Annotated[
        bool, typer.Option(help="Rebuild even if --out holds another dataset")
    ] = False,
    manifest_only: Annotated[
        bool,
        typer.Option(
            "--manifest-only",
            help="Dry run: hashing, dedup, label-conflict exclusion, split and leakage test only; "
            "no patches, no dataset.json (use a new --out)",
        ),
    ] = False,
) -> None:
    """Manifest (SHA-256 + pHash), dedup, grouped 70:15:15 split, leakage test, 224 px patches."""
    from oscc_ml.data.prepare import PrepareError, PrepareSettings, prepare, protocol_tiling
    from oscc_ml.data.sources import UnlabelledPathError
    from oscc_ml.data.split import LeakageError, SplitError

    _setup_logging()
    settings = PrepareSettings(
        dataset_version=dataset_version,
        seed=seed,
        duplicate_threshold=duplicate_threshold,
        group_threshold=group_threshold,
        group_regex=group_regex,
        tiling=protocol_tiling(max_tissue_threshold),
    )
    try:
        prepare(raw, out, settings, force=force, manifest_only=manifest_only)
    except (FileNotFoundError, ValueError, PrepareError, UnlabelledPathError, SplitError) as exc:
        raise _fail(str(exc), code=1) from exc
    except LeakageError as exc:
        raise _fail(str(exc), code=1) from exc
    typer.echo(f"{'manifest-only dry run' if manifest_only else 'prepared dataset'}: {out}")


@app.command("check-leakage")
def check_leakage_command(data_root: DataRoot = DEFAULT_DATA_ROOT) -> None:
    """Re-run the leakage test on a prepared dataset (fails loudly on any leak)."""
    import pandas as pd

    from oscc_ml.data.split import LeakageError, check_leakage

    manifest_path = data_root / "manifest.csv"
    if not manifest_path.is_file():
        raise _fail(f"{manifest_path} not found")
    manifest = pd.read_csv(manifest_path, dtype=str)
    kept = manifest[manifest["split"] != "excluded"].copy()
    kept["label"] = kept["label"].astype(int)
    try:
        check_leakage(kept)
    except LeakageError as exc:
        raise _fail(str(exc), code=1) from exc
    typer.echo(f"leakage test passed for {len(kept)} images in {data_root}")


@app.command("audit")
def audit_command(
    prepared: Annotated[
        Path,
        typer.Option(
            help="Prepared dataset folder, or runs/dataset/<dataset_version>/ after import-results"
        ),
    ],
    out: Annotated[
        Path | None, typer.Option(help="Markdown file (default: docs/results/dataset_audit.md)")
    ] = None,
) -> None:
    """Dataset audit report from manifest.csv and dataset.json only (plan R1 step 3)."""
    from oscc_ml.audit import DEFAULT_AUDIT_PATH, AuditError, build_audit, classify, load

    try:
        info, _ = load(prepared)
        if classify(info) == "synthetic" and out is None:
            raise _fail("synthetic data: pass --out explicitly (never written to docs/results/)")
        markdown, kind = build_audit(prepared)
    except AuditError as exc:
        raise _fail(str(exc)) from exc
    target = out or DEFAULT_AUDIT_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(markdown, "utf-8")
    typer.echo(f"audit ({kind}): {target}")


@app.command("he-calibrate")
def he_calibrate_command(
    images: Annotated[
        list[Path], typer.Option(help="Folder(s) of H&E originals (recursive; aug_ skipped)")
    ],
    out: Annotated[
        Path | None, typer.Option(help="Profile file (default: configs/he_profile.json)")
    ] = None,
) -> None:
    """FR-2.2: H&E colour-profile ranges from H&E images -> configs/he_profile.json."""
    from oscc_ml.he_eval import DEFAULT_PROFILE, run_calibration

    target = out or DEFAULT_PROFILE
    try:
        profile = run_calibration(images, target)
    except (FileNotFoundError, ValueError) as exc:
        raise _fail(str(exc)) from exc
    typer.echo(
        f"H&E profile {profile.version} from "
        f"{profile.metadata['n_calibration_images']} images: {target}"
    )


@app.command("he-evaluate")
def he_evaluate_command(
    images: Annotated[
        list[Path], typer.Option(help="Folder(s) of H&E images to measure false rejects on")
    ],
    profile_path: Annotated[
        Path | None,
        typer.Option("--profile", help="Profile (default: configs/he_profile.json)"),
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option(help="Markdown report (default: runs/he_check/he_evaluation.md; + .json)"),
    ] = None,
    folds: Annotated[int, typer.Option(help="Folds for the cross-validated false-reject rate")] = 5,
) -> None:
    """FR-2.2: false-reject rate on H&E images; false-accept rate on offline non-histology."""
    from oscc_ml.he_eval import DEFAULT_PROFILE, evaluate, to_json, to_markdown
    from oscc_ml.preprocess.he_check import HEProfile

    source = profile_path or DEFAULT_PROFILE
    if not source.is_file():
        raise _fail(f"{source} not found; run `oscc-ml he-calibrate` first")
    try:
        profile = HEProfile.load(source)
        result = evaluate(images, profile, folds=folds)
    except (FileNotFoundError, ValueError) as exc:
        raise _fail(str(exc)) from exc
    target = out or RUNS_DIR / "he_check" / "he_evaluation.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(to_markdown(result, profile), "utf-8")
    target.with_suffix(".json").write_text(to_json(result), "utf-8")
    accepted, total = result.far_overall()
    typer.echo(
        f"false-reject (H&E, n={result.n_he}): in-sample {100 * result.frr_in_sample:.1f}%, "
        f"{result.folds}-fold CV {100 * result.frr_cv:.1f}%"
    )
    typer.echo(f"false-accept (non-histology, n={total}): {100 * accepted / total:.1f}%")
    typer.echo(f"report: {target}")


@app.command("make-sample")
def make_sample_command(
    raw: Annotated[Path, typer.Option(help="The raw Kaggle zip or extracted folder (read only)")],
    per_class: Annotated[int, typer.Option(help="Original images per class")] = 30,
    augmented_per_class: Annotated[
        int, typer.Option(help="Publisher-augmented files per class (to test their exclusion)")
    ] = 5,
    out: Annotated[Path, typer.Option(help="Output folder")] = SAMPLE_DIR,
    seed: Annotated[int, typer.Option()] = 42,
) -> None:
    """Copy N images per class out of the zip or folder (reads only those files)."""
    from oscc_ml.data.sample import SampleError, make_sample

    try:
        record = make_sample(raw, out, per_class, seed, augmented_per_class)
    except SampleError as exc:
        raise _fail(str(exc)) from exc
    typer.echo(
        f"sample: {len(record['files'])} images in {out} "
        f"(source holds {record['n_images_in_source']}: {record['n_by_pool_in_source']})"
    )


@app.command("make-test-zip")
def make_test_zip_command(
    out: Annotated[Path, typer.Option(help="Zip file to write")],
    per_class: Annotated[int, typer.Option(help="Original images per class")] = 30,
    augmented: Annotated[int, typer.Option(help="Augmented copies per train image")] = 2,
    size: Annotated[str, typer.Option(help="Image size WIDTHxHEIGHT")] = "900x700",
    seed: Annotated[int, typer.Option()] = 42,
    label_conflicts: Annotated[
        int,
        typer.Option(
            help="Extra images saved under BOTH class folders (even: byte-identical, odd: "
            "near-duplicate), as in the Rahman release (ADR-0003)"
        ),
    ] = 0,
) -> None:
    """Synthetic archive laid out like the Kaggle release (CI and dry runs only)."""
    from oscc_ml.data.testzip import make_test_zip

    try:
        width, height = (int(v) for v in size.lower().split("x"))
    except ValueError as exc:
        raise _fail("--size must look like 900x700") from exc
    make_test_zip(
        out, per_class, augmented, seed, size=(width, height), label_conflicts=label_conflicts
    )
    typer.echo(
        f"test zip written: {out} (synthetic; prepare it with --dataset-version synthetic-...)"
    )


@app.command("uni-run")
def uni_run_command(
    raw: Annotated[Path, typer.Option(help="The raw Kaggle zip (or extracted folder)")],
    data_root: DataRoot = DEFAULT_DATA_ROOT,
    runs_dir: RunsDir = RUNS_DIR,
    dataset_version: Annotated[str, typer.Option()] = "oscc-unified-v1",
    device: Device = "auto",
    sweep_epochs: Annotated[int, typer.Option(help="Epochs per LR-sweep trial")] = 5,
    max_tissue_threshold: Annotated[
        int | None, typer.Option(help="Override the Otsu cap (see prepare; default from protocol)")
    ] = None,
    epochs: Annotated[int | None, typer.Option(help="TEST ONLY: shorten training")] = None,
    random_init: RandomInit = False,
    bootstrap: Annotated[int, typer.Option(help="Bootstrap resamples")] = 2000,
    latency_warmup: Annotated[int, typer.Option()] = 50,
    latency_runs: Annotated[int, typer.Option()] = 200,
    config_dir: ConfigDir = None,
    stop_at: Annotated[
        str | None,
        typer.Option(help="Stop at a safe point before this local time: HH:MM (today) or ISO"),
    ] = None,
    time_limit: Annotated[
        str | None, typer.Option(help="Stop at a safe point after this long, e.g. 11h15m or 90m")
    ] = None,
    progress_out: Annotated[
        Path | None, typer.Option(help="Save progress to this zip periodically and at the end")
    ] = None,
    save_progress_every: Annotated[
        float, typer.Option(help="Minutes between progress saves (at committed epochs)")
    ] = 20.0,
) -> None:
    """prepare -> sweep -> train-all -> evaluate -> report -> pack-results, resumable.

    Exit codes: 0 all done, 1 a step failed, 2 refused, 3 stopped at the time limit."""
    from oscc_ml.pipeline import AlreadyRunningError, PipelineOptions, run_pipeline
    from oscc_ml.timeparse import TimeSpecError, deadline_from

    _setup_logging()
    try:
        deadline = deadline_from(stop_at, time_limit)
    except TimeSpecError as exc:
        raise _fail(str(exc)) from exc
    options = PipelineOptions(
        raw=raw,
        data_root=data_root,
        runs_dir=runs_dir,
        dataset_version=dataset_version,
        device=device,
        sweep_epochs=sweep_epochs,
        max_tissue_threshold=max_tissue_threshold,
        epochs=epochs,
        random_init=random_init,
        bootstrap=bootstrap,
        latency_warmup=latency_warmup,
        latency_runs=latency_runs,
        config_dir=config_dir,
        stop_at=deadline,
        progress_out=progress_out,
        save_progress_every_minutes=save_progress_every,
    )
    try:
        results = run_pipeline(options)
    except AlreadyRunningError as exc:
        raise _fail(str(exc)) from exc
    if any(r.status == "stopped" for r in results):
        raise typer.Exit(code=3)
    if any(r.status in {"failed", "not run"} for r in results):
        raise typer.Exit(code=1)


@app.command("save-progress")
def save_progress_command(
    out: Annotated[Path, typer.Option(help="Progress zip to write")],
    runs_dir: RunsDir = RUNS_DIR,
    data_root: DataRoot = DEFAULT_DATA_ROOT,
    config_dir: ConfigDir = None,
) -> None:
    """Pack an unfinished run (committed checkpoints + logs) to continue on another machine."""
    from oscc_ml.progress import save_progress

    _setup_logging()
    path, digest = save_progress(runs_dir, out, data_root=data_root, directory=config_dir)
    typer.echo(f"progress zip: {path}\nSHA-256: {digest}")


@app.command("restore-progress")
def restore_progress_command(
    archive: Annotated[Path, typer.Argument(help="Progress zip from save-progress")],
    sha256: Annotated[
        str | None, typer.Option(help="Expected SHA-256 of the zip (printed when it was saved)")
    ] = None,
    runs_dir: RunsDir = RUNS_DIR,
    data_root: DataRoot = DEFAULT_DATA_ROOT,
    config_dir: ConfigDir = None,
) -> None:
    """Verify a progress zip (SHA-256, commit, configs, dataset) and unpack it into runs/."""
    from oscc_ml.progress import ProgressRefusedError, restore_progress

    _setup_logging()
    try:
        result = restore_progress(
            archive, runs_dir, expected_sha256=sha256, data_root=data_root, directory=config_dir
        )
    except ProgressRefusedError as exc:
        raise _fail(str(exc)) from exc
    made = (result.record.get("machine") or {}).get("gpu_names") or ["cpu"]
    typer.echo(
        f"restored {len(result.written)} files into {runs_dir} "
        f"(saved {result.record.get('created_at')} on {', '.join(made)}; "
        f"commit {str(result.record.get('git_commit'))[:12]})"
    )
    if result.moved_aside is not None:
        typer.echo(f"the previous runs folder was moved aside to {result.moved_aside}")
    typer.echo("Now run the same uni_run command; it prints where each part continues.")


@app.command("check-manifest")
def check_manifest_command(
    data_root: DataRoot = DEFAULT_DATA_ROOT, config_dir: ConfigDir = None
) -> None:
    """Assert the prepared manifest equals configs/data/expected_manifest.json (exit 1 if not)."""
    from oscc_ml.data.identity import ManifestMismatchError, check_expected, manifest_identity
    from oscc_ml.data.processed import read_dataset_info

    version = str(read_dataset_info(data_root)["dataset_version"])
    try:
        message = check_expected(data_root, version, config_dir)
    except ManifestMismatchError as exc:
        typer.echo(f"MANIFEST MISMATCH: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    if message is None:
        identity = manifest_identity(data_root / "manifest.csv")
        typer.echo(f"no recorded manifest for {version}; identity {identity}")
        raise typer.Exit(code=1)
    typer.echo(f"MANIFEST OK: {message}")


@app.command("status")
def status_command(
    raw: Annotated[Path, typer.Option(help="Same --raw as uni-run (not read)")] = Path("."),
    data_root: DataRoot = DEFAULT_DATA_ROOT,
    runs_dir: RunsDir = RUNS_DIR,
    sweep_epochs: Annotated[int, typer.Option(help="Same --sweep-epochs as uni-run")] = 5,
    config_dir: ConfigDir = None,
) -> None:
    """What is done, where each part continues, and an estimate of the time left."""
    from oscc_ml.pipeline import PipelineOptions, progress_lines

    options = PipelineOptions(
        raw=raw,
        data_root=data_root,
        runs_dir=runs_dir,
        sweep_epochs=sweep_epochs,
        config_dir=config_dir,
    )
    lines = progress_lines(options)
    typer.echo("\n".join(lines) if lines else "Nothing done yet.")


@app.command("env")
def env_command() -> None:
    """Print the environment info that every run records."""
    import torch

    from oscc_ml.runinfo import environment_info

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    typer.echo(json.dumps(environment_info(device), indent=2))


if __name__ == "__main__":
    app()


# --------------------------------------------------------------------------------------------------
# Tabular dataset + classical classifiers (Phase T, proposed FR-7.11)
# --------------------------------------------------------------------------------------------------

TABULAR_DIR = DEFAULT_DATA_ROOT.parent / "tabular"
TabularDir = Annotated[
    Path, typer.Option(help="Folder with oscc_features_v1.csv + extraction.json")
]


@app.command("tabular-extract")
def tabular_extract_command(
    manifest: Annotated[Path, typer.Option(help="manifest.csv written by `oscc-ml prepare`")],
    raw: Annotated[Path, typer.Option(help="Raw folder the manifest was built from (read only)")],
    out: TabularDir = TABULAR_DIR,
    limit: Annotated[int | None, typer.Option(help="Only the first N kept images (tests)")] = None,
) -> None:
    """Per-image colour, H&E stain, texture and nuclei-density features of the kept images on the
    existing split (streamed), plus the non-pathology cues for the shortcut check."""
    from oscc_ml.tabular.extract import extract

    _setup_logging()
    info = extract(manifest, raw, out, limit=limit)
    typer.echo(
        f"{info['n_images']} images, {info['n_feature_columns']} feature columns -> "
        f"{out / info['features_file']} (SHA-256 {info['features_sha256']})"
    )


@app.command("tabular-check")
def tabular_check_command(
    manifest: Annotated[Path, typer.Option(help="manifest.csv the table was built from")],
    table: TabularDir = TABULAR_DIR,
) -> None:
    """Re-check the table: rows = kept images, no missing/non-finite values, ids, split, label,
    magnification and group equal to the manifest."""
    from oscc_ml.tabular import FEATURES_FILE
    from oscc_ml.tabular.extract import ExtractionError, check_table

    try:
        result = check_table(table / FEATURES_FILE, manifest)
    except ExtractionError as exc:
        raise _fail(str(exc)) from exc
    typer.echo(json.dumps(result, indent=2))


@app.command("tabular-train")
def tabular_train_command(
    features: TabularDir = TABULAR_DIR,
    runs_dir: RunsDir = RUNS_DIR,
    bootstrap: Annotated[int, typer.Option(help="Bootstrap resamples")] = 2000,
    ablation: Annotated[bool, typer.Option(help="Also run the +magnification ablation")] = True,
    config_dir: ConfigDir = None,
) -> None:
    """Logistic regression, random forest and gradient boosting: grouped-CV tuning on train, tau on
    validation, test once; run folders in the image-run format."""
    from oscc_ml.tabular.models import train_tabular

    _setup_logging()
    done = train_tabular(
        features,
        runs_dir,
        magnification_ablation=ablation,
        n_bootstrap=bootstrap,
        config_dir=config_dir,
    )
    for run in done:
        typer.echo(f"run: {run}")


@app.command("tabular-shortcut")
def tabular_shortcut_command(
    features: TabularDir = TABULAR_DIR,
    out: Annotated[Path, typer.Option(help="Output folder")] = RUNS_DIR / "tabular_checks",
    bootstrap: Annotated[int, typer.Option(help="Bootstrap resamples")] = 2000,
) -> None:
    """Shortcut check: non-pathology cues and magnification-only baselines (test AUC with CIs)."""
    from oscc_ml.tabular.checks import shortcut_check

    _setup_logging()
    result = shortcut_check(features, out, n_bootstrap=bootstrap)
    typer.echo(f"overall: {result['overall_verdict']} (highest AUC {result['highest_test_auc']})")


@app.command("tabular-report")
def tabular_report_command(
    features: TabularDir = TABULAR_DIR,
    runs_dir: RunsDir = RUNS_DIR,
    checks: Annotated[Path, typer.Option(help="Shortcut-check folder")] = RUNS_DIR
    / "tabular_checks",
    out: Annotated[Path, typer.Option(help="Markdown output")] = RUNS_DIR
    / "report"
    / "TABULAR_RESULTS.md",
) -> None:
    """TABULAR_RESULTS.md from the tabular run folders, extraction.json and the shortcut check."""
    from oscc_ml.tabular.report import write_report

    path = write_report(runs_dir, features, checks, out)
    typer.echo(f"wrote {path}")
