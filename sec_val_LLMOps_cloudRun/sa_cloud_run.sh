#!/bin/bash
set -e # Exit if fail

PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
REPO_NAME="adk-repo"
LOCATION="us-central1"
IMAGE="security-validator-adk"
SA_NAME="security-validator-sa"
JOB_NAME="security-validator-job"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
GCS_BUCKET="p1_adk_bucket"
MODEL_LITE="gemini-2.5-flash-lite"
MODEL_SMART="gemini-2.5-flash"


# Safety check to ensure Project ID was captured
if [ -z "$PROJECT_ID" ]; then
    echo "❌ Error: Could not detect an active gcloud project."
    exit 1
fi

IMAGE_TAG="${LOCATION}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/${IMAGE}"

# repo
if gcloud artifacts repositories describe "${REPO_NAME}" --location="${LOCATION}" &>/dev/null; then
    echo "✅ Repository '${REPO_NAME}' already exists. Skipping creation."
else
    echo "📦 Creating Artifact Registry Repository '${REPO_NAME}'..."
    gcloud artifacts repositories create "${REPO_NAME}" \
        --repository-format=docker \
        --location="${LOCATION}" \
        --description="ADK Repository"
    echo "✅ Repository created successfully."
fi

# build/push image
echo "🏗️ Submitting build to Google Cloud Build..."
#gcloud builds submit --tag ${IMAGE_TAG}

# create cloud-run job
echo "🏃 Creating Cloud Run Job: ${JOB_NAME}..."
gcloud run jobs create ${JOB_NAME} \
    --image ${IMAGE_TAG} \
    --service-account ${SA_EMAIL} \
    --region ${LOCATION} \
    --set-env-vars \
GOOGLE_CLOUD_PROJECT="${PROJECT_ID}",\
GOOGLE_CLOUD_LOCATION="${LOCATION}",\
GOOGLE_GENAI_USE_VERTEXAI="TRUE",\
GCS_BUCKET="${GCS_BUCKET}",\
TEAM_NAME="TEAM-A",\
MODEL_LITE="${MODEL_LITE}",\
MODEL_SMART="${MODEL_SMART}",\
DEBUG="FALSE"

# # 3. Create Cloud Run Job
# echo "🏃 Creating Cloud Run Job: ${JOB_NAME}..."
# gcloud run jobs create ${JOB_NAME} \
#     --image ${IMAGE_TAG} \
#     --service-account ${SA_EMAIL} \
#     --region ${LOCATION} \
#     --set-env-vars="^||^GOOGLE_CLOUD_PROJECT=${PROJECT_ID}|GOOGLE_CLOUD_LOCATION=${LOCATION}|GOOGLE_GENAI_USE_VERTEXAI=TRUE|GCS_BUCKET=${GCS_BUCKET}|TEAM_NAME=TEAM-A|MODEL_LITE=${MODEL_LITE}|MODEL_SMART=${MODEL_SMART}|DEBUG=FALSE"


# execute cloudrun
# gcloud run jobs execute ${JOB_NAME} \
#     --region=${LOCATION} \
#     --update-env-vars GIT_TARGET_URL=""

# check iam role binding
# gcloud projects get-iam-policy ${PROJECT_ID} \
#     --flatten="bindings[].members" \
#     --format="table(bindings.role)" \
#     --filter="bindings.members:service-account:${SA_EMAIL}"

# max retry
# gcloud run jobs update ${JOB_NAME} \
#     --region=${LOCATION} \
#     --max-retries=1

# look @ logs
# gcloud logging read "resource.type=cloud_run_job AND resource.labels.job_name=${JOB_NAME}" \
#     --project=${PROJECT_ID} \
#     --limit=20 \
#     --format="value(textPayload)"

