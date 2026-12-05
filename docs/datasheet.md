# Datasheet: OSCC histopathology benchmark (`oscc-unified-v1`)

Plan R1 step 9 (SRS user-documentation item). Precedence: SDS > SRS > Proposal.

> **Status (30 Nov 2026).** The FYP-I training run happened on Kaggle on 30 Nov 2026 (`docs/results/FYP1_RUN_RECORD.md`): its `prepare` reproduced the dry-run manifest identity (1,179 images, 829/174/176). It ran from `main` at `3f19f565`, before this datasheet's audit code was merged, so its results package carries no full-data audit; the numbers below still come from two clearly marked sources:
> - **Dry run (full dataset, manifest only, 22 Nov 2026, ADR-0005 thresholds).** `oscc-ml prepare --manifest-only` on the complete Kaggle copy, identical for the extracted folder and for `oscc_kaggle_kebede_v1.zip`, and reproduced independently by `ml_research/scripts/audit/verify_dataset_independent.py` (46/46 checks, two byte-identical runs). It covers hashing, deduplication, label-conflict exclusion, grouping, the split and the leakage test, but no patches. Evidence: ADR-0003 and ADR-0005.
> - **SAMPLE ONLY.** The generated audit of the 60-image development sample, `docs/results/dataset_audit.md`.
>
> To replace them, re-run `prepare` on the full data with the audit code merged, then regenerate the audit with `oscc-ml audit --prepared runs/dataset/oscc-unified-v1` (after `import-results`), then replace the marked numbers here with the audit's.

## 1. Purpose

Binary classification of H&E histopathology images into `oscc` and `non_oscc` (normal oral epithelium), for the reproducible CNN-vs-ViT benchmark (research deliverable R). The same images, with their patient groups unknown (see L1), feed training, validation and testing of all four models under one protocol (`ml_research/configs/protocol.yaml`).

**Not for clinical use.** The data and every model trained on it are for research and for a screening aid with a non-diagnostic disclaimer (SRS Appendix B). They are not for diagnosis.

## 2. Sources, citations and licences

Licences were taken only from the dataset pages and APIs, read on 21 Nov 2026.

| Ref | What it is | Role here | Licence (as stated by the source) |
| --- | --- | --- | --- |
| **Rahman original release** | T. Y. Rahman, L. B. Mahanta, A. K. Das, J. D. Sarma, "Histopathological imaging database for Oral Cancer analysis", Mendeley Data, v1 (7 Nov 2019, DOI 10.17632/ftmp4cvtmb.1) and v2 (9 Jan 2023, DOI 10.17632/ftmp4cvtmb.2). Mendeley lists two related articles: doi:10.1111/jmi.12611 and doi:10.1016/j.tice.2019.101322. A pointer README is on GitHub: `Tabassum2019/A-histopathological-image-repository-of-normal-epithelium-of-Oral-Cavity-and-OSCC`. | Origin of every image in [12] | **CC BY 4.0** (Mendeley `data_licence`) |
| **[12]** | A. F. Kebede, "Histopathological Imaging Dataset for Oral Cancer", Kaggle, `ashenafifasilkebede/dataset`, version 1 (updated 21 Jul 2021), 3.19 GB. | Primary benchmark; the copy we actually use | **CC0: Public Domain** (Kaggle page). The images are a repackaging of the CC BY 4.0 Rahman release, so we follow the stricter terms and always credit Rahman et al. |
| **[10]** | J. Guan, J. Guo, Q. Chen, J. Chen, Y. Cai, Y. He, Z. Huang, Y. Wang, Y. Xie, "Multi-OSCC", Zenodo, 13 Aug 2025, DOI 10.5281/zenodo.16842637. | External, positive-only test set (pending, §7) | **CC-BY-SA-4.0** (Zenodo record metadata) |
| **[11]** | J. Guan, "OSCC-PathologyImageDataset", GitHub, commit `8e71e79`. Companion paper: arXiv:2507.16360, as cited in the repository README. | Labels, split file and clinical table for [10] | **GPL-3.0** (GitHub repository licence; it covers the repository contents, the images are on Zenodo) |

Not used here (decision O9, needs supervisor approval): any other external dataset.

## 3. How the data was obtained

- **[12]:** downloaded from Kaggle by the team and extracted to `ml_research/data/raw/kaggle_kebede/`, which is read-only. It holds 5,192 JPEG files in `{train,val,test}/{Normal,OSCC}`:

  | Folder | Normal | OSCC |
  | --- | --- | --- |
  | train | 2,435 | 2,511 |
  | val | 28 | 92 |
  | test | 31 | 95 |

- **Link to the Rahman release.** Checked without downloading any image: the Mendeley file listing (1,224 JPEGs with per-file SHA-256) was compared with the Kaggle copy.
  - All 1,224 Kaggle originals are byte-identical (SHA-256) to the Mendeley v2 files, with none missing on either side (FYP-I audit §4.1, 22 Nov 2026).
  - Mendeley v1 and v2 hold the same 1,224 files with the same names, sizes and SHA-256 (API listings saved 22 Nov 2026).
  - The Kaggle page states "CC0: Public Domain" (JSON-LD `license` field, page retrieved 2026-11-22T13:49:44Z).
- **[11]:** six metadata files only, about 0.7 MB, in `ml_research/data/raw/multi_oscc_github/`: README, LICENSE, `Data/all_metadata.json`, `Data/split_seed=2024.json` and two clinical CSVs. No images.
- **[10]:** the file list was read through the Zenodo API. Nothing was downloaded (§7).

## 4. Composition

**Source files ([12], full copy).**
- 1,224 originals: 290 Normal and 934 OSCC.
  - 100x: 89 Normal and 439 OSCC.
  - 400x: 201 Normal and 495 OSCC.
  - These match the Rahman description of 230 patients.
