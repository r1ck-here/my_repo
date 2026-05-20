#!/bin/bash
set -e # Exit if fail

# set your project ID and SA name as variables to avoid typos
PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
SA_NAME="security-validator-sa"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

# create the service account
gcloud iam service-accounts create $SA_NAME \
    --description="Least-principle SA for Security Validator Cloud Run Job" \
    --display-name="Security Validator SA"

# grant vertex AI user (allow adk to call gemini models)
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/aiplatform.user"

# grant storage object user (allow adk to read RAD policies and write reports)
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/storage.objectUser"

# grant storage bucket viewer(to view status of GCS bucket)
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/storage.bucketViewer"

# grant log writer (allow cloud run execution outputs to appear in GCP Logs Explorer)
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/logging.logWriter"