#!/bin/bash

# --- 🌏 ENV DETECTION ---
OS_TYPE="$(uname -s)"

# 🪟 Windows Interlock: Redirect users to the proper script!
if [[ "$OS_TYPE" == MINGW* ]] || [[ "$OS_TYPE" == MSYS* ]] || [[ "$OS_TYPE" == CYGWIN* ]]; then
    echo "❌ Windows Environment Detected!"
    echo "Please use the native PowerShell script instead. Run this command:"
    echo ".\run_docker.ps1"
    exit 1
fi

# Identify active project
ACTIVE_PROJECT=$(gcloud config get-value project)

# 🐧/🍏 Linux, Mac and Corporate Path
if [ -d "/usr/local/google/home/$USER"/.config/gcloud ]; then
    GCLOUD_PATH="/usr/local/google/home/$USER/.config/gcloud"
    LOCAL_WORKSPACE="/usr/local/google/home/$USER"
else
    GCLOUD_PATH="$HOME/.config/gcloud"
    LOCAL_WORKSPACE="$HOME"
fi

# ADC in cloudshell
CLOUD_SHELL_ADC=$(ls -t /tmp/tmp.*/application_default_credentials.json 2>/dev/null | head -n 1)

# Dynamically locate ADC  
if [ -n "$GOOGLE_APPLICATION_CREDENTIALS" ] && [ -f "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
    ADC_FILE="$GOOGLE_APPLICATION_CREDENTIALS"
elif [ -n "$CLOUD_SHELL_ADC" ] && [ -f "$CLOUD_SHELL_ADC" ]; then
    ADC_FILE="$CLOUD_SHELL_ADC"
else
    ADC_FILE="$GCLOUD_PATH/application_default_credentials.json"
fi


# --- 🔒 VERIFY CREDENTIALS ---
if [ ! -f "$ADC_FILE" ]; then
    echo "❌ Error: Could not find gcloud credentials at $ADC_FILE"
    echo "Please run 'gcloud auth application-default login' and try again."
    exit 1
fi

ADC_MOUNT_SRC="$(dirname "$ADC_FILE")"
ADC_MOUNT_DEST="$(dirname "$ADC_FILE")"
CONTAINER_CREDS_PATH="$ADC_FILE"



# PRINT THE UNMISSABLE BANNER
echo "=================================================="
echo " 🌟 ADK ENTERPRISE SCANNER LAUNCHING 🌟"
echo "=================================================="
echo " ⚠️ IMPORTANT DOCKER MOUNT INFO ⚠️"
echo " Your physical workspace: $LOCAL_WORKSPACE"
echo " Has been mapped inside to: /scan_target/"
echo ""
echo " When the UI asks for a path, ONLY use: /scan_target/"
echo "=================================================="

# $IMAGE_NAME= "adk-security-scanner:latest"

# 4. Execute the Docker run command\
sudo docker run -it --rm -p 8501:8501 \
  -v "$ADC_MOUNT_SRC:$ADC_MOUNT_DEST:ro" \
  -v "$LOCAL_WORKSPACE:/scan_target:ro" \
  --env GOOGLE_APPLICATION_CREDENTIALS="$CONTAINER_CREDS_PATH" \
  --env GOOGLE_CLOUD_PROJECT=$ACTIVE_PROJECT \
  --env GOOGLE_CLOUD_LOCATION=us-central1 \
  --env GOOGLE_GENAI_USE_VERTEXAI=TRUE \
  --env GCS_BUCKET=p1_adk_bucket \
  --env TEAM_NAME=TEAM_B \
  --env MODEL_LITE=gemini-2.5-flash-lite \
  --env MODEL_SMART=gemini-2.5-flash \
  --env STREAMLIT_SERVER_ENABLE_CORS=false \
  --env STREAMLIT_SERVER_ENABLE_XSRF_PROTECTION=false \
  --env STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
  --env STREAMLIT_SERVER_PORT=8501 \
  adk-security-scanner

# sudo docker run -it --rm -p 8501:8501 \
#   -v "$GCLOUD_PATH:$ADC_MOUNT_DEST:ro" \
#   -v "$LOCAL_WORKSPACE:/scan_target:ro" \
#   --env GOOGLE_APPLICATION_CREDENTIALS="$CONTAINER_CREDS_PATH" \
#   --env GOOGLE_CLOUD_PROJECT=$ACTIVE_PROJECT \
#   --env GOOGLE_CLOUD_LOCATION=<region> \
#   --env GOOGLE_GENAI_USE_VERTEXAI=TRUE \
#   --env GCS_BUCKET=<bucket-name> \
#   --env TEAM_NAME=<team-name> \
#   --env MODEL_LITE=<AI light model> \
#   --env MODEL_SMART=<AI Smart model> \
#   --env STREAMLIT_SERVER_ENABLE_CORS=false \
#   --env STREAMLIT_SERVER_ENABLE_XSRF_PROTECTION=false \
#   --env STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
#   --env STREAMLIT_SERVER_PORT=8501 \
#   adk-security-scanner
