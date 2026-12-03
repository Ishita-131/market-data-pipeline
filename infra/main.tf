terraform {
  required_version = ">= 1.5"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }

  # State lives in a versioned bucket created by scripts/bootstrap.sh.
  # Supply the bucket at init: terraform init -backend-config="bucket=<project-id>-tfstate"
  backend "gcs" {
    prefix = "market-data-pipeline"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

locals {
  runner    = "serviceAccount:${google_service_account.runner.email}"
  scheduler = "serviceAccount:${google_service_account.scheduler.email}"
  deployer  = "serviceAccount:${google_service_account.deployer.email}"

  # One Cloud Run job per schedule. Bank of England and ONS data share a job
  # so the project stays within Cloud Scheduler's three free jobs.
  jobs = {
    "ecb-fx" = {
      args     = ["--source", "ecb_fx"]
      schedule = "30 16 * * 1-5" # ECB publishes around 16:00 CET (15:00 UK)
    }
    "uk-macro" = {
      args     = ["--source", "boe_bank_rate", "--source", "ons_inflation"]
      schedule = "0 9 * * 1-5"
    }
    "stock-prices" = {
      args     = ["--source", "stock_prices"]
      schedule = "0 22 * * 1-5" # after the London close
    }
  }
}
