param(
    [string]$WorkDir = "E:\oscc-work",
    [string]$Checkpoints = "E:\oscc-work\checkpoints",
    [string]$Runs = "E:\oscc-work\fyp1-runs",
    [string]$Report = "E:\oscc-work\fyp1-report\summary.json",
    [string]$InferenceVenv = "E:\oscc-work\venv-inference",
    [switch]$Dev
)

$ErrorActionPreference = "Stop"
$repo = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$demo = Join-Path $WorkDir "demo"
New-Item -ItemType Directory -Force (Join-Path $demo "uploads"), (Join-Path $demo "explanations"), (Join-Path $WorkDir "tmp") | Out-Null

$envFile = Join-Path $repo "infrastructure\.env"
$secrets = @{}
if (Test-Path $envFile) {
    foreach ($line in Get-Content $envFile) {
        if ($line -match '^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$') { $secrets[$Matches[1]] = $Matches[2] }
    }
}
if (-not $secrets["GROQ_API_KEY"]) { Write-Host "GROQ_API_KEY not set: provider-backed Aster answers will be unavailable." -ForegroundColor Yellow }
if (-not $secrets["GOOGLE_CLIENT_ID"]) { Write-Host "GOOGLE_CLIENT_ID not set: Google sign-in shows 'not configured'." -ForegroundColor Yellow }

function Start-Window([string]$Title, [string]$Dir, [hashtable]$Vars, [string]$Command) {
    $previous = @{}
    try {
        foreach ($name in $Vars.Keys) {
            $previous[$name] = [Environment]::GetEnvironmentVariable($name, "Process")
            [Environment]::SetEnvironmentVariable($name, [string]$Vars[$name], "Process")
        }
        $script = "`$Host.UI.RawUI.WindowTitle='$Title'; $Command"
        Start-Process powershell -WindowStyle Hidden -WorkingDirectory $Dir -ArgumentList "-NoProfile", "-NoExit", "-Command", $script | Out-Null
    } finally {
        foreach ($name in $previous.Keys) {
            [Environment]::SetEnvironmentVariable($name, $previous[$name], "Process")
        }
    }
}

$common = @{ TMP = "$WorkDir\tmp"; TEMP = "$WorkDir\tmp" }

$inferenceVars = $common.Clone()
$inferenceVars += @{
    UV_PROJECT_ENVIRONMENT = $InferenceVenv
    MODEL_CHECKPOINT_DIR   = $Checkpoints
    MODEL_RUNS_DIR         = $Runs
    DEFAULT_MODEL          = "20261130T064249Z_vit_b_16_42"
    INFERENCE_UPLOAD_DIR   = "$demo\uploads"
    EXPLANATION_DIR        = "$demo\explanations"
}
Start-Window "OSCC inference :8001" (Join-Path $repo "inference") $inferenceVars "& '$InferenceVenv\Scripts\python.exe' -m uvicorn inference_service.main:create_app --factory --host 127.0.0.1 --port 8001"

$apiVars = $common.Clone()
$apiVars += @{
    APP_PROFILE          = "demo"
    DATABASE_URL         = "sqlite+aiosqlite:///$($demo -replace '\\','/')/demo.db"
    INFERENCE_URL        = "http://127.0.0.1:8001"
    SCREENING_UPLOAD_DIR = "$demo\uploads"
    EXPLANATION_DIR      = "$demo\explanations"
    DEMO_OUTBOX_FILE     = "$demo\outbox.jsonl"
    CORS_ALLOWED_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
    PUBLIC_APP_URL       = "http://127.0.0.1:5173"
}
foreach ($key in "GROQ_API_KEY", "GROQ_MODEL", "GOOGLE_CLIENT_ID", "JWT_SECRET", "HELPLINE_TEXT", "SMTP_HOST", "SMTP_PORT", "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM") {
    if ($secrets[$key]) { $apiVars[$key] = $secrets[$key] }
}
Start-Window "OSCC API :8000" (Join-Path $repo "api") $apiVars "uv run uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000"

$frontend = Join-Path $repo "frontend"
Push-Location $frontend
try {
    if (Test-Path $Report) {
        npm.cmd run -s sync-report -- $Report --runs $Runs --dataset (Join-Path $repo "ml_research\data\processed\tabular\extraction.json")
        if ($LASTEXITCODE -ne 0) { throw "Report sync failed (exit $LASTEXITCODE)." }
    } else {
        Write-Host "No report at ${Report}: research tables will show labelled sample data." -ForegroundColor Yellow
    }
    if (-not $Dev) {
        npm.cmd run -s build
        if ($LASTEXITCODE -ne 0) { throw "Frontend build failed (exit $LASTEXITCODE)." }
    }
} finally { Pop-Location }

$frontendVars = $common.Clone()
$frontendVars["API_PROXY_TARGET"] = "http://127.0.0.1:8000"
if ($Dev) {
    Start-Window "OSCC frontend :5173" $frontend $frontendVars "npm.cmd run dev -- --host 127.0.0.1"
    $url = "http://127.0.0.1:5173"
} else {
    Start-Window "OSCC frontend :5173" $frontend $frontendVars "npm.cmd run preview -- --host 127.0.0.1 --port 5173 --strictPort"
    $url = "http://127.0.0.1:5173"
}

Write-Host "Starting... open $url once the three windows report they are running." -ForegroundColor Green
Write-Host "Demo verification and reset links: $demo\outbox.jsonl (and the API window)." -ForegroundColor Green
