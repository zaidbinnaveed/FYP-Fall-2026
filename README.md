# OSCC Health Intelligence

A reproducible comparison of CNNs, a Vision Transformer and classical baselines for screening digitized oral H&E histopathology, with a local CPU inference and patient-support prototype.

[Final report](docs/submission/FYP-I%20Report.docx) · [Defense slides](docs/submission/OSCC%20Presentation.pptx) · [Model selection](docs/results/MODEL_SELECTION.md) · [Run record](docs/results/FYP1_RUN_RECORD.md) · [Demo guide](docs/UI_DEMO.md) · [Verification record](docs/submission/Implementation%20Verification.docx)

[Hosted UI mockup](https://oscc-health-intelligence.vercel.app/) uses sample screening results. The local setup runs the live model, accounts, and assistant.

## Research question

How do different model families compare when they see the same oral squamous cell carcinoma (OSCC) data and are evaluated at the image level under one shared protocol? We curated the dataset, evaluated seven baselines, recorded threshold and cost trade-offs, and tested whether simple visual shortcuts could account for some of the apparent performance.

| Track | Current state |
| --- | --- |
| Research | Curated image and tabular data, four trained image models, three trained tabular models, saved predictions and generated figures |
| Evaluator prototype | React/Vite, FastAPI, local CPU inference, email/password demo accounts, decision bands, attribution maps, Aster and a Pakistan-oriented Google Maps search handoff |
| FYP-II | Repeated training seeds, external patient-grouped evaluation, stain controls, curated vector retrieval, hospital ranking and production care workflows |

## Architecture

```mermaid
flowchart LR
    Data[Public H&E images] --> Prepare[Clean, group and extract patches]
    Prepare --> Train[Train and evaluate seven baselines]
    Train --> Report[Saved benchmark report]
    Train --> Checkpoint[CPU checkpoints]
    Report --> UI[React and Vite]
    UI <--> API[FastAPI public API]
    API <--> Inference[FastAPI inference]
    Checkpoint --> Inference
    API --> Store[SQLite and local demo files]
    API --> Aster[Guarded Groq assistant]
    UI --> Maps[Google Maps search]
```

The inference service applies the shared tissue filter and pretrained normalization, averages patch probabilities, applies the validation threshold and an inconclusive margin, and returns a Grad-CAM or attention-rollout map. Aster receives bounded site and research context with general education from NCI. The text provider does not receive screening images.

## Dataset and protocol

The team used the Kebede Kaggle mirror of the **Rahman et al.** H&E image release at 100× and 400×. From 5,192 downloaded files, 1,224 were originals and 1,179 were retained after exclusions and deduplication. We kept similarity groups together across **829 train / 174 validation / 176 test** images. Patient identifiers were unavailable.

Images are split into 224 × 224 tiles using a tissue filter. Training alone uses stochastic augmentation. The image models share the E19 protocol. The Kaggle T4 run used seed 42, 20 sweep trials, shared learning rate `3e-5`, up to 20 epochs, and patience three. The pipeline took 5 h 41 min. The classical models use one row per image with colour, stain, texture and morphology features. [Datasheet](docs/datasheet.md) · [Tabular methodology](docs/results/TABULAR_DATA_DICTIONARY.md) · [Protocol](ml_research/configs/protocol.yaml)

## Held-out results

| Model | ROC AUC | Recall | Specificity | F1 |
| --- | ---: | ---: | ---: | ---: |
| ViT-B/16 | 0.994 | 0.985 | 0.902 | 0.978 |
| EfficientNet-B0 | 0.992 | 0.978 | 0.902 | 0.974 |
| ResNet50 | 0.986 | 0.970 | 0.805 | 0.956 |
| DenseNet121 | 0.981 | 0.956 | 0.927 | 0.966 |
| Gradient boosting | 0.959 | 0.956 | 0.805 | 0.949 |
| Random forest | 0.956 | 0.970 | 0.805 | 0.956 |
| Logistic regression | 0.908 | 0.926 | 0.585 | 0.903 |

The SDS rule selected ViT using test AUC and recall as a tie-breaker. Its paired AUC difference from EfficientNet-B0 was inconclusive. EfficientNet-B0 scored in about 32 ms per patch versus 217 ms for ViT on the recorded CPU benchmark. These are patch timings. The reported winner was selected on the test set, and the dataset is single-source and similarity-grouped. Whole-frame colour alone scored AUC **0.904**, and combined shortcut cues scored **0.928**. The results do not establish performance at a new hospital.

![Image-level test ROC curves](docs/results/figures/roc_test.png)

See the [confidence intervals and paired tests](docs/results/MODEL_SELECTION.md), [saved figures](docs/results/figures), [classical models and shortcut controls](docs/results/TABULAR_RESULTS.md), and [independent checks](docs/results/RESULTS_SANITY_CHECKS.md).

## Run the evaluator app

Prerequisites are Node.js 24–26, npm, uv and the Python versions declared in each service. The tracked `infrastructure/.env.example` lists environment variables. Keep local credentials in the ignored `infrastructure/.env`. Groq is optional for local screening and enables live Aster responses. The demo email flow uses a local outbox. Interactive Google sign-in has not been verified.

On Windows, from the repository root, after preparing the checkpoint, report, and CPU inference environment paths in the [demo guide](docs/UI_DEMO.md):

```powershell
Push-Location api
uv sync
Pop-Location
Push-Location frontend
npm.cmd ci
Pop-Location
powershell -ExecutionPolicy Bypass -File infrastructure\scripts\demo.ps1
```

The frontend opens on `127.0.0.1:5173`, the API on `8000`, and inference on `8001`. The launcher accepts configurable `-WorkDir`, `-Checkpoints`, `-Runs`, `-Report`, and `-InferenceVenv` paths and a `-Dev` switch. For standalone inference, see the [CPU quickstart](inference/README.md). The [current screenshots](docs/submission/current_demo) include a trained-model result, Aster, and mobile views.

## Reproduce the research

The original benchmarks were generated at commit `3f19f565`. Follow the [runbook](docs/UNI_RUNBOOK.md) to prepare the authorized source copy and run the pipeline with the [Kaggle notebook](ml_research/notebooks/kaggle_runner.ipynb) or the lab runner. The sequence is prepare → sweep → train-all → evaluate → report. See the [run record](docs/results/FYP1_RUN_RECORD.md) for archive checksums, provenance and exact CLI commands. To inspect the existing results without retraining:

```powershell
Set-Location ml_research
uv sync
uv run oscc-ml import-results <results_small.zip> --runs-dir <runs>
uv run oscc-ml report --runs-dir <runs>
```

Replace angle-bracket placeholders with actual paths. Import the three tabular run folders alongside the image archive for the combined seven-model report. The dataset, checkpoints, experiment archives, build output and credentials stay outside Git. The [traceability matrix](docs/traceability.md) maps requirements to implementation and evidence.

## Supplementary visual RAG research

The completed private Kaggle run compared archived ViT-B/16 against pinned Qwen2.5-VL-7B with and without three Phikon/FAISS references. On 176 matched test images, full-cohort accuracy was 96.6% for ViT, 65.9% for direct Qwen and 19.9% for visual RAG under the frozen scoring rule. The visual-RAG condition returned an invalid prompt echo in 138 attempts, so the result is sensitive to output formatting. See Section 8 of the editable report for the full comparison and the separately labelled post-hoc check. [Defense appendix](docs/submission/Visual%20RAG%20Defense%20Appendix.pptx)

## Repository layout

| Path | Purpose |
| --- | --- |
| [`ml_research/`](ml_research) | Dataset pipeline, models, training, evaluation and reporting |
| [`inference/`](inference) | Checkpoint loading, scoring, decision policy and explanation generation |
| [`api/`](api) | Account, screening, assistant and demo storage services |
| [`frontend/`](frontend) | Application and browser verification |
| [`infrastructure/`](infrastructure) | Environment template, local launcher and compose configuration |
| [`docs/`](docs) | Proposal, specifications, audits, generated results and submission materials |

## Team and references

Mudassir Bhatti · Zaid Bin Naveed · Shahryar Soomro

FAST-NU Karachi · Project AI FYP 1015 · Supervisor Miss Rubab Manzar

Dataset credit goes to Rahman, Mahanta, Das and Sarma, [Mendeley Data v2, CC BY 4.0](https://doi.org/10.17632/ftmp4cvtmb.2), distributed in the [Kebede Kaggle mirror](https://www.kaggle.com/datasets/ashenafifasilkebede/dataset). See the [proposal](docs/proposal.pdf) and [final report](docs/submission/FYP-I%20Report.docx) for literature and methodology references. Third-party UI credits are in the [license record](docs/THIRD_PARTY_UI.md).

**Research prototype only.** The benchmark and web demo are for academic evaluation. Outputs require qualified clinical interpretation and must never guide care in isolation.
