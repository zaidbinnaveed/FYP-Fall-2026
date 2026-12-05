# Web app demo (FYP-I)

How to start the OSCC Health Intelligence web app on the presentation laptop, what each part does, and what to do if Groq or the internet fails during the demo. Everything runs on the laptop's CPU; no Docker is needed.

Research prototype only: not a medical device and not a diagnosis.

## What works and what is badged FYP-II

| Area | Status | Notes |
| --- | --- | --- |
| Landing page (`/`) | Works | Editorial home with OSCC tissue illustration and a link to the separate screening workspace. Research numbers come from the synced report, labelled with their source. |
| Screening (`/screening`) | Works, real model | Upload → H&E colour check → the same preprocessing as training (`oscc_ml.preprocess`) → trained checkpoint on CPU → mean of patch probabilities → SRS Appendix B outcome with τ (3 decimals) and m. ViT-B/16 only (selected by highest test AUC), with attention-rollout maps |
| Assistant (every page) | Works with a Groq key | Guarded: PII scrubbed before Groq, never images, distress screen, input and output checks on the full reply before it is streamed, rate limit, timeout and fallback. Explains a screening result and offers "Find hospitals near you" |
| Accounts | Works | Email + password (Argon2id, JWT access/refresh in httpOnly cookies, lockout after 5 failures for 15 min), forgot/reset password, email verification, Google sign-in. Emails are not sent: the links are printed in the API window and written to the demo outbox file (email delivery is FYP-II) |
| Find care (`/hospitals`) | Works | Asks for consent, uses browser geolocation, shows coordinates rounded to 2 decimals, opens oncology hospitals near you in Google Maps; city search fallback |
| In-app hospital ranking (Places API) | Coming in FYP-II | Badged card; `MAPS_API_KEY` and an empty adapter interface are the integration point |
| Appointments, prescription extraction, email reminders | Coming in FYP-II | `/fyp2/*` shells: disabled booking flow, PDF preview and camera capture work locally, extraction disabled, reminders calendar with labelled sample data |
| Research results (`/research`), admin benchmark (`/admin`) | Works | From the synced report; registry status and active model are sample data and say so |

## One-time setup

1. Extract the checkpoints once (never into the repo): `checkpoints.zip` (SHA-256 `5197ab68a1469656be979de77833856d377a0ee7b37d496faa0454375c5ca0b5`) into `E:\oscc-work\checkpoints\`. See `inference/README.md`, section "Local CPU demo".
2. Keys go in `infrastructure/.env` (gitignored; never in `.env.example`, never in chat):
   ```
   GROQ_API_KEY=<your Groq key>
   GOOGLE_CLIENT_ID=<id>.apps.googleusercontent.com
   ```
   The demo launcher passes provider settings to the API through its process environment. The Google OAuth client must list `http://localhost:5173` and `http://127.0.0.1:5173` as authorised JavaScript origins. Optional: `JWT_SECRET` (at least 32 characters) keeps sessions across restarts; `HELPLINE_TEXT` for verified helplines (leave empty until the team has verified numbers).
3. The research report and run folders from the Kaggle run are at `E:\oscc-work\fyp1-report\summary.json` and `E:\oscc-work\fyp1-runs\` (imported with `oscc-ml import-results`).
4. Dependencies: `api/` (`uv sync`), `inference/` (venv `E:\oscc-work\venv-inference`, CPU torch), `frontend/` (`npm ci`).

## Start everything (one command)

From the repository root in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File infrastructure\scripts\demo.ps1
```

It loads `infrastructure/.env`, syncs the research report into the site (`npm run sync-report -- <summary.json> --runs <run folders> --dataset <extraction.json>`), builds the frontend and opens three windows:

