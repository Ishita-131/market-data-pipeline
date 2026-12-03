variable "project_id" {
  description = "Google Cloud project ID"
  type        = string
}

variable "region" {
  description = "Region for every resource (London by default)"
  type        = string
  default     = "europe-west2"
}

variable "time_zone" {
  description = "Time zone for the job schedules"
  type        = string
  default     = "Europe/London"
}

variable "github_repository" {
  description = "The owner/repo allowed to deploy through Workload Identity Federation"
  type        = string
  default     = "Ishita-131/market-data-pipeline"
}

variable "stock_symbols" {
  description = "Comma-separated Alpha Vantage symbols (.LON = London Stock Exchange)"
  type        = string
  default     = "LLOY.LON,BARC.LON,HSBA.LON,NWG.LON"
}

variable "alpha_vantage_secret_id" {
  description = "Secret Manager secret holding the Alpha Vantage API key (created by bootstrap.sh)"
  type        = string
  default     = "alpha-vantage-api-key"
}

variable "bigquery_usd_per_tib" {
  description = "BigQuery on-demand list price per TiB scanned, for the pipeline_costs view. Check the pricing page for your region."
  type        = number
  default     = 6.25
}

variable "initial_image" {
  description = "Placeholder image for the first apply. GitHub Actions then deploys the real image."
  type        = string
  default     = "us-docker.pkg.dev/cloudrun/container/job:latest"
}
