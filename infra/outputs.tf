output "github_actions_variables" {
  description = "Add these as repository variables in GitHub (Settings > Secrets and variables > Actions > Variables)"
  value = {
    GCP_PROJECT_ID = var.project_id
    GCP_REGION     = var.region
    WIF_PROVIDER   = google_iam_workload_identity_pool_provider.github.name
    DEPLOYER_SA    = google_service_account.deployer.email
  }
}

output "image_repository" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}

output "jobs" {
  value = [for job in google_cloud_run_v2_job.pipeline : job.name]
}