| Window | Command | Port |
| --- | --- | --- |
| OSCC inference | `uv run --offline uvicorn inference_service.main:create_app --factory --host 127.0.0.1 --port 8001` with `MODEL_CHECKPOINT_DIR`, `MODEL_RUNS_DIR`, `INFERENCE_UPLOAD_DIR`, `EXPLANATION_DIR` | 8001 |
| OSCC API (demo profile, SQLite) | `uv run uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000` with `APP_PROFILE=demo`, `DATABASE_URL=sqlite+aiosqlite:///E:/oscc-work/demo/demo.db`, `INFERENCE_URL`, `SCREENING_UPLOAD_DIR`, `EXPLANATION_DIR`, `DEMO_OUTBOX_FILE`, plus the keys | 8000 |
| OSCC frontend | `npm run preview -- --host 127.0.0.1 --port 5173 --strictPort` (the site proxies `/api` to port 8000) | 5173 |

Open **http://127.0.0.1:5173**. Use `-Dev` for the Vite dev server instead of the built site. Wait until all three windows say they are running; the first screening also loads the model (a few seconds).

## Demo path (about 5 minutes)

1. Landing page → research results section (AUC with 95% CI from the run folders; ViT-B/16 selected, not significantly different from EfficientNet-B0).
2. **Sign up** → copy the verification link from the API window or `E:\oscc-work\demo\outbox.jsonl` → open it → **Log in** (or **Continue with Google**).
3. **Screening** → drop a real image, e.g. `ml_research/data/sample/test/OSCC/OSCC_400x_294.jpg` → **Run the model**. Measured on this laptop (ViT-B/16, CPU): inference 16.3 s to 25.6 s for this image depending on load, about 55 s from click to result on the first run (model loading and the explanation map included). EfficientNet-B0 scores in about 4–6 s; its Grad-CAM map adds about 8–16 s (`E:\oscc-work\inference-check\results.json`).
4. Result: outcome label + icon, Appendix B wording, p, τ, m, rule, inference time, explanation map, test AUC with CI, disclaimer.
5. **Explain this result** → the assistant explains the band, τ and m, the test performance and the limitations (colour shortcut, one seed, no patient IDs) and offers **Find hospitals near you**.
6. **Find care** → **Use my location** → **Open nearby cancer hospitals in Google Maps**.
7. Optional: **FYP-II preview** (appointments, prescriptions with PDF preview and camera capture, reminders calendar).

Honest notes for questions: one sample image from the validation split (`Normal_400x_162`) is scored "OSCC suspected" by both models — a real model error, not a bug. The four sample images used for timing include training-split images, so they are a timing check, not a test.

## Fallbacks during the demo

| Problem | What happens / what to do |
| --- | --- |
| Groq unavailable, rate-limited or no internet | The assistant answers with a fixed fallback message and links to the site's sections; everything else works offline. The Groq free tier allows only a few requests per minute: leave about 20 s between assistant questions |
| No internet at all | Landing, screening (local model), research, find care (coordinates; the Google Maps link needs internet), FYP-II pages and accounts with email + password all work. Google sign-in needs internet; use email + password |
| Model slow | Allow time for the first ViT inference and explanation map |
| A window was closed | Run `demo.ps1` again |
| Verification link lost | Log in → "Create a new verification link", or read `E:\oscc-work\demo\outbox.jsonl` |
| Port in use | Close the old windows (or `Get-NetTCPConnection -LocalPort 8000,8001,5173`) and start again |

## Tests

| Command | What it checks |
| --- | --- |
| `cd frontend && npm run lint && npm run typecheck && npm test` | 142 unit/component tests incl. axe (auth, screening, assistant, find care, research, landing, FYP-II) |
| `cd frontend && npm run build && npx playwright test --project=chromium` | Browser accessibility at desktop and mobile widths, navigation, skip link, compact menu and assistant panel |
| `DEMO_OUTBOX_FILE=… DEMO_IMAGE=… npx playwright test --project=demo` | The live journey on the running stack: landing → sign up → verify → log in → real screening → assistant → maps link |
| `cd api && uv run pytest` / `cd inference && uv run pytest` | API (auth, assistant guardrails with Groq mocked, screenings) and inference (outcome mapping, preprocessing parity, H&E rejection, explanations) |

The [current evaluator captures](submission/current_demo) show the landing, model and Find care routes, a live screening result, and Aster. The [mock UI gallery](submission/ui_screens) is retained as evidence of the earlier submission pass.
