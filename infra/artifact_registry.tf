resource "google_artifact_registry_repository" "images" {
  repository_id          = "market-data"
  location               = var.region
  format                 = "DOCKER"
  description            = "Container images for the market data pipeline"
  cleanup_policy_dry_run = false

  # Keep storage inside the free tier: the five newest images, nothing older than 30 days
  cleanup_policies {
    id     = "keep-latest-5"
    action = "KEEP"
    most_recent_versions {
      keep_count = 5
    }
  }

  cleanup_policies {
    id     = "delete-older-than-30-days"
    action = "DELETE"
    condition {
      older_than = "2592000s"
    }
  }
}
