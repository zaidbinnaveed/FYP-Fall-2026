# Inference service (internal)

Stateless FastAPI service on the private network (no database). It scores an H&E image with the
trained models using the research package's own preprocessing (`oscc_ml.preprocess`) and model
factory, exactly as `oscc-ml evaluate` does, and returns the outcome per SRS Appendix B.

| Endpoint | Body | 200 response |
| --- | --- | --- |
| `POST /internal/infer` | `{image_uri, model_version_ids}` (empty list = default model) | `[{model_version_id, oscc_probability, outcome, explanation_map_uri, inference_ms, version_tag, architecture, decision_threshold, inconclusive_margin, patch_count, tiling_mode, he_check, model_load_ms, explanation_ms}]` |
| `POST /internal/models/load` | `{model_version_id, weights_uri}` | `{loaded, smoke_test_passed}` |
| `GET /internal/models` | - | registry: ids, run names, tau, margin, test AUC/recall, `is_default`, `loaded` |

Errors use `{error_code, message, details, request_id}`: `NOT_HE_IMAGE` (422, H&E colour check
failed; `details` holds the check result), `VALIDATION_ERROR` (422: URI outside the allowed folder,
other scheme, undecodable or too large image), `NOT_FOUND` (404: image or model version),
`SERVICE_UNAVAILABLE` (503: checkpoint cannot be loaded).

tau and the margin are read from each run's `evaluation.json`; tiling and normalisation from its
`config.resolved.yaml`; the default model is the SDS rule (highest test AUC, recall as
tie-breaker) unless `DEFAULT_MODEL` is set. Without checkpoints only `dummy-v0` is served.

## Local CPU demo

Windows PowerShell, from the repository root. Keep caches and temporary files on E:.

1. Unpack the checkpoints outside the repository (verify the archive first):

   ```powershell
   (Get-FileHash E:\oscc-work\kaggle-results\checkpoints.zip -Algorithm SHA256).Hash
   # must equal 5197AB68A1469656BE979DE77833856D377A0EE7B37D496FAA0454375C5CA0B5
   Expand-Archive E:\oscc-work\kaggle-results\checkpoints.zip -DestinationPath E:\oscc-work\checkpoints
   ```

   The service checks each `best.pt` against `E:\oscc-work\checkpoints\MANIFEST.json` before loading.

2. Environment (run folders with `evaluation.json` are in `E:\oscc-work\fyp1-runs`):

   ```powershell
   $env:UV_CACHE_DIR = "E:\oscc-work\uv-cache"; $env:TMP = "E:\oscc-work\tmp"; $env:TEMP = "E:\oscc-work\tmp"
   $env:UV_PROJECT_ENVIRONMENT = "E:\oscc-work\venv-inference"
   $env:MODEL_CHECKPOINT_DIR = "E:\oscc-work\checkpoints"
   $env:MODEL_RUNS_DIR = "E:\oscc-work\fyp1-runs"
   $env:INFERENCE_UPLOAD_DIR = "$PWD\ml_research\data\sample"
   $env:EXPLANATION_DIR = "E:\oscc-work\inference-check\explanations"
   # optional: $env:DEFAULT_MODEL = "efficientnet_b0"   (fast alternative to the selected ViT-B/16)
   ```

3. Install (CPU torch from the uv cache) and start on port 8001:

   ```powershell
   cd inference
   uv sync --offline        # first time without a warm cache: uv sync
   uv run uvicorn inference_service.main:create_app --factory --host 127.0.0.1 --port 8001
   ```

4. Try it (another PowerShell window):

   ```powershell
   Invoke-RestMethod http://127.0.0.1:8001/internal/models | Format-Table version_tag, decision_threshold, is_default
   Invoke-RestMethod http://127.0.0.1:8001/internal/infer -Method Post -ContentType application/json `
     -Body '{"image_uri": "test/OSCC/OSCC_400x_294.jpg", "model_version_ids": []}'
   ```

   `image_uri` is a path relative to `INFERENCE_UPLOAD_DIR`, an absolute path inside it, or a
   `file://` URI inside it. Swagger UI: http://127.0.0.1:8001/internal/docs

One request is processed at a time and at most `MAX_LOADED_MODELS` (default 1) models stay in
memory, so the service fits an 8 GB laptop. The first request loads the model (`model_load_ms`).

Measure time, outcome and peak memory per model on real images (one child process per model):

```powershell
uv run python scripts/measure_local.py --images test/Normal/Normal_400x_162.jpg test/OSCC/OSCC_400x_294.jpg `
  val/Normal/Normal_100x_34.jpg val/OSCC/OSCC_100x_267.jpg --models vit_b_16 efficientnet_b0 `
  --out E:\oscc-work\inference-check\results.json
```

Tests (CPU, no checkpoints needed; the real-checkpoint tests run only when `MODEL_CHECKPOINT_DIR`
and `MODEL_RUNS_DIR` are set):

```powershell
uv run ruff check . ; uv run ruff format --check . ; uv run mypy ; uv run lint-imports ; uv run pytest
```
