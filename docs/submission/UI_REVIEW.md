# Mock UI review for the FYP-I submission (Stage 1)

Prepared 1 Dec 2026 from `main` at `bb4f8c8`. Status: **awaiting the team's approval** ("UI APPROVED"); no UI code has been changed.

## How the screenshots were made

```bash
cd frontend
npm run sync-report -- E:/oscc-work/fyp1-report/summary.json   # real report (generated 2026-11-30T13:08:35Z, SHA-256 12d08302…aa21f)
npm run build
PW_CHANNEL=chrome UI_SHOTS_DIR=E:/oscc-work/ui-raw npx playwright test --project=submission
cd .. && python -I docs/submission/scripts/optimise_ui_screens.py E:/oscc-work/ui-raw docs/submission/ui_screens
```

- Desktop 1920×1080 (full page) and mobile 390×844 (full page, device scale 2). The "Demo mode" banner is asserted visible on every capture (`frontend/e2e/submission.spec.ts`).
- `summary.json` is the output of `oscc-ml report` on the imported Kaggle run; the same report produced `docs/results/baseline_fyp1.md` and `docs/results/cost.md`. It is gitignored (`frontend/public/report/`), so **a fresh clone shows sample data until `npm run sync-report` is run** — do this on the presentation laptop.
- Accessibility: `npx playwright test --project=chromium` with the real report loaded: 9/9 passed (axe WCAG 2.1 A/AA + best practice, zero violations on every page; keyboard skip link).

## Screens

| File | Route | Data shown |
| --- | --- | --- |
| `ui_screens/01-login.png` | `/login` | none |
| `ui_screens/02-upload.png` | `/upload` | none |
| `ui_screens/03-result-oscc-suspected.png` | `/result/case-a` | sample (labelled), p 0.91, τ 0.50, m 0.05, `dummy-v0` |
| `ui_screens/04-result-inconclusive.png` | `/result/case-b` | sample (labelled), p 0.52 |
| `ui_screens/05-result-non-oscc.png` | `/result/case-c` | sample (labelled), p 0.12 |
| `ui_screens/06-compare-models.png` | `/compare?case=case-a` | per-case predictions: sample (labelled); benchmark: real ("Results from run folders") |
| `ui_screens/07-hospitals.png` | `/hospitals` | fictional Demo Hospital A–E |
| `ui_screens/08-treatment-reminders.png` | `/treatment` | example plan |
| `ui_screens/09-admin-benchmark.png` | `/admin` | registry statuses: sample; metrics: real |
| `ui_screens/10-chatbot-coming-soon.png` | `/support` | "coming soon", on hold |
| `ui_screens/m1-upload.png`, `m2-result-oscc-suspected.png`, `m3-hospitals.png` | mobile | as above |
| `ui_screens/_overview.png` | contact sheet | — |

## Numbers in the UI vs the repo (source map)

| UI value | Source | Match |
| --- | --- | --- |
| AUC, recall, specificity, F1 with 95% CI, all 7 models (Compare, Admin) | `docs/results/baseline_fyp1.md:14-20` | **exact** (all 28 values with CIs) |
| τ (Admin): 0.30 / 0.39 / 0.60 / 0.39 / 0.20 / 0.42 / 0.61 | `baseline_fyp1.md:14-20` τ column: 0.297 / 0.393 / 0.600 / 0.386 / 0.200 / 0.424 / 0.609 | same values, **rounded to 2 dp instead of 3** (MINOR) |
| Parameters (Admin): 23.5 M, 4.0 M, 7.0 M, 85.8 M, 68, 70.5 k, 12.7 k | `docs/results/cost.md:5-11`: 23510081, 4008829, 6954881, 85799425, 68, 70490, 12724 | consistent (abbreviated) |
| CPU latency (Admin): 77.0, 32.1, 86.0, 217.1, 2.4, 128.9, 11.5 ms | `baseline_fyp1.md:26-32` (mean, 1 dp): 77.0 … 11.5; `cost.md:5-11` (2 dp): 77.03, 32.09, 85.98, 217.11, 2.43, 128.90, 11.45 | **exact vs `baseline_fyp1.md`**; unit differs (224 px patch vs feature row) and the UI does not say so (MAJOR, see U3) |
| Report time "30 Nov 2026, 18:08 (PKT)" | `summary.json` `generated_at` 2026-11-30T13:08:35Z | correct UTC → PKT |
| Per-case probabilities, τ per model on Compare, result p/τ/m | `frontend/src/fixtures/samples.ts`, `fixtures/models.ts` | sample data, labelled "Sample data — not real results" |

## Issues and proposed fixes (not applied)

| # | Severity | Screen | Issue | Proposed fix |
| --- | --- | --- | --- | --- |
| U1 | MAJOR | Compare, Admin | Each tabular model appears **twice**: "Logistic regression — not yet run" and "Logistic regression (tabular)" with real numbers. The UI therefore claims the tabular models are not run, contradicting `TABULAR_RESULTS.md`. Cause: fixture keys `logistic_regression` / `random_forest` / `gradient_boosting` (`src/fixtures/models.ts:55,63,71`) ≠ report keys `tab_logreg` / `tab_random_forest` / `tab_gradient_boosting`; merge in `src/domain/benchmark.ts:20-31` | Rename the three fixture keys (and `sampleThresholds`) to the report keys; add a test that every report architecture maps to a registry entry |
| U2 | MAJOR | Admin | Real metrics sit next to version names `resnet50-sample` etc. and the status "n/a"; the banner says "sample data". A viewer cannot tell what is real | Version column: show the run folder name / "Kaggle run 30 Nov 2026" when the report is loaded; status "Registered (sample)" → "Benchmark only"; banner wording "Demo mode — sample data unless marked 'Results from run folders'" |
| U3 | MAJOR | Admin | "CPU latency (ms)" mixes per-patch (image) and per-feature-row (tabular) timings; RF 128.9 ms looks slower than ResNet50 | Add the unit per row ("per 224 px patch" / "per feature row"), as `cost.md` does |
| U4 | MINOR | Admin | τ shown to 2 dp; every source (`baseline_fyp1.md`, `MODEL_SELECTION.md`) uses 3 dp | Show τ to 3 dp |
| U5 | MINOR | Admin | CI columns wrap onto two lines; "★ Active" wraps; model column very wide | `white-space: nowrap` on numeric cells, narrower model column, version on a second line in smaller text |
| U6 | MINOR | All desktop | Plain underlined text links for the menu; no header bar; the page looks like a document rather than an app at 1920 px; large empty area right and below on login/upload/support | Header bar (brand + nav tabs with an active underline), centred card for login, max content width kept |
| U7 | MINOR | Login, Compare, Treatment, Admin | The Upload → Result → Hospitals → Support step indicator appears on pages that are not part of the flow, with no step active | Show the stepper only on the four flow pages; render it as numbered circles |
| U8 | MINOR | Result | "Sample data" chip uses the same red as "OSCC suspected", so it reads like part of the outcome | Neutral grey or amber chip for "Sample data" |
| U9 | MINOR | Treatment | "Mark as taken / Snooze 10 min / Skip" use unstyled browser buttons, unlike the blue primary buttons | Secondary button style from `theme.ts` |
| U10 | MINOR | Upload | Native "Choose File" control; sample-case cards are clickable only on the link text | Styled file drop zone; whole card clickable |
| U11 | MINOR | Mobile | The menu takes three lines (about a third of the first screen) before any content | Collapsible menu button below 640 px |
| U12 | MINOR | Compare | Rows with outcome badges are taller than "n/a" rows; badge font larger than the table text | Smaller badge variant inside tables |
| U13 | MINOR | Treatment | "17 of 21 reminders marked as taken" is example data without the "Sample data" chip (only the footer covers it) | Add the chip |

Not issues: the outcome wording matches SRS Appendix B (`src/strings.test.ts`); outcomes always use icon + label; the disclaimer is on every result, treatment and support screen; hospitals are fictional with no phone numbers; the chatbot screen states plainly that it is on hold and has no input box.
