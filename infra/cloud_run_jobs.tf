resource "google_cloud_run_v2_job" "pipeline" {
  for_each = local.jobs

  name                = "market-data-${each.key}"
  location            = var.region
  deletion_protection = false

  template {
    task_count = 1

    template {
      service_account = google_service_account.runner.email
      timeout         = "600s"
      max_retries     = 1

      containers {
        image = var.initial_image
        args  = each.value.args

        resources {
          limits = {
            cpu    = "1"
            memory = "512Mi"
          }
        }

        env {
          name  = "GCP_PROJECT"
          value = var.project_id
        }

        env {
          name  = "BQ_DATASET"
          value = google_bigquery_dataset.market_data.dataset_id
        }

        env {
          name  = "STOCK_SYMBOLS"
          value = var.stock_symbols
        }

        # Only the stock job needs the API key, read from Secret Manager at run time
        dynamic "env" {
          for_each = each.key == "stock-prices" ? [1] : []
          content {
            name = "ALPHA_VANTAGE_API_KEY"
            value_source {
              secret_key_ref {
                secret  = var.alpha_vantage_secret_id
                version = "latest"
              }
            }
          }
        }
      }
    }
  }

  lifecycle {
    # GitHub Actions deploys new images; Terraform manages everything else
    ignore_changes = [
      template[0].template[0].containers[0].image,
      client,
      client_version,
    ]
  }

  depends_on = [google_secret_manager_secret_iam_member.runner_reads_api_key]
}
