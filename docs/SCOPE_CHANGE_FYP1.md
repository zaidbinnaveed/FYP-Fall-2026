# FYP-I scope change (23 Nov 2026)

FYP-I evaluation: **6 Dec 2026**. This file records the supervisor's FYP-I requirements as given
to the team and maps each one to a deliverable. It changes the FYP-I/FYP-II split of SRS §2.2; the
SRS/SDS v1.1 errata are E16–E18 in [`traceability.md`](traceability.md). Sign-off:
[`audit/SUPERVISOR_SIGNOFF.md`](audit/SUPERVISOR_SIGNOFF.md) item 11.

## Requirements (verbatim)

> "Classification models 3nu. CNN ViT LLMs. And a working mock UI.
>  1. Complete dataset (tabular and images). 2. Working classification models. 3. UI: Accepted with minor changes.
>  Student must have a clear concept of using tabulated data and computer vision based image classification for their project."

Team decisions on these requirements (23 Nov 2026):

- Images + CNN/ViT: the pipeline is done; the training run happens on the university GPU.
- Tabular dataset + classical classifiers: **approved** (proposed FR-7.11, errata E16).
- LLM: **on hold.** Nothing LLM-related is built for FYP-I (errata E18).
- Mock UI: built with sensible defaults; the supervisor's "minor changes" are applied when received
  (errata E17).

**Update 1 Dec 2026.** The CNN/ViT baselines ran on **Kaggle** (Tesla T4, 30 Nov 2026, protocol E19),
not on the university GPU: [`results/FYP1_RUN_RECORD.md`](results/FYP1_RUN_RECORD.md). The LLM hold
above was the team's reading of the supervisor's requirements; on 1 Dec 2026 the team lifted it for
one guarded project assistant only (Groq API; PII scrubbing, distress screen, input and output
checks, rate limiting, canned fallback). No other LLM-related work is built. **Supervisor
confirmation is pending** (errata E18 in [`traceability.md`](traceability.md)).

## Mapping to deliverables

| Requirement | Deliverable | Where | Status |
| --- | --- | --- | --- |
| "Classification models … CNN" | ResNet50, EfficientNet-B0, DenseNet121 (one protocol, seed 42) | `ml_research/src/oscc_ml/models/`, `docs/UNI_RUNBOOK.md` | done: seed 42, Kaggle run 30 Nov 2026 (E19 budget); [`results/baseline_fyp1.md`](results/baseline_fyp1.md), [`results/MODEL_SELECTION.md`](results/MODEL_SELECTION.md), [`results/FYP1_RUN_RECORD.md`](results/FYP1_RUN_RECORD.md) |
| "… ViT" | ViT-B/16 under the same protocol | same | done: seed 42, same Kaggle run; selected under the SDS rule (one seed): [`results/MODEL_SELECTION.md`](results/MODEL_SELECTION.md), [`results/baseline_fyp1.md`](results/baseline_fyp1.md), [`model_cards/vit_b_16.md`](model_cards/vit_b_16.md) |
| "… LLMs" | Patient-support chatbot (SRS FR-4.x, FR-6.7, FR-6.8) | `api/app/routers/assistant.py`, `api/app/adapters/llm.py` (branch `feat/fyp1-overhaul`) | full chatbot **on hold** for FYP-I (E18); one **guarded project assistant (Groq)** built 1 Dec 2026 after the team lifted the hold; **supervisor confirmation pending** |
| "Complete dataset (… images)" | Cleaned and deduplicated similarity-group split: 1,179 kept images, 829 / 174 / 176 | `oscc-ml prepare`, `docs/datasheet.md`, ADR-0003/0005 | done (manifest); patches cut in the Kaggle run ([`results/FYP1_RUN_RECORD.md`](results/FYP1_RUN_RECORD.md)); full-data audit report not yet run (`results/dataset_audit.md` is SAMPLE ONLY) |
| "Complete dataset (tabular …)" | Per-image feature table (colour, H&E stain, texture, nuclei-density proxies) on the same split | `ml_research/src/oscc_ml/tabular/`, `data/processed/tabular/oscc_features_v1.csv`, `docs/results/TABULAR_DATA_DICTIONARY.md` | done (Phase T, PR #27): [`results/TABULAR_DATA_DICTIONARY.md`](results/TABULAR_DATA_DICTIONARY.md), [`results/TABULAR_RESULTS.md`](results/TABULAR_RESULTS.md) |
| "Working classification models" (tabular) | Logistic regression, random forest, gradient boosting; τ from validation, test used once, 95% CIs | `oscc_ml.tabular`, run folders in the image-run format | done (Phase T, PR #27): [`results/TABULAR_RESULTS.md`](results/TABULAR_RESULTS.md); its shortcut check is a MAJOR finding (non-pathology cues predict the label well), stated as a limitation |
| "clear concept of using tabulated data and computer vision based image classification" | Viva explainer and a comparison of tabular vs CNN vs ViT from run folders | `docs/TABULAR_VS_CV_EXPLAINER.md`, `docs/results/MODEL_SELECTION.md`, `docs/DATA_DOSSIER.md` | done (documents; PRs #27, #29, #36). Explaining it in the viva is a team task |
| "working mock UI" / "UI: Accepted with minor changes" | React + TypeScript mock UI with fixture data and a "Demo mode" banner | `frontend/`, `docs/UI_DEMO.md` | mock UI done (PR #28); now a working web app on branch `feat/fyp1-overhaul` (see [`FYP1_DELIVERABLES.md`](FYP1_DELIVERABLES.md) row 8); supervisor's "minor changes" **not yet received** (E17) |

## What does not change

- The SRS/SDS design, the research protocol (SDS Appendix A) and the safety rules (CLAUDE.md §3).
- The CNN-vs-ViT benchmark remains the primary research deliverable; the tabular models are an
  additional, interpretable baseline on the **same** images and split.
- Everything in FYP-II (hospital module, integration, the full chatbot if it resumes) stays there.
