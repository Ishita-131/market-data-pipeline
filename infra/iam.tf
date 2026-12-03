# Three service accounts, each with only the access its job needs.

resource "google_service_account" "runner" {
  account_id   = "market-data-runner"
  display_name = "Market data pipeline jobs"
}

resource "google_service_account" "scheduler" {
  account_id   = "market-data-scheduler"
  display_name = "Starts the market data jobs on schedule"
}

resource "google_service_account" "deployer" {
  account_id   = "market-data-deployer"
  display_name = "GitHub Actions deployer"
}

# Runner: write to this dataset only, run query jobs, and read the stock API key
resource "google_bigquery_dataset_iam_member" "runner_data_editor" {
  dataset_id = google_bigquery_dataset.market_data.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = local.runner
}

resource "google_project_iam_member" "runner_job_user" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = local.runner
}

resource "google_secret_manager_secret_iam_member" "runner_reads_api_key" {
  project   = var.project_id
  secret_id = var.alpha_vantage_secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = local.runner
}

# Scheduler: may start these jobs and nothing else
resource "google_cloud_run_v2_job_iam_member" "scheduler_invoker" {
  for_each = google_cloud_run_v2_job.pipeline

  name     = each.value.name
  location = each.value.location
  role     = "roles/run.invoker"
  member   = local.scheduler
}

# Deployer: push images and point the jobs at them
resource "google_artifact_registry_repository_iam_member" "deployer_pushes_images" {
  location   = google_artifact_registry_repository.images.location
  repository = google_artifact_registry_repository.images.name
  role       = "roles/artifactregistry.writer"
  member     = local.deployer
}

resource "google_project_iam_member" "deployer_updates_jobs" {
  project = var.project_id
  role    = "roles/run.developer"
  member  = local.deployer
}

# Updating a job that runs as the runner account requires acting as it
resource "google_service_account_iam_member" "deployer_acts_as_runner" {
  service_account_id = google_service_account.runner.name
  role               = "roles/iam.serviceAccountUser"
  member             = local.deployer
}