- 3,968 publisher augmented copies (`aug_<n>_<n>.jpg`, 224×224, train folder only).
- Kept image sizes: 956 are 2048×1536, 222 are 1536×2048 and 1 is 1435×916 (supersedes the plan's "about 2040×1536", audit m3).

**After preparation: dry run, full dataset, manifest only (22 Nov 2026; ADR-0003 and ADR-0005).**

| Quantity | Value |
| --- | --- |
| `aug_` copies excluded by name | 3,968 |
| Same-label duplicates removed (threshold 4 plus the 2 reviewed same-field pairs) | 10 |
| Images excluded for label conflict (17 clusters: 14 byte-identical, 3 near-duplicate) | 35 |
| Kept images | **1,179** |
| Groups | 1,056 (largest 36) |
| train | 829 images (191 non-OSCC / 638 OSCC) |
| val | 174 images (39 / 135) |
| test | 176 images (41 / 135) |
| Leakage test | passed |

No two kept images in different splits are within pHash distance 10; the closest cross-split pair is at 12. pHash distances are always even (each 64-bit pHash has exactly 32 one-bits, checked on all 5,192 files), so thresholds 4/5, 6/7 and 10/11 behave identically (audit m7, ADR-0005). The prepared manifest's identity is recorded in `ml_research/configs/data/expected_manifest.json`, and every `prepare` of this release must reproduce it.

Before ADR-0005 (threshold 6, 21 Nov 2026), the dry run kept 1,172 images (824 / 175 / 173), with 18 conflict clusters and 41 excluded images. Those numbers are superseded.

Patch counts, the tissue-filter statistics and the per-magnification table come only from a full-data `prepare` + `audit`. The Kaggle training run of 30 Nov 2026 cut the patches, but its results package has no full-data `dataset.json`, so the full-data audit is not yet run (optional commands: [`UNI_RUNBOOK.md`](UNI_RUNBOOK.md) §9).

**SAMPLE ONLY: the 60-image development sample** (`docs/results/dataset_audit.md`). 60 kept images give 2,641 patches of 224×224. The tissue filter keeps 81.5% of grid tiles, and no image is reduced to one tile. Patches per image range from 13 to 54, with a median of about 54 at 400x and about 30 at 100x.

**Labels.** `oscc` = 1 and `non_oscc` = 0, taken from the class folder name and never guessed (`prepare` stops on a path with no class folder). Magnification comes from the file name (`100x` / `400x`).

**Class balance.** About 23% of the kept images are non-OSCC (dry run). Training uses `pos_weight` from the training class ratio (protocol), and evaluation reports AUC with CIs plus metrics at τ.

## 5. Preprocessing (`oscc-ml prepare`)

1. **Hash pass.** One image at a time: SHA-256, the pHash of each of the 8 rotations/flips, width/height, label, magnification and publisher folder.
2. **Publisher augmented copies.** `aug_*` files are excluded **by name**. pHash alone cannot link a 224 px crop to its 2048 px original. The manifest records each copy's nearest original.
3. **Deduplication (ADR-0005).** Originals within pHash Hamming distance **4** (minimum over the 8 transforms), or with the same SHA-256, form one duplicate cluster. The reviewed same-field pairs in `ml_research/configs/data/reviewed_duplicates.yaml` are linked as well. Each cluster keeps one image: from the publisher's val/test folders if possible, then the largest.
4. **Label conflicts (ADR-0003).** A cluster whose members carry both labels is excluded as a whole. Each member gets `status = label_conflict`, and the counts go into `dataset.json`.
5. **Grouping.** No patient IDs exist (L1), so images are grouped by pHash similarity (single linkage at distance 10). This is a documented deviation from patient grouping (CLAUDE.md §4).
6. **Split.** Grouped, stratified 70:15:15 with seed 42. `prepare` stops if any split is more than 10 points off target.
7. **Leakage test.** It fails loudly if any SHA-256, duplicate cluster, group, or cross-split pair within pHash distance 10 spans two splits. `oscc-ml check-leakage` and `oscc-ml audit` re-check it from the manifest.
8. **Tiling (O5 + ADR-0002).**
   - Images below 448 px on both sides are resized to 224×224.
   - Otherwise a non-overlapping 224 px grid is used, keeping tiles with at least 50% tissue, where tissue means HSV saturation > min(Otsu, 40).
   - At most 64 evenly spaced tiles are kept per image.
   - When no tile qualifies, the one with the most tissue is kept (single-tile fallback).
   - `PREPROCESS_VERSION` is `pp-0.3.0`. The same module serves inference (D2).
9. **Normalization.** ImageNet mean/std at training time (SDS Appendix A). The baseline uses no stain normalization; decision O4 (Macenko) waits for the R3 ablation.

A regression lock (`ml_research/tests/test_prepare_regression.py`) keeps `prepare`'s output byte-identical on the development sample.

## 6. Split method

- 70:15:15, grouped and stratified by label, seed 42 (`StratifiedGroupKFold`-based), over **pHash similarity groups**.
- **No patient or slide identifiers exist**, either in the Kaggle copy or in the original release (L1). The Mendeley listing was checked on 21 Nov 2026: it has 1,224 JPEGs named `<Class>_<mag>_<n>.jpg` in four folders and no metadata file.
- The split is never changed by hand.

**The publisher's Kaggle split leaks (audit m8).** Among the 1,224 originals, 16 groups of byte-identical files exist. **7 of them span the publisher's own train/val/test folders, and 6 of those carry opposite labels**: the same file is published as Normal in one folder and OSCC in another. These counts (16 / 7 / 6) were recomputed from the verifier's `files.csv` on 22 Nov 2026. Any result reported on the publisher's split is therefore partly measured on images seen in training, sometimes with the opposite label. This is one reason published accuracies on this dataset are not comparable with our leak-free re-split (plan §3 consequence 7). Our `prepare` ignores the publisher's split and excludes conflicting clusters.

## 7. Multi-OSCC ([10]/[11]): external positive-only test set (deferred to FYP-II, audit M6)

- **Role (plan §3, decision 3).** Test only, positives only, never used for training or threshold selection. It measures recall at τ on OSCC from an unseen source, per magnification (×400 is the closest match to [12]).
- **What the metadata holds** ([11], `all_metadata.json`):
  - 1,325 patients, all OSCC, one record per patient: `pid`, six within-OSCC task labels and a `path` to `./Data/NpyData/<pid>.npy`.
  - The six labels: TD 0/1/2 = 450/692/183, CE 112 positive, TI 618, PI 244, LNM 497, REC 275.
  - `split_seed=2024.json` splits the patients 925 / 200 / 200 (train / valid / test). All 1,325 IDs are unique and all appear in the metadata.
  - `clinical_data_2024.csv` has 1,325 rows of clinical variables. It is not used here.
  - There is no normal tissue, so it cannot test specificity.
- **Images.** They are not in the GitHub repository. Zenodo [10] holds one file, `Multi-OSCCPI-Dataset.zip`, of 34,597,662,319 bytes (≈ 34.6 GB, md5 `46e9df38e6a406b3952134b3be973bf4`). From the README and the metadata paths, it contains six images per patient (two each at ×200, ×400 and ×1000) stored as per-patient `.npy` arrays. That layout has not been checked against the actual files, because nothing was downloaded.
- **Status.** The Zenodo API answered from the team laptop on 21 Nov 2026, but the archive is too large for the laptop's connection. The external test is **deferred to FYP-II** (RQ3, audit M6). It is not needed for the FYP-I baselines and is never used for training in the primary benchmark. When it is taken up: download on the university network, then an import step (not written yet) that reads the ×400 (or all) images of the 200 test-split patients, or of all patients.

## 8. Uses

- Intended: the CNN-vs-ViT benchmark and the screening demo, always with the non-diagnostic disclaimer.
- Out of scope: clinical diagnosis, prognosis, any claim about patients outside these sources, and redistribution without the credits in §2.

## 9. Known limitations

### L1. No patient or slide identifiers: images of one patient may fall in different splits

- **GitHub check (18 Nov 2026).** The Rahman GitHub repository (`Tabassum2019/A-histopathological-image-repository-of-normal-epithelium-of-Oral-Cavity-and-OSCC`, last commit `a8ed534`, 6 Dec 2019), read through the GitHub API, contains only a `README.md`: no images, no CSV, no metadata, no releases. It points to Mendeley and states 1,224 images (89 Normal + 439 OSCC at 100x, 201 Normal + 495 OSCC at 400x) from **230 patients**.
- **Mendeley check (21 Nov 2026).** Dataset page and file listing only, no image downloads. Both versions hold just the 1,224 JPEGs (`<Class>_<mag>_<n>.jpg`). There is no metadata file and no patient or slide field, so no patient-to-image mapping exists.

**Consequence.** With 1,224 images from 230 patients, most patients contribute several images. pHash grouping removes copies and near-copies but cannot detect:
- the same patient at 100x and 400x;
- different fields of one slide.

Test metrics may therefore be **optimistic** compared with unseen patients. The bias is the same for all four models, so the comparison suffers less than the absolute numbers.

**Mitigations.**
- The limitation is stated in every report that uses the split.
- The Multi-OSCC external test (§7) gives a check on unseen patients.
- If identifiers ever appear in file paths, `prepare --group-regex` uses them without code changes.

### L2. The source files some images under both classes

The Rahman release, and therefore [12], contains 14 byte-identical Normal/OSCC pairs, for example `Normal_400x_181.jpg` = `OSCC_400x_116.jpg`. Visual checks found 3 more genuine near-duplicate pairs: re-encodes and one rotated copy. These sit in consecutive numbering blocks (for example `Normal_100x_69`–`74` ↔ `OSCC_100x_345`–`350`), which suggests a filing error in the release.

The correct label is unknown, so all members are excluded (ADR-0003). Other mislabelled images that are not duplicates cannot be detected this way.

### L3. pHash threshold at its edge (resolved by ADR-0005)

At distance 6 (the setting before 22 Nov 2026), a few unrelated images were matched:
- one false near-duplicate label-conflict cluster (`dup-00052`: 5 different fields, so 5 usable images excluded);
- one false same-label duplicate (`OSCC_100x_153` ↔ `OSCC_100x_108`, 1 image dropped).

ADR-0005 (22 Nov 2026) set the duplicate threshold to 4 and added a reviewed list of two visually confirmed same-field pairs at distance 6. `dup-00052` and `OSCC_400x_200` are no longer excluded. One pair at distance 6 (`OSCC_100x_66` – `OSCC_400x_489`) stays unconfirmed; it is leak-safe, because both images are in one group and in one split. Leakage is unaffected by the threshold, because grouping at distance 10 keeps similar images in one split.

### L4. Imbalance and acquisition

- About 23% of kept images are non-OSCC, and Normal at 100x is the smallest cell (89 originals).
- All images come from one source, captured on a Leica ICC50 HD microscope according to the Mendeley description. Results may not transfer to other microscopes or scanners. This is what RQ3 and Multi-OSCC address.

### L5. Multi-OSCC images not yet available (deferred to FYP-II)

Only the metadata is local (§7). Until the archive is obtained, which is deferred to FYP-II, there is no external-test result. Reports must say "not yet run".

### L6. Non-pathology cues predict the label (colour shortcut)

The tabular shortcut check (rule fixed before the run: MAJOR if any test AUC ≥ 0.8) gives a **MAJOR finding** ([`results/TABULAR_RESULTS.md`](results/TABULAR_RESULTS.md), "Shortcut check", lines 77, 79, 83):
- all non-pathology cues: test AUC **0.928 [0.874, 0.968]**;
- the global (whole-frame) colour histogram alone: test AUC **0.904 [0.849, 0.948]**.

The whole-frame histogram mixes tissue colour with staining, illumination and background, so this check alone cannot say how much is a stain/acquisition shortcut and how much is real pathology ([`TABULAR_VS_CV_EXPLAINER.md`](TABULAR_VS_CV_EXPLAINER.md) §5). It does mean that colour is a strong cue in this dataset, which every model (tabular, CNN, ViT) can exploit, so the high test AUCs of all models must be read with this caveat. Proposed FYP-II follow-ups: a background-only histogram baseline, stain normalisation (plan O4) and the external Multi-OSCC test (L5).

## 10. Notes for model cards (threats to validity, not dataset limitations)

- **ViT normalization.** The protocol normalizes every model with ImageNet mean/std, as the SDS fixes. The HuggingFace `google/vit-base-patch16-224` checkpoint was trained with mean = std = 0.5, so the ViT sees inputs shifted from its pretraining statistics while the CNNs do not. This is kept for protocol fidelity and must be stated in the ViT model card.
- **Pretraining data differ.**
  - The three CNNs use torchvision `IMAGENET1K_V1` weights (ImageNet-1k).
  - `google/vit-base-patch16-224` was pretrained on ImageNet-21k and fine-tuned on ImageNet-1k, according to its model card.
  - A CNN-vs-ViT difference therefore mixes architecture with pretraining data volume. State this in every model card and in the comparative analysis.
- **Same patches for every model.** All four models see identical patches (tiling fixed by ADR-0002) and the same split, so data differences do not explain model differences.

## 11. Tabular feature dataset (`oscc_features_v1.csv`, Phase T, ADR-0006)

- **What:** one row per kept image (1,179 rows) with the manifest's `image_id`, `split`, `label`,
  `magnification`, `group_id`, the original size (metadata) and 69 measured columns: colour (RGB,
  HSV, L\*a\*b\*), H&E stain optical density, texture (GLCM, LBP) and nuclei-density proxies. Every
  column is defined in [`results/TABULAR_DATA_DICTIONARY.md`](results/TABULAR_DATA_DICTIONARY.md).
- **How:** `oscc-ml tabular-extract --manifest <prepare manifest.csv> --raw <raw folder>`, streamed,
  one image at a time; SHA-256 and size of each image are checked against the manifest. Features are
  measured on a 4x4 box-downsized copy inside the ADR-0002 tissue mask.
- **Same split, no new one:** the split columns are copied from the manifest and re-checked
  (`oscc-ml tabular-check`).
- **Not features:** magnification and image size (metadata; an ablation adds magnification).
  Non-pathology cues (file/JPEG properties, whole-frame colour histogram) are in a separate file,
  `oscc_shortcut_cues_v1.csv`, used only by the shortcut check.
- **Limitations:** nuclei counts are proxies at reduced resolution, not a segmentation; the
  Ruifrok-Johnston stain vectors are generic (eosin values on these bluish images are small and can be
  slightly negative); handcrafted features cannot capture tissue architecture as fully as a CNN/ViT.
- **Files are gitignored** (derived data); the SHA-256 of each file is in `extraction.json` and in
  the Phase T record.
