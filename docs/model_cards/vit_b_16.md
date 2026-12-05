# Model card notes: ViT-B/16 (`vit_b_16`)

Status: **FYP-I baseline results filled (one seed, 42).** Every number below is copied from a
generated results file named next to it (`oscc-ml report` output from the Kaggle run of
30 Nov 2026, [`../results/FYP1_RUN_RECORD.md`](../results/FYP1_RUN_RECORD.md)); none is typed from
memory. The full model card (intended use, 3-seed metrics, limitations) is written in FYP-II.

## Source

- HuggingFace `google/vit-base-patch16-224`, commit `3f49326eb077187dfe1c2a2bb15fbd74e6ab91e3`
  (`X-Repo-Commit` header, retrieved 2026-11-22T13:49:14Z), loaded with
  `attn_implementation="eager"` so attention rollout works (`ml_research/src/oscc_ml/models/factory.py`).
- Classification head replaced by one logit (binary OSCC vs non-OSCC).

## Two confounds in the CNN-vs-ViT comparison (audit M4, ADR-0004)

1. **Pretraining data.** The checkpoint was pretrained on ImageNet-21k (about 14 million images,
   21,843 classes) and then fine-tuned on ImageNet-1k (model card, line 20). The three CNNs use
   torchvision ImageNet-1k weights only. A ViT advantage may partly come from the larger
   pretraining set.
2. **Input normalisation.** The checkpoint's `preprocessor_config.json` at that commit has
   `image_mean = image_std = [0.5, 0.5, 0.5]` (model card, line 72). Our protocol gives every model
   the ImageNet mean/std (SDS Appendix A requires identical preprocessing). The ViT therefore starts
   fine-tuning from inputs scaled differently from its pretraining.

Both are stated, not hidden (plan §4.1: "a threat to validity to state, not to hide"). Possible
FYP-II ablation: the ViT with its own 0.5/0.5 statistics, all else equal.

## Results (FYP-I, seed 42)

Run folder `20261130T064249Z_vit_b_16_42`, commit `3f19f565fb8c`, Tesla T4, torch 2.14.1+cu130,
protocol `sds-appendix-a-v1-e19` (errata E19: max 20 epochs, patience 3); learning rate 3e-05 from
the shared sweep. Source: [`../results/baseline_fyp1.md`](../results/baseline_fyp1.md) (lines 5, 41).

**Test performance** (image level, at τ; 95% grouped-bootstrap CIs, 2000 resamples of group_id,
176 test images). Source: [`../results/baseline_fyp1.md`](../results/baseline_fyp1.md) line 17.

| Model | Family | AUC-ROC [95% CI] | Accuracy | Precision | Recall | Specificity | F1 | tau |
|---|---|---|---|---|---|---|---|---|
| ViT-B/16 | ViT | 0.994 [0.985, 1.000] | 0.966 [0.938, 0.989] | 0.971 [0.938, 0.993] | 0.985 [0.963, 1.000] | 0.902 [0.800, 0.979] | 0.978 [0.958, 0.993] | 0.386 |

**Selection.** Source: [`../results/MODEL_SELECTION.md`](../results/MODEL_SELECTION.md) line 12:
"Selected under the rule: ViT-B/16 (test AUC 0.994 [0.985, 1.000], recall 0.985 [0.963, 1.000])."
Paired comparison with the runner-up (same file, line 32): EfficientNet-B0 ΔAUC +0.003
[-0.003, +0.010], p (Holm) 1, McNemar b / c 2 / 1, McNemar p (Holm) 1, so the FYP-I data do not show
that the ViT is better than EfficientNet-B0.

**Calibration, errors and training.** Source: [`../results/MODEL_SELECTION.md`](../results/MODEL_SELECTION.md) line 62.

| ECE val / test | FP / FN at tau | FN by magnification | Training stability |
| --- | --- | --- | --- |
| 0.050 / 0.051 | 4 / 2 | 400x 2 | best epoch 4 of 7 run; early stopping: validation image-level AUC did not improve for 3 consecutive epochs (patience); non-finite loss batches 0; warnings 0; resumed at never |

**Cost.** Source: [`../results/baseline_fyp1.md`](../results/baseline_fyp1.md) line 29 and
[`../results/cost.md`](../results/cost.md) line 8.

| Params (M) | GFLOPs / patch | CPU latency ms (mean / p95) | GPU latency ms (mean / p95) | Peak GPU MB (train / infer) | Training time | s / epoch | Best / run epochs |
|---|---|---|---|---|---|---|---|
| 85.7994 | 35.13 | 217.1 / 226.1 | 16.89 / 17.25 | 4601 / 409 | 1.00 h | 496.8 | 4 / 7 |

Learnt parameters 85799425; training time 3597.9 s (`cost.md` line 8).

## Caveats on these results

- **One seed.** FYP-I baselines only; the final choice is made in FYP-II with 3 seeds
  (`MODEL_SELECTION.md` line 10).
- **Optimistic test estimate.** The winner is picked on the test set, and the split is grouped by
  image similarity, not by patient (errata E7) (`MODEL_SELECTION.md` line 9).
- **Reduced budget.** Errata E19 / ADR-0007 (20 epochs, patience 3, 2-epoch sweep instead of
  50 / 7 / 5).
- **Colour shortcut.** The tabular shortcut check found that non-pathology cues alone predict the
  label well (all non-pathology cues: test AUC 0.928 [0.874, 0.968]; global colour histogram:
  0.904 [0.849, 0.948]; [`../results/TABULAR_RESULTS.md`](../results/TABULAR_RESULTS.md) lines
  77, 79). The ViT's high AUC may partly rest on such cues; this was not tested for the image models
  in FYP-I.
- The two confounds above (pretraining data, input normalisation).
