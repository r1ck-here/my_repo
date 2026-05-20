# ---- 🌍 ENVIRONMENT SETUP (Windows Native) ----

# 1. Dynamically fetch the active project from gcloud
$ACTIVE_PROJECT = (gcloud config get-value project 2>$null).Trim()

if ([string]::IsNullOrWhiteSpace($ACTIVE_PROJECT)) {
    Write-Host "❌ Error: Could not determnine active GCP project." -ForegroundColor Red
    Write-Host "Please run 'gcloud config set project <project-name>' first." -ForegroundColor Yellow
    exit 1
}

# 2. Local Workspace and GCloud Paths (Native Windows Pathing)
$LOCAL_WORKSPACE = "$env:USERPROFILE"
$GCLOUD_PATH = Join-Path $env:APPDATA "gcloud"
$ADC_FILE = Join-Path $GCLOUD_PATH "application_default_credentials.json"

# 3. --- VERIFY CREDENTIALS ---
if (-Not (Test-Path $ADC_FILE)) {
    Write-Host "❌ Error: Could not find ADC credentials at $ADC_FILE" -ForegroundColor Red
    Write-Host "Please run 'gcloud auth applicaion-default login' first." -ForegroundColor Yellow
    exit 1
}

# 3. PRINT THE UNMISSABLE BANNER
Write-Host "===========================================================" -ForegroundColor Cyan
Write-Host " 🌟 ADK ENTERPRISE SCANNER LAUNCHING 🌟 "ForegroundColor Cyan
Write-Host "===========================================================" -ForegroundColor Cyan
Write-Host " ⚠️ IMPORTANT DOCKER MOUNT INFO ⚠️" - ForegroundColor Yellow
Write-Host " Your physical workspace: $LOCAL_WORKSPACE"
Write-Host " Has been mapped inside to: /scan_taget/" -ForegroundColor Green
Write-Host ""
Write-Host " When the UI asks for a path, ONLY use: /scan_target/.." -ForegroundColor Yellow
Write-Host "=============================================================" -ForegroundColor Cyan

$IMAGE_NAME= "adk-security-scanner:latest"

# 4. Execute the Docker Run command
docker run -it -p 8501:8501 `
  -v "$GCLOUD_PATH:/root/.config/gcloud:ro" `
  -v "$LOCAL_WORKSPACE:/scan_target:ro" `
  --env GOOGLE_APPLICATION_CREDENTIALS=/root/.config/gcloud/application_default_credentials.json `
  --env GOOGLE_CLOUD_PROJECT=$ACTIVE_PROJECT `
  --env GOOGLE_CLOUD_LOCATION=<location> `
  --env GOOGLE_CLOUD_GENAI_USE_VERTEXAI=TRUE `
  --env GCS_BUCKET=<bucket-name> `
  --env TEAM_NAME=<team-name> `
  --env MODEL_LITE=gemini.2.5-flash-lite `
  --env MODEL_SMART=gemini.2.5-flash `
  adk-security-scanner