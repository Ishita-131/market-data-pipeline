#!/usr/bin/env bash
# One-time setup for a new Google Cloud project. Run it in Cloud Shell:
#
#   bash scripts/bootstrap.sh YOUR_PROJECT_ID
#
# It enables the APIs the pipeline needs, creates a versioned bucket for
# Terraform state, and stores the Alpha Vantage API key in Secret Manager
# (the key is typed in hidden and never written to disk or Terraform state).
# It is safe to run more than once.
set -euo pipefail

PROJECT_ID="${1:?Usage: bash scripts/bootstrap.sh PROJECT_ID}"
REGION="${REGION:-europe-west2}"
STATE_BUCKET="gs://${PROJECT_ID}-tfstate"
SECRET_ID="alpha-vantage-api-key"

echo "==> Project ${PROJECT_ID}, region ${REGION}"
gcloud config set project "${PROJECT_ID}" >/dev/null

echo "==> Enabling APIs (this can take a minute or two)"
gcloud services enable \
  artifactregistry.googleapis.com \
  bigquery.googleapis.com \
  cloudresourcemanager.googleapis.com \
  cloudscheduler.googleapis.com \
  iam.googleapis.com \
  iamcredentials.googleapis.com \
  run.googleapis.com \
  secretmanager.googleapis.com \
  storage.googleapis.com \
  sts.googleapis.com

echo "==> Terraform state bucket"
if gcloud storage buckets describe "${STATE_BUCKET}" >/dev/null 2>&1; then
  echo "    ${STATE_BUCKET} already exists"
else
  gcloud storage buckets create "${STATE_BUCKET}" \
    --location="${REGION}" \
    --uniform-bucket-level-access \
    --public-access-prevention
  gcloud storage buckets update "${STATE_BUCKET}" --versioning
fi

echo "==> Alpha Vantage API key (Secret Manager: ${SECRET_ID})"
if ! gcloud secrets describe "${SECRET_ID}" >/dev/null 2>&1; then
  gcloud secrets create "${SECRET_ID}" \
    --replication-policy=user-managed \
    --locations="${REGION}"
fi

existing_version="$(gcloud secrets versions list "${SECRET_ID}" \
  --filter="state=ENABLED" --format="value(name)" --limit=1)"
if [[ -n "${existing_version}" ]]; then
  echo "    A key is already stored. To replace it, run:"
  echo "    gcloud secrets versions add ${SECRET_ID} --data-file=-"
else
  read -rsp "    Paste your Alpha Vantage API key (hidden), then press Enter: " api_key
  echo
  if [[ -z "${api_key}" ]]; then
    echo "No key entered. Run the script again when you have one." >&2
    exit 1
  fi
  printf '%s' "${api_key}" | gcloud secrets versions add "${SECRET_ID}" --data-file=-
  unset api_key
fi

cat <<EOF

Bootstrap complete. Next, create the infrastructure:

  cd infra
  terraform init -backend-config="bucket=${PROJECT_ID}-tfstate"
  terraform apply -var="project_id=${PROJECT_ID}"

EOF
