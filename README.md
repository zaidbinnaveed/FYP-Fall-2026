# OSCC Health Intelligence

[Research findings](#research-findings) · [Local evaluation](#run-locally) · [Dataset dossier](docs/DATA_DOSSIER.md)

OSCC Health Intelligence compares seven machine learning baselines for detecting oral squamous cell carcinoma (OSCC) in digitized hematoxylin and eosin (H&E) tissue images. The project includes a reproducible research pipeline, a local CPU screening evaluator, and a public web preview.

[Open the Vercel preview](https://oscc-health-intelligence.vercel.app) · [Read the report](docs/submission/FYP-I%20Report.docx) · [View the defense slides](docs/submission/OSCC%20Presentation.pptx)

![OSCC Health Intelligence home page](docs/submission/current_demo/home.jpg)

## For evaluators

Use the public preview to explore aggregate results. To inspect an individual prediction and its attribution map, run the local CPU evaluator. External patient-grouped validation remains future work.

*Final Year Project I · FAST-NUCES Karachi · AI FYP 1015*

| Environment | Available features |
| --- | --- |
| Public Vercel preview | Research dashboard and model comparisons, Aster chat, Find Care via Google Maps, account and screening preview screens, and email contact link |
| Local evaluator | Email/password accounts with a demo outbox, trained ViT-B/16 inference, an inconclusive decision band, signed attribution maps and optional live Aster |
| FYP-II scope | External patient-grouped validation, in-app facility ranking, appointment and reminder delivery, and production care workflows |

The Vercel deployment serves the React/Vite app and aggregate benchmark data. An isolated FastAPI function handles Aster and keeps the model provider credential on the server. The full API, accounts and CPU inference run in the local evaluator. [Deployment guide](docs/PRODUCT_DEPLOYMENT.md) · [Verification record](docs/verification/PRODUCT_VERIFICATION.md)

## Research findings

From 5,192 files in the Kaggle mirror, 1,224 were originals and 1,179 remained after exclusions and deduplication. The similarity-grouped split contains 829 training, 174 validation and 176 test images. Patient IDs were unavailable in the working copy. The four image models share the E19 protocol. The classical baselines use image-level colour, stain, texture and morphology features.

| Model | Test ROC AUC | Recall | Specificity | F1 |
| --- | ---: | ---: | ---: | ---: |
| **ViT-B/16** | **0.994** | **0.985** | 0.902 | **0.978** |
| EfficientNet-B0 | 0.992 | 0.978 | 0.902 | 0.974 |
| ResNet50 | 0.986 | 0.970 | 0.805 | 0.956 |
| DenseNet121 | 0.981 | 0.956 | **0.927** | 0.966 |
| Gradient boosting | 0.959 | 0.956 | 0.805 | 0.949 |
| Random forest | 0.956 | 0.970 | 0.805 | 0.956 |
| Logistic regression | 0.908 | 0.926 | 0.585 | 0.903 |

The project selected ViT-B/16 on the held-out test set using AUC and recall as the tie-breaker. Its paired AUC difference from EfficientNet-B0 was inconclusive. EfficientNet-B0 took about 32 ms per patch versus 217 ms for ViT on the recorded CPU benchmark. Whole-frame colour alone achieved AUC 0.904. These single-source results apply to the recorded image split, and cross-site performance remains unmeasured. [Model selection and confidence intervals](docs/results/MODEL_SELECTION.md) · [Shortcut audit](docs/results/TABULAR_RESULTS.md) · [Datasheet](docs/datasheet.md)

![Image-level test ROC curves](docs/results/figures/roc_test.png)

### Selected literature

| Source | Contribution to this project |
| --- | --- |
| [Rahman et al., Mendeley Data, 2023](https://doi.org/10.17632/ftmp4cvtmb.2) | Released the oral H&E images that underpin the benchmark. |
| [Dosovitskiy et al., ICLR 2021](https://arxiv.org/abs/2010.11929) | Treated image patches as Transformer tokens. This motivates the ViT baseline alongside CNNs. |
| [Campanella et al., Nature Medicine, 2019](https://doi.org/10.1038/s41591-019-0508-1) | Demonstrated weakly supervised whole-slide pathology and evaluated slide- and patient-level performance. |
| [Howard et al., Nature Communications, 2021](https://doi.org/10.1038/s41467-021-24698-1) | Found that acquisition-site signatures can affect histology model accuracy and bias. This motivates the shortcut audit and external validation. |

The report also records a supplementary offline Qwen2.5-VL experiment with Phikon/FAISS image retrieval. The retrieval condition produced 138 invalid prompt echoes on 176 test attempts, making the strict accuracy result sensitive to output format. [Report, Section 8](docs/submission/FYP-I%20Report.docx) · [Visual RAG defense appendix](docs/submission/Visual%20RAG%20Defense%20Appendix.pptx)

## Run locally

For frontend development, use Node.js 24–26 and npm.

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --mode mockup
```

For trained inference and authentication, install uv and prepare the checkpoint and report paths in the [evaluator quickstart](docs/UI_DEMO.md). Run the following from the repository root.

```powershell
powershell -ExecutionPolicy Bypass -File infrastructure/scripts/demo.ps1
```

The evaluator serves the frontend at `127.0.0.1:5173`, the API at `8000`, and inference at `8001`. Use [the environment template](infrastructure/.env.example) for local settings. For research reproduction, follow the [runbook](docs/UNI_RUNBOOK.md) and [run record](docs/results/FYP1_RUN_RECORD.md), which identify the original benchmark commit, dataset checksum and commands.

## Repository guide

| Path | Responsibility |
| --- | --- |
| [frontend/](frontend) | React/Vite application and browser tests |
| [api/](api) | FastAPI accounts, screenings, assistant and contact |
| [inference/](inference) | CPU checkpoints, decision policy and attribution |
| [ml_research/](ml_research) | Data preparation, training, evaluation and reporting |
| [infrastructure/](infrastructure) | Local launcher, deployment configuration and Vercel staging |
| [docs/](docs) | Specifications, research evidence and submission files |

[Software Requirements Specification](docs/submission/FYP-I%20SRS.docx) · [Software Design Specification](docs/submission/FYP-I%20SDS.docx) · [Requirements traceability](docs/traceability.md) · [Third-party UI credits](docs/THIRD_PARTY_UI.md)

**Team** · Mudassir Bhatti, Zaid Bin Naveed and Shahryar Soomro

**Supervisor** · Miss Rubab Manzar

This is an academic research prototype. Screening outputs and attribution maps require qualified clinical interpretation.
