# FYP-I deliverables: evidence and status

Research and prototype evidence reviewed 4 Dec 2026 (PRs #21, #27, #28, #29, #36 and #37 merged to `main`, CI green; for the current `main` commit see `git log`). The working web app (row 8) is on branch `feat/fyp1-overhaul`, not yet merged. **The CNN/ViT baseline training ran
on Kaggle** (Tesla T4, torch 2.14.1+cu130, protocol E19, commit `3f19f565`, one session of
5 h 41 min) instead of the university GPU; the lab run is no longer needed for FYP-I. Run record,
archive hashes and determinism evidence: [`results/FYP1_RUN_RECORD.md`](results/FYP1_RUN_RECORD.md).
Audit details: [`docs/audit/FYP1_COMPLIANCE_AUDIT.md`](audit/FYP1_COMPLIANCE_AUDIT.md).
**Scope change (23 Nov 2026):** the supervisor's FYP-I requirements add a tabular dataset with
classical classifiers and a working mock UI. The team read them as putting the LLM on hold; on
1 Dec 2026 the team lifted the hold for one guarded assistant, and supervisor confirmation is
pending ([`SCOPE_CHANGE_FYP1.md`](SCOPE_CHANGE_FYP1.md), errata E18; rows 7–9 below).

## What FYP-I is

- Proposal §4(b) ([proposal PDF](proposal.pdf), page 10): "The scope of FYP-I covers problem formulation, dataset
  acquisition and preprocessing, literature review, and the design of the system architecture,
  together with initial implementation and training of baseline CNN and ViT classification models."
- SRS §2.2 (`docs/SRS.md:322`): "FYP-I covers problem formulation, dataset acquisition and
  preprocessing, the literature review, the architecture design and the initial baseline CNN and ViT
  training. FYP-II covers full comparative benchmarking, the hospital module and its database, the
  chatbot, end-to-end integration and system testing."
- SDS (`docs/SDS.md:388`): "FYP-I delivers this design together with the dataset pipeline and the
  baseline CNN and ViT models".
- Plan timeline (`docs/IMPLEMENTATION_PLAN.md:340`): "**FYP-I evaluation:** dataset + baseline CNN
  and ViT results + running skeleton".

Status values: **done** = built, CI-green and merged to `main` ·
**not yet run** = code ready, the full-data run has not been executed · **on hold** = paused (see the row) ·
**missing** = not built.

| # | Deliverable | Evidence (files, PRs, commands) | Status |
| --- | --- | --- | --- |
| 1 | Problem formulation | [Proposal](proposal.pdf), SRS §§1–2, final report §1 | done |
| 2 | Literature review | Proposal §3 and [final report](submission/FYP-I%20Report.docx) §2; foundation-model and retrieval context in §8 | done in the final report |
| 3 | System architecture design | `docs/SDS.md` + `docs/figures/SDS/` (supervisor-approved); ADR-0001; D0 running skeleton (PR #1: `api/`, `inference/`, `frontend/`, `infrastructure/docker-compose.dev.yml`, CI) | done |
| 4a | Dataset acquisition | Kaggle copy `ml_research/data/raw/kaggle_kebede` (5,192 files, gitignored); export zip `oscc_kaggle_kebede_v1.zip` on Google Drive, SHA-256 `f75d2568…6c0d` (`docs/UNI_RUNBOOK.md`, PR #22). Provenance: all 1,224 originals byte-identical to the Mendeley Data release `ftmp4cvtmb` v2 (this audit, C1) | done |
| 4b | Dataset cleaning (augmented-copy exclusion, dedup, label conflicts, grouped split, leakage test) | `oscc-ml prepare` (PR #11), ADR-0003 hotfix (PR #20). `prepare --manifest-only` on the full data with ADR-0005 (duplicate threshold 4 + reviewed same-field list): 1,179 kept, 829/174/176, leakage test passed; reproduced independently by `scripts/audit/verify_dataset_independent.py` (46/46 checks, 2 identical runs). The Kaggle run's `prepare` matched the committed manifest identity `f770fb5f…` (1,179 images, 829/174/176) | done |
| 4c | Preprocessing (patch extraction, tissue filter, augmentation) | `oscc_ml.preprocess` (tiling, O5 + ADR-0002), `data/datasets.py` (train-only augmentation, verified in `tests/audit/test_evaluation_hygiene.py`), `docs/results/tissue_filter_check.png` (sample). Full patch extraction ran on Kaggle (val 7,941 and test 7,949 patches in the prediction files); the full `dataset.json` is not in this run's results package | done |
| 4d | Dataset audit report + datasheet (plan R1 steps 3 and 9) | PR #21: `oscc-ml audit` → `docs/results/dataset_audit.md` (**SAMPLE ONLY**), expanded `docs/datasheet.md` (L1–L6) | done for code; full-data audit report **not yet run** (the Kaggle results package carries no full-data `dataset.json`; optional commands in [`UNI_RUNBOOK.md`](UNI_RUNBOOK.md) §9) |
| 4e | Multi-OSCC external positive set (plan R1 step 6) | Metadata only (`ml_research/data/raw/multi_oscc_github`, PR #21 datasheet). No import code, no `external_positive` split | **deferred to FYP-II** (audit M6, errata E11) |
| 4f | H&E colour-profile validator (plan R1 step 8, FR-2.2) | PR #21: `preprocess/he_check.py`, `he-calibrate`, `he-evaluate`, `docs/results/he_check_sample.md` (SAMPLE ONLY) | done; test-split false-reject **not yet run**; ~200 real-photo false-accept set **missing** |
| 5a | Baseline models implemented (ResNet50, EfficientNet-B0, DenseNet121, ViT-B/16) | `oscc_ml.models.factory` (PR #9), identical-protocol test `tests/test_protocol.py` | done |
| 5b | Baseline training (seed 42, all four) | `oscc-ml sweep`, `train-all`, `evaluate`, `report` (PR #9); `uni_run.{ps1,sh}` + `docs/UNI_RUNBOOK.md` (PRs #11, #22); Kaggle runner (PRs #33–#35). Ran on Kaggle 30 Nov 2026: shared LR 3e-05, early stopping at epochs 7/9/8/7; [`results/FYP1_RUN_RECORD.md`](results/FYP1_RUN_RECORD.md) | **done** (PR #36) |
| 5c | Baseline results table (`docs/results/baseline_fyp1.md`, plan R2 acceptance) | [`results/baseline_fyp1.md`](results/baseline_fyp1.md) from `oscc-ml report` after `import-results`; independent recomputation [`results/RESULTS_SANITY_CHECKS.md`](results/RESULTS_SANITY_CHECKS.md) (137/137 checks) | **done** (PR #36) |
| 6 | Supervisor gate G1 (plan R1 acceptance: "supervisor shown the audit") and deviation sign-off | [`audit/SUPERVISOR_SIGNOFF.md`](audit/SUPERVISOR_SIGNOFF.md): G1 and deviation checklist; E8 is documented in traceability | sheet ready; **awaiting the supervisor** (audit B2, M7) |
| 7 | Tabular dataset + classical classifiers (supervisor requirement; proposed FR-7.11) | Phase T (PR #27): `oscc_ml.tabular`; `data/processed/tabular/oscc_features_v1.csv` (gitignored, SHA-256 in `docs/results/TABULAR_RESULTS.md`); [`results/TABULAR_DATA_DICTIONARY.md`](results/TABULAR_DATA_DICTIONARY.md); [`results/TABULAR_RESULTS.md`](results/TABULAR_RESULTS.md); [`TABULAR_VS_CV_EXPLAINER.md`](TABULAR_VS_CV_EXPLAINER.md) | **done** (PR #27) |
| 8 | Working mock UI (supervisor requirement; errata E17) | Phase U: `frontend/`, [`UI_DEMO.md`](UI_DEMO.md) (screens, how to run, screenshots), PR #28. Since then a **working web app** on branch `feat/fyp1-overhaul`: landing page; real CPU inference on the model page with Grad-CAM / attention-rollout maps (`inference/`); accounts with Argon2id and JWT cookies; Google sign-in; guarded Groq assistant; location → Google Maps hand-off; FYP-II feature shells (`frontend/src/fyp2/`) | mock UI **done** (PR #28); working web app built on `feat/fyp1-overhaul` (not yet merged); supervisor's "minor changes" **not yet received** (E17) |
| 9 | LLM / patient-support chatbot | Guarded project assistant: `api/app/routers/assistant.py`, `api/app/services/assistant.py`, `api/app/adapters/llm.py` (Groq; PII scrubbing, distress screen, input and output checks, rate limiting, canned fallback), branch `feat/fyp1-overhaul`; traceability errata E18 | full chatbot (FR-4.x) **on hold** for FYP-I; one **guarded assistant built** 1 Dec 2026 (team decision); **supervisor confirmation pending** |
| 10 | Model selection framework + FYP-I results package | Phase 2B: `oscc-ml report` → `results/MODEL_SELECTION.md`, `results/FYP1_RESULTS_TEMPLATE.md`, cost/dataset tables, figures; [`DATA_DOSSIER.md`](DATA_DOSSIER.md); root README | **done** (PRs #29, #36); all 7 rows filled. Selected under the SDS rule: ViT-B/16 (test AUC 0.994), one seed, not significantly different from EfficientNet-B0. **Caveat not in the generated file:** colour shortcut (see below) |

## Known caveat: colour shortcut (MAJOR finding)

The pre-registered tabular shortcut check finds that non-pathology cues alone predict the label
well: all non-pathology cues test AUC 0.928 [0.874, 0.968]; global colour histogram alone
0.904 [0.849, 0.948] ([`results/TABULAR_RESULTS.md`](results/TABULAR_RESULTS.md) lines 77, 79, 83).
Every model (tabular, CNN, ViT) can exploit colour, so all test AUCs, including the selected
ViT-B/16, must be read with this caveat. It is recorded as datasheet limitation L6 and in
[`DATA_DOSSIER.md`](DATA_DOSSIER.md) (limitation 7). The generated
[`results/MODEL_SELECTION.md`](results/MODEL_SELECTION.md) does not list it among its caveats; it is
not edited by hand. **Follow-up (FYP-II, code):** add the shortcut caveat to the `oscc-ml report`
generator so `MODEL_SELECTION.md` states it.

## How to reproduce what exists today

```bash
cd ml_research
oscc-ml prepare --raw data/raw/kaggle_kebede --manifest-only --out data/processed/<new folder>
python -I scripts/audit/verify_dataset_independent.py --raw data/raw/kaggle_kebede \
    --manifest-dir data/processed/<that folder> --out data/processed/<another folder> \
    --zip data/export/oscc_kaggle_kebede_v1.zip --zip-root kaggle_kebede \
    --expected-zip-sha256 f75d25682388c85469995e16c543ebe4f889cbe8d4c521df37e2bbd1be4a6c0d \
    --mendeley-dir <folder with the saved Mendeley listing JSON>
uv run pytest tests/audit
```

The training results were produced on Kaggle (`notebooks/kaggle_runner.ipynb`; the university route
in `docs/UNI_RUNBOOK.md` gives the same pipeline) and imported with `oscc-ml import-results
results_small.zip` followed by `oscc-ml report`; the exact commands are in
[`results/FYP1_RUN_RECORD.md`](results/FYP1_RUN_RECORD.md).
