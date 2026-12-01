# FYP-I training run record (Kaggle, 30 Nov 2026)

The record of the one run that produced the FYP-I CNN/ViT baselines. Every value below is copied
from a file in the run's results package (named in brackets) or from the two archive hashes; the
tables themselves are generated (`baseline_fyp1.md`, `MODEL_SELECTION.md`,
`RESULTS_SANITY_CHECKS.md`).

## Where and how

| Item | Value | Source |
| --- | --- | --- |
| Platform | Kaggle notebook (`notebooks/kaggle_runner.ipynb`), Linux x86_64, 4 CPUs, Tesla T4 (two visible, one used: `device_used = cuda`) | `session_info.json`, `environment.json` |
| Software | Python 3.11.17, torch 2.14.1+cu130, torchvision 0.29.1+cu130, transformers 5.23.0, scikit-learn 1.9.1, numpy 2.4.6; CUDA 13.0, cuDNN 92400 | `session_info.json` |
| Why torch 2.14.1 | The Kaggle T4 driver supports CUDA 13.0; the locked torch 2.15.0 has only cu132/cu134 builds. `install_pinned.py` falls back to 2.14.1/cu130 (PR #35) | PR #35 |
| Code | commit `3f19f565fb8cef8b320b6b9ea7fef22febc4ae70` (main after PR #35), not dirty, in every run folder and sweep trial | `run_info.json`, `chosen_lr.json` |
| Protocol | `sds-appendix-a-v1-e19`: errata **E19** (ADR-0007) — max 20 epochs (SDS: 50), early-stopping patience 3 (SDS: 7), LR sweep of 2 epochs per trial; everything else as SDS Appendix A | `config.resolved.yaml`, `session_info.json` (`--sweep-epochs 2`) |
| Dataset | `oscc-unified-v1`, manifest identity `f770fb5fbf4776f8…` = the committed `expected_manifest.json`; 1,179 images, train/val/test 829/174/176 | `uni_run.log` |
| Session | one session, started 2026-11-30 01:50 UTC; all steps DONE in 5 h 41 min (sweep 194.8 min, train-all 141.8 min, evaluate 4.6 min); no resume | `uni_run.log`, `session_info.json` (`previous_progress: null`) |
| Sweep | 20 trials (4 models × LR {1e-5, 3e-5, 1e-4, 3e-4, 1e-3}), 2 epochs each; chosen LR **3e-05** (mean best val AUC 0.9772; next 1e-4 at 0.9717) | `sweep/chosen_lr.json` |
| Early stopping | ResNet50 best epoch 4, stopped at 7; EfficientNet-B0 6 / 9; DenseNet121 5 / 8; ViT-B/16 4 / 7 | `decisions.jsonl` |

## Archives (kept outside the repository; never committed)

| File | Size (bytes) | SHA-256 |
| --- | ---: | --- |
| `results_small.zip` | 3,465,532 | `4d72ba9460167f98bf31fd6a8fd77a627fb35d56efa79f990e98ede18a4d31ec` |
| `checkpoints.zip` | 482,300,169 | `5197ab68a1469656be979de77833856d377a0ee7b37d496faa0454375c5ca0b5` |

Both hashes were checked on 30 Nov 2026 before use. `results_small.zip` was imported with
`oscc-ml import-results` (314 files). `checkpoints.zip` was **not** unpacked: each `best.pt` was
streamed out of the archive and matched its size and SHA-256 in the archive's `MANIFEST.json`:

| Checkpoint | Size (bytes) | SHA-256 |
| --- | ---: | --- |
| `20261130T052133Z_resnet50_42/checkpoints/best.pt` | 94,340,589 | `f9f0b5828f1c835333e21b7fa17788112e471dac686e8df0f9612e86e111f1aa` |
| `20261130T054545Z_efficientnet_b0_42/checkpoints/best.pt` | 16,314,853 | `1569646fa4189ce0715d1272e2a34d9e801383b0b34fc6fb746f724d5b8a25af` |
| `20261130T061030Z_densenet121_42/checkpoints/best.pt` | 28,383,866 | `08800a0f92a47860a17b78be8a8c3153b21003f6fe1089bd7344463fdac4d40a` |
| `20261130T064249Z_vit_b_16_42/checkpoints/best.pt` | 343,259,141 | `74783b5442831fefc603c0d8f84e3eb3c6704ac40db0e7dc48eff7f6043c9f0c` |

## Test-set access

The test split was read only by `oscc-ml evaluate`
(`ml_research/scripts/audit/verify_results_independent.py`, section "test access"):

- none of the 20 sweep trials holds a test file;
- the training `metrics.json` of each model holds validation results only (plus the note
  "made by `oscc-ml evaluate` from checkpoints/best.pt");
- every `test_images.csv` is dated after its training run's `completed` event (07:43–07:46 UTC,
  after train-all ended at 07:43:23), and `evaluation.json` names `checkpoints/best.pt` as the
  source;
- no training `run.log` mentions the test split; the code at `3f19f565` carries the hygiene test
  `test_training_and_the_sweep_never_build_the_test_split`.

## Determinism evidence (GPU)

The LR sweep and the final training use the same seed, data order and schedule for their first two
epochs (both are the two warm-up epochs). For all four models, **training epochs 1–2 reproduce the
matching sweep trial at LR 3e-05 exactly**: every logged field of `observations/epochs.jsonl`
(train loss, validation loss and AUC, the gradient-norm statistics over all 1,141 batches, peak GPU
memory, learning rate) is bit-identical; only the wall-clock time differs. Table:
`RESULTS_SANITY_CHECKS.md`, section "Determinism".

## Observations from the training journals

- **Clean runs:** no non-finite loss batches, no warnings, no resumes, in any trial or run.
- **Noisy validation AUC.** Validation has 174 images (39 non-OSCC); val AUC moves by up to
  ±0.03 between epochs (ViT-B/16: 0.975 → 0.961 → 0.988 → 0.973). With patience 3 the stopping
  epoch partly follows this noise.
- **Overfitting signs.** Train loss keeps falling (ViT-B/16 0.142 → 0.019 in 7 epochs) while
  validation loss never goes below its epoch-1/2 value for ResNet50 (0.143 → 0.178) and ViT-B/16
  (0.151 → 0.190). The kept checkpoint is chosen by val AUC, not val loss.
- **The 2-epoch sweep lies entirely inside the 2-epoch warm-up** (LR 0.5× then 1× the trial LR),
  so the LRs were compared only during warm-up. A consequence of E19, to state with it.
- **Per-model best LRs differ** (ResNet50 1e-5, DenseNet121 1e-5, EfficientNet-B0 3e-4,
  ViT-B/16 3e-5); the protocol's shared LR (3e-5) is fair across models but not each model's best.
- **LR 1e-3 is too high for ViT-B/16:** val AUC 0.862 after epoch 1 and 0.632 after epoch 2.
- **Pack manifests say `git_commit: unknown`** in both archives (the run folders record
  `3f19f565`, not dirty). A labelling gap in `pack-results`, not a provenance gap; to fix later.

## Two families for the multiple-comparison correction

`oscc-ml evaluate` (on Kaggle) corrected the 6 image-model pairs together (`comparisons.json` in
the run folder); `oscc-ml report` corrects all 21 pairs including the tabular models
(`MODEL_SELECTION.md`). The point estimates and CIs are the same; only the Holm-adjusted p-values
change. In the 6-pair family ViT-B/16 is above ResNet50 (ΔAUC +0.009, Holm p 0.048) and
DenseNet121 (+0.013, Holm p 0.045), and EfficientNet-B0 is above DenseNet121 (+0.010, Holm p
0.018); in the 21-pair family none of the image-model differences is significant. ViT-B/16 vs
EfficientNet-B0 is not significant in either (Holm p 0.764 / 1). With one seed, none of these is
a conclusion; FYP-II repeats with seeds 42, 43, 44.

## How to reproduce the tables

```bash
cd ml_research
oscc-ml import-results <results_small.zip> --runs-dir <runs>        # + the tabular runs (Phase T)
oscc-ml report --runs-dir <runs> --dataset-info data/processed/tabular/extraction.json \
    --copy-to ../docs/results/baseline_fyp1.md --docs-dir ../docs/results
python -I scripts/audit/verify_results_independent.py --runs <runs> \
    --results-zip <results_small.zip> --cues data/processed/tabular/oscc_shortcut_cues_v1.csv --out <folder>
```
