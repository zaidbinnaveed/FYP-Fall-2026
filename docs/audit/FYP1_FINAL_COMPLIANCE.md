# FYP-I final compliance check

> Historical review of the pre-overhaul state. See [current FYP-I evidence](../FYP1_DELIVERABLES.md) and the [current demo guide](../UI_DEMO.md).

Prepared 1 Dec 2026, main at bb4f8c8 (all FYP-I PRs merged: #1, #2, #9–#11, #20–#38; `gh pr list --state merged`). Read-only review: no code, data or other document was changed.

**Summary**
1. Everything the four source documents put in FYP-I is built and merged. Problem formulation, architecture/SDS, dataset pipeline (1,179 kept, 829/174/176) and four seed-42 CNN/ViT baselines (Kaggle T4, 30 Nov 2026, E19 budget) are done. The one gap is the standalone literature review: it exists only inside the proposal.
2. Supervisor items. CNN, ViT, the tabular dataset, the tabular classifiers, the mock UI and the tabular-vs-CV concept are done. **LLM is a supervisor-listed item ("CNN ViT LLMs") and nothing is built: it is on hold (E18) until the supervisor confirms that in writing.** The UI "minor changes" have not been received (E17).
3. The deviations are recorded. The sign-off sheet is **unsigned**: G1 and all 12 rows are blank. **E8 (the τ rule, which changes SDS Appendix A) is not on the sheet.**
4. Some documents still say "not yet run" or "pending the university run" for results that now exist: SCOPE_CHANGE, the ViT model card, traceability, the Dossier and the Explainer. The colour-shortcut "MAJOR finding" is missing from the selection and limitations documents.
5. Numbers match across documents: 1,179; 829/174/176; LR 3e-05; stop epochs 7/9/8/7; test AUCs. The only mismatches are small reference and count slips (§4.3).

Severity: **BLOCKER** = would fail the evaluation, or is an integrity problem · **MAJOR** = an examiner would likely flag it · **MINOR**.

---

## 1. FYP-I deliverables and objectives from the source documents

FYP-I scope clauses: proposal §4(b) `docs/proposal.txt:374-379`; SRS `docs/SRS.md:322`; SDS `docs/SDS.md:388`; plan timeline `docs/IMPLEMENTATION_PLAN.md:340`. Note that the plan's FYP-I evaluation line is at :340, not :331 (see §4.3).

| # | Deliverable / objective | Source | Status | Evidence | Sev. if not done |
| --- | --- | --- | --- | --- | --- |
| 1.1 | Problem formulation | proposal:374; SRS:322 | done | `docs/proposal.txt`, `docs/SRS.md` §1–2; FYP1_DELIVERABLES.md:32 | — |
| 1.2 | Literature review | proposal:375; SRS:322 | **missing** as its own document. It exists only as proposal §3 (`proposal.txt:147-345`) | FYP1_DELIVERABLES.md:33; audit M8 (FYP1_COMPLIANCE_AUDIT.md:62); `docs/LITERATURE_REVIEW.md` does not exist | **MAJOR** |
| 1.3 | System architecture design | proposal:375; SRS:322; SDS:388 | done | `docs/SDS.md`, ADR-0001, PR #1 (D0 skeleton); FYP1_DELIVERABLES.md:34 | — |
| 1.4 | Dataset acquisition | proposal:374; SRS:322 | done | FYP1_DELIVERABLES.md:35; datasheet.md:40-42 (1,224 originals byte-identical to Mendeley v2) | — |
| 1.5 | Dataset preprocessing / pipeline (dedup, label conflicts, grouped split, leakage, patches) | proposal:374; SRS:322; SDS:388 | done | PRs #11, #20, #24; datasheet.md:56-69; FYP1_DELIVERABLES.md:36-37; FYP1_RUN_RECORD.md:17 (Kaggle prepare matched the manifest identity) | — |
| 1.6 | Baseline CNN models (ResNet50, EfficientNet-B0, DenseNet121): implemented and trained | proposal:376-379; SRS:322; SDS:388 | done (seed 42, E19 budget) | baseline_fyp1.md:14-16; FYP1_RUN_RECORD.md:15-20; PR #36 | — |
| 1.7 | Baseline ViT-B/16: implemented and trained | same | done (seed 42, E19 budget) | baseline_fyp1.md:17; PR #36 | — |
| 1.8 | Objective 1: "unified OSCC dataset drawn from public repositories" | proposal:360-361 | partial. One source (Kaggle = Rahman/Mendeley); Multi-OSCC deferred (E11) | datasheet.md:110-119, 164-166 | MINOR (on sheet, row 10) |
| 1.9 | Objective 2: evaluate CNN vs ViT with accuracy, precision, recall, F1, AUC-ROC | proposal:362-364 | done for FYP-I (one seed). The full benchmark is FYP-II | baseline_fyp1.md:12-20; MODEL_SELECTION.md:26-37 | — |
| 1.10 | Plan R1 acceptance: audit report generated from code; leakage test; datasheet complete; **gate G1** | plan:193 | partial. Code and leakage test done. **The committed audit report is a SAMPLE ONLY**. G1 not recorded | dataset_audit.md:3; SUPERVISOR_SIGNOFF.md:12-14 (blank); FYP1_DELIVERABLES.md:38, 44 | **MAJOR** (G1, sample-only audit) |
| 1.11 | Plan R1 step 8: H&E validator, test-split false-reject, ~200 non-histology false-accept set | plan:190 | partial. Validator done; measured on the sample only; false-accept set missing | he_check_sample.md:3; FYP1_DELIVERABLES.md:40 | MINOR |
| 1.12 | Plan R1 step 6: Multi-OSCC `external_positive` split | plan:188 | deferred to FYP-II (E11) | FYP1_DELIVERABLES.md:39 | MINOR (on sheet, row 10) |
| 1.13 | Plan R2 acceptance: four completed runs with validation curves; identical-protocol test green; generated `baseline_fyp1.md` | plan:217 | done | `docs/results/figures/training_*.png` (4); baseline_fyp1.md:3 (generated 2026-11-30T13:08:35Z); traceability.md:38 | — |
| 1.14 | Plan FYP-I evaluation: "dataset + baseline CNN and ViT results + running skeleton" | plan:340 | done | items 1.5–1.7; PR #1 (D0 compose skeleton) | — |
| 1.15 | Plan Dec 2026 D-track: "D1 finish, D3 data compilation starts" | plan:340 | not started. `api/app/routers/` holds only `health.py`; traceability.md:30 says "Planned (D1)" | — | MINOR (not in any FYP-I scope clause; proposal:468-471 schedules the hospital module for Nov 2026–Jan 2027) |
| 1.16 | Proposal Gantt / tasks for Nov–Dec 2026: CNN and ViT development | proposal:482-484, 496-498 | done | items 1.6–1.7 | — |

## 2. Supervisor requirements (verbatim: SCOPE_CHANGE_FYP1.md:10-12)

| # | Item (from the verbatim text) | Status | Evidence | Severity |
| --- | --- | --- | --- | --- |
| S1 | "CNN" (classification models) | done | baseline_fyp1.md:14-16 (test AUC 0.986 / 0.992 / 0.981); `ml_research/src/oscc_ml/models/factory.py` | — |
| S2 | "ViT" | done | baseline_fyp1.md:17 (test AUC 0.994); MODEL_SELECTION.md:12 (selected under the SDS rule, one seed) | — |
| S3 | "LLMs" | **on hold; nothing built.** A supervisor-listed item, on hold pending the supervisor's written confirmation. Only a disabled "coming soon" screen exists | SCOPE_CHANGE_FYP1.md:18, 28; traceability.md:102 (E18); UI_DEMO.md:43; SUPERVISOR_SIGNOFF.md:30 (row 11, unticked) | **BLOCKER** until the supervisor confirms the hold in writing |
| S4 | "a working mock UI" | done (fixtures, Demo-mode banner, fictional hospitals, axe and Playwright) | PR #28; UI_DEMO.md:3; `frontend/src/strings.ts:14`; `frontend/src/fixtures/hospitals.ts:1-5` | — |
| S5 | "Complete dataset (… images)" | done (manifest, Kaggle patch pass). The full-data audit report and patch counts are not in the repo | datasheet.md:64-69; FYP1_RUN_RECORD.md:17; dataset_audit.md:3 (SAMPLE ONLY); results/dataset.md:7-9 (patches "n/a") | MAJOR (sample-only audit, also row 1.10) |
| S6 | "Complete dataset (tabular …)" | done (1179 rows, 69 columns; CSV gitignored, SHA-256 recorded) | TABULAR_RESULTS.md:7-8; TABULAR_DATA_DICTIONARY.md; ADR-0006; PR #27 | — |
| S7 | "Working classification models" | done: 4 image models + 3 tabular | baseline_fyp1.md:12-20; RESULTS_SANITY_CHECKS.md:5 (137 of 137 checks) | — |
| S8 | "UI: Accepted with minor changes" | **minor changes not received / not applied** | FYP1_DELIVERABLES.md:46; traceability.md:101 (E17); UI_DEMO.md does not mention them | MAJOR (needs a human to get the list) |
| S9 | "clear concept of using tabulated data and computer vision based image classification" | done (document). Being able to explain it in the viva is a human task | TABULAR_VS_CV_EXPLAINER.md; MODEL_SELECTION.md:16-24 (tabular vs CNN vs ViT on the same test images) | — |

Unsure: whether "3nu" means "three classification models: CNN, ViT, LLM". If so, the supervisor may expect an LLM-based **classifier**, which is not the chatbot that E18 puts on hold. **Unverified**; ask the supervisor.

## 3. Deviations and the sign-off sheet

Sheet rows are in SUPERVISOR_SIGNOFF.md: row n is at line 19+n (row 1 = :20 … row 12 = :31). Every box is blank (:20-35).

| Deviation | ID | Changes the approved SRS/SDS? | On the sheet? |
| --- | --- | --- | --- |
| Split grouped by pHash similarity, not by patient | E7 (traceability.md:91) | yes (SRS FR-7.2, SDS:4008) | yes, row 1 |
| τ rule as implemented (max F1 among thresholds with recall ≥ 0.95) | E8 (traceability.md:92) | yes (SDS:4010 wording) | **NO**: MAJOR |
| ViT: ImageNet mean/std and 21k pretraining | E9 / ADR-0004 | stated confound (SDS:4000) | yes, rows 2–3 |
| No minority-class augmentation | E10 / ADR-0004 | yes (SDS:438 risk table) | yes, row 4 |
| Multi-OSCC deferred | E11 | yes (plan R1 step 6; RQ3) | yes, row 10 |
| Tissue threshold min(Otsu, 40) | E12 / ADR-0002 | amends plan O5 | yes, row 5 |
| Label-conflict exclusion | E13 / ADR-0003 | fills a gap | yes, row 6 |
| pHash thresholds 4/10 + reviewed list | E14 / ADR-0005 | fills a gap | yes, row 8 |
| Protocol defaults (jitter, warm-up, sweep rule, V1 weights) | E15 / ADR-0004 | fills gaps in SDS App. A | yes, row 7 |
| Tabular dataset + classifiers (proposed FR-7.11) | E16 / ADR-0006 | yes (new FR) | yes, row 11 (cites E16; **ADR-0006 not cited**, MINOR) |
| Mock UI moved into FYP-I | E17 | yes (SRS:322 phasing) | yes, row 11 |
| LLM / chatbot on hold | E18 | yes (SRS FR-4.x, proposal objective 4) | yes, row 11 |
| FYP-I compute budget: 20 epochs, patience 3, 2-epoch sweep | E19 / ADR-0007 | yes (SDS:4006 "50 / patience 7") | yes, row 12 |
| PyTorch only | plan §4.1 | yes (SRS:476, :529 "PyTorch/TensorFlow") | yes, row 9 |
| Generic error codes, healthz, SeaweedFS, `request_id` meanings | E1–E5 / ADR-0001 | yes (SDS error codes, endpoints) | no. Outside E7–E19 and FYP-II-facing: MINOR |
| Training ran on Kaggle with torch 2.14.1+cu130, not the locked 2.15.0 on the university GPU | FYP1_RUN_RECORD.md:12-14 | no (environment only) | no; recorded in the run record. MINOR |
| Selection ranking also includes tabular models | MODEL_SELECTION.md:8, 16-24 | extends the SDS:4012 rule (written for image models) | no. ViT still wins: MINOR |

Every E7–E19 erratum and ADR-0002…0007 is on the sheet **except E8**. ADR-0006 appears only through E16.

## 4. Gaps, undocumented items and consistency

### 4.1 Promised but not delivered (FYP-I)
| Item | Evidence | Sev. |
| --- | --- | --- |
| Standalone literature review | FYP1_DELIVERABLES.md:33; audit M8 | MAJOR |
| Supervisor sign-off and G1 record (audit B2, M7 still open) | SUPERVISOR_SIGNOFF.md:12-35 all blank; FYP1_DELIVERABLES.md:44 | MAJOR |
| Full-data dataset audit report (plan R1 step 3) | dataset_audit.md:3; FYP1_DELIVERABLES.md:38 | MAJOR |
| LLM item | §2 S3 | BLOCKER (until confirmed) |
| H&E full false-reject and false-accept set | he_check_sample.md:3; plan:190 | MINOR |
| Train/inference parity test (audit M3; due in D2) | FYP1_COMPLIANCE_AUDIT.md:57 | MINOR (planned for FYP-II) |
| Multi-OSCC metadata counts with no producing script (audit m5 remainder) | datasheet.md:114-116 vs `ml_research/scripts/` (no such script) | MINOR |
| ViT model card has no results | model_cards/vit_b_16.md:3-4, 29 "Not yet run" | MAJOR (it is the selected model) |

### 4.2 Status of the 23 Nov audit findings (FYP1_COMPLIANCE_AUDIT.md:43-76)
| Finding | Now | Evidence |
| --- | --- | --- |
| B1 pHash thresholds | resolved | ADR-0005; audit :3-7 |
| B2 G1 not recorded | **open** | SIGNOFF:12-14 blank |
| B3 protocol defaults undocumented | resolved | ADR-0004; factory.py:10-11; protocol.yaml:6-7 |
| M1 patient split | errata E7 added; **sign-off open** | traceability:91; SIGNOFF row 1 |
| M2 test read before evaluate | resolved | traceability:56; FYP1_RUN_RECORD.md:40-52 |
| M3 parity test | open (D2 by plan) | audit :57 |
| M4 ViT confounds | stated (E9, model card); sign-off open | model_cards/vit_b_16.md:13-25 |
| M5 minority augmentation | E10; sign-off open | SIGNOFF row 4 |
| M6 Multi-OSCC | E11; deferred | datasheet:110-119 |
| M7 no supervisor sign-off | **open** | SIGNOFF blank |
| M8 literature review | **open** | no file |
| m1, m2, m4, m6, m7, m8, m9 | resolved | audit :10-16; datasheet:42, 71, 108; PR #21 merged |
| m3 | left as history (by design) | audit :70 |
| m5 | ADR-0002 part resolved (adr/0002:21-25); Multi-OSCC count part open | datasheet:114-116 |

### 4.3 Internal consistency
Checked and **consistent**: 1,179 kept and 829/174/176 (README.md:27; datasheet.md:64-68; DATA_DOSSIER.md:90-91; SIGNOFF:12; FYP1_RUN_RECORD.md:17; TABULAR_RESULTS.md:8; TABULAR_VS_CV_EXPLAINER.md:12). Test AUCs 0.986/0.992/0.981/0.994/0.908/0.956/0.959 (baseline_fyp1.md:14-20 = MODEL_SELECTION.md:18-24 = RESULTS_SANITY_CHECKS.md:11-17 = TABULAR_RESULTS.md:15-17). LR 3e-05 (baseline_fyp1.md:5; FYP1_RUN_RECORD.md:19; FYP1_DELIVERABLES.md:42). Stop epochs 7/9/8/7 and best epochs 4/6/5/4 (FYP1_DELIVERABLES.md:42; FYP1_RUN_RECORD.md:20; baseline_fyp1.md:26-29). Training hours = cost.md seconds (cost.md:14-17 vs baseline_fyp1.md:26-29). 35 conflicts / 10 duplicates (DATA_DOSSIER.md:88-89; datasheet.md:61-63).

| # | Mismatch / stale statement | Location A | Location B | Sev. |
| --- | --- | --- | --- | --- |
| C1 | CNN/ViT results "pending the university run"; tabular and UI rows say "Phase T"/"Phase U", not done. This is the supervisor-mapping file the README sends evaluators to | SCOPE_CHANGE_FYP1.md:26-27, 30-33 | baseline_fyp1.md:14-17; FYP1_DELIVERABLES.md:42-46 | **MAJOR** |
| C2 | ViT model card: "every result field is 'not yet run'" | model_cards/vit_b_16.md:3-4, 29 | MODEL_SELECTION.md:12 | **MAJOR** |
| C3 | FR-7.4/7.5 row: "baseline runs not yet run (university GPU)" | traceability.md:37 | FYP1_RUN_RECORD.md:1-20 | **MAJOR** |
| C4 | Colour-shortcut "MAJOR finding" (all non-pathology cues AUC 0.928; colour histogram 0.904) is not among the limitations or the selection caveats | TABULAR_RESULTS.md:77, 79, 83; TABULAR_VS_CV_EXPLAINER.md:73; RESULTS_SANITY_CHECKS.md:52 | missing from MODEL_SELECTION.md:9 (caveats), datasheet.md:129-166 (L1–L5), DATA_DOSSIER.md:112-122 (limitations), FYP1_DELIVERABLES.md | **MAJOR** |
| C5 | Who put the LLM on hold: "supervisor decision" vs "Team decisions" vs "supervisor requirement" | README.md:36 | SCOPE_CHANGE_FYP1.md:14, 18; traceability.md:102 | **MAJOR** (ties to S3) |
| C6 | Other stale "not yet run / pending" rows: FR-7.8 "measurements not yet run" (:45), uni pipeline "real run pending" (:60), Kaggle "not yet run on Kaggle" (:62) | traceability.md:45, 60, 62 | baseline_fyp1.md:24-29; FYP1_RUN_RECORD.md:18 | MINOR |
| C7 | "after the university run" for result files that now exist | DATA_DOSSIER.md:5-6; TABULAR_VS_CV_EXPLAINER.md:6-7; datasheet.md:75; he_check_sample.md:3; dataset_audit.md:3 | FYP1_RUN_RECORD.md:1 (Kaggle run) | MINOR |
| C8 | "G1 line + 11 deviations" but the sheet has 12 | FYP1_DELIVERABLES.md:44 | SUPERVISOR_SIGNOFF.md:31 (row 12) | MINOR |
| C9 | Plan FYP-I evaluation line cited as :331; it is at :340 (:331 is the minority-augmentation bullet) | FYP1_DELIVERABLES.md:23 | IMPLEMENTATION_PLAN.md:331, 340 | MINOR |
| C10 | Status header says `main` at `18db1ab`; main is now `bb4f8c8` (PR #38) | FYP1_DELIVERABLES.md:3 | git log | MINOR |
| C11 | Sheet says "Prepared 23 Nov 2026" but row 12 (ADR-0007, 30 Nov) was added later; row 12's reason cites lab GPU time, while the run happened on Kaggle | SUPERVISOR_SIGNOFF.md:4, 31 | ADR-0007:3; FYP1_RUN_RECORD.md:12 | MINOR |
| C12 | ADR-0004 row 12 still says "max 50, patience 7" with no pointer to ADR-0007 | adr/0004:29 | adr/0007:6-7; protocol.yaml:56, 59 | MINOR |
| C13 | Verifier counts 45/45 and 46/46 in the same audit file (old vs new thresholds; explained only in the header) | FYP1_COMPLIANCE_AUDIT.md:191, 203; traceability.md:59 | FYP1_COMPLIANCE_AUDIT.md:7; DATA_DOSSIER.md:80 | MINOR |
| C14 | "nothing is typed by hand" in docs/results, but FYP1_RUN_RECORD.md is hand-copied (it says so itself) | README.md:55-56 | FYP1_RUN_RECORD.md:3-6 | MINOR |
| C15 | UI shows real numbers only after `npm run sync-report` (summary.json is gitignored). **Checked in the running app (Stage 1 screenshots):** with the real report loaded, each tabular model appears twice, once as "not yet run" and once with real numbers, because the fixture keys `logistic_regression`/`random_forest`/`gradient_boosting` differ from the report keys `tab_logreg`/`tab_random_forest`/`tab_gradient_boosting`. All 28 AUC/recall/specificity/F1 values with CIs match baseline_fyp1.md:14-20 exactly | frontend/src/fixtures/models.ts:55, 63, 71; frontend/src/domain/benchmark.ts:20-31 | the archived mock UI review (U1–U4) | MAJOR |
| C16 | Pack manifests record `git_commit: unknown` | FYP1_RUN_RECORD.md:77-78 | run folders `3f19f565` | MINOR |
| C17 | Patch counts: val 7,941 and test 7,949 quoted from prediction files; train count and the full `dataset.json` are absent | FYP1_DELIVERABLES.md:37 | results/dataset.md:7-9 ("n/a") | MINOR (unverified) |

### 4.4 Delivered but undocumented / documented without code
- No feature found in the code that is missing from every doc. `ml_research/src/oscc_ml/explain/` and `export/` hold only `__init__.py`, matching traceability.md:68 "Planned (R4, R5)". No doc overclaims them.
- `inference/` mentions `dummy-v0` only in a docstring (inference_service/main.py:4). The UI shows `dummy-v0` as fixture text (UI_DEMO.md:39). That matches "Planned (D2)" (traceability.md:31).

## 5. Checklist before 6 Dec 2026

**Human actions (team / supervisor)**
| # | Action | Why |
| --- | --- | --- |
| H1 | Get the supervisor to tick and sign SUPERVISOR_SIGNOFF.md, G1 and rows 1–12. Fill in the G1 "date shown" | B2/M7 open; the reported results rely on E7 and E19 |
| H2 | Get **written** supervisor confirmation that the LLM is on hold for FYP-I. Ask whether "3nu … CNN ViT LLMs" means an LLM classifier | S3 BLOCKER; C5 |
| H3 | Ask the supervisor for the UI "minor changes" list | S8 |
| H4 | Decide whether the proposal's §3 is enough for the literature review, or write a chapter (team authors) | M8 |
| H5 | Viva preparation: each member explains tabular vs CV, E7 (optimistic test), E19 and the colour-shortcut finding | S9; C4 |
| H6 | Before the demo: `npm run sync-report` from the imported results, then `npm run build`. Fix U1 first (the archived mock UI review), otherwise the tabular models show as "not yet run" | C15 |
| H7 | Decide whether a full-data `oscc-ml audit` is needed. It needs the full `dataset.json`, which means re-running `prepare` on Kaggle or at the lab (not on the laptop) | 1.10, S5 |

**Claude can do (docs-only PR, after approval)**
| # | Action | Fixes |
| --- | --- | --- |
| A1 | Add E8 as row 13 of SUPERVISOR_SIGNOFF.md, cite ADR-0006 in row 11, and update the "Prepared" line | §3; C11 |
| A2 | Update SCOPE_CHANGE_FYP1.md:26-33 statuses to done with evidence links | C1 |
| A3 | Fill the ViT model card results from `evaluation.json` / `oscc-ml report` (no hand-typed numbers) | C2 |
| A4 | Refresh the stale traceability rows :37, :45, :60, :62 | C3, C6 |
| A5 | Add the colour-shortcut result as a limitation in datasheet L-list, DATA_DOSSIER limitations and the MODEL_SELECTION caveat (generator text) | C4 |
| A6 | Align the LLM attribution wording in README.md:36 with SCOPE_CHANGE (after H2) | C5 |
| A7 | Fix the small slips C7–C14: line refs, "11 deviations", commit hash, ADR-0004 row 12 pointer, "after the university run" wording, README:55 | C7–C14 |
| A8 | Prepare the exact Kaggle/lab command for a full-data `prepare` + `audit` if H7 says yes | 1.10 |
