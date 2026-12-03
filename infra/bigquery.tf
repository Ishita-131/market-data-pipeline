resource "google_bigquery_dataset" "market_data" {
  dataset_id                 = "market_data"
  location                   = var.region
  description                = "Public financial data loaded by market-data-pipeline"
  delete_contents_on_destroy = true
}

locals {
  ingested_at = { name = "ingested_at", type = "TIMESTAMP", mode = "REQUIRED", description = "When this row was last inserted or changed" }

  tables = {
    fx_rates = {
      description = "ECB euro foreign exchange reference rates"
      partition   = { field = "date", type = "MONTH" }
      clustering  = ["currency"]
      schema = [
        { name = "date", type = "DATE", mode = "REQUIRED", description = "Reference date" },
        { name = "base", type = "STRING", mode = "REQUIRED", description = "Base currency (always EUR)" },
        { name = "currency", type = "STRING", mode = "REQUIRED", description = "Quoted currency, ISO 4217" },
        { name = "rate", type = "FLOAT", mode = "REQUIRED", description = "Units of currency per 1 EUR" },
      ]
    }
    uk_bank_rate = {
      description = "Bank of England official Bank Rate (IUDBEDR)"
      partition   = { field = "date", type = "MONTH" }
      clustering  = []
      schema = [
        { name = "date", type = "DATE", mode = "REQUIRED", description = "Business day" },
        { name = "rate_pct", type = "FLOAT", mode = "REQUIRED", description = "Bank Rate, % per year" },
      ]
    }
    uk_inflation = {
      description = "ONS CPI and CPIH annual inflation rates"
      partition   = { field = "month", type = "YEAR" }
      clustering  = ["series"]
      schema = [
        { name = "month", type = "DATE", mode = "REQUIRED", description = "First day of the month" },
        { name = "series", type = "STRING", mode = "REQUIRED", description = "CPI or CPIH" },
        { name = "annual_rate_pct", type = "FLOAT", mode = "REQUIRED", description = "12-month rate, %" },
      ]
    }
    stock_prices = {
      description = "Daily share prices from Alpha Vantage (London prices in pence)"
      partition   = { field = "date", type = "MONTH" }
      clustering  = ["symbol"]
      schema = [
        { name = "date", type = "DATE", mode = "REQUIRED", description = "Trading day" },
        { name = "symbol", type = "STRING", mode = "REQUIRED", description = "Alpha Vantage symbol" },
        { name = "open", type = "FLOAT", mode = "REQUIRED", description = "Opening price" },
        { name = "high", type = "FLOAT", mode = "REQUIRED", description = "High" },
        { name = "low", type = "FLOAT", mode = "REQUIRED", description = "Low" },
        { name = "close", type = "FLOAT", mode = "REQUIRED", description = "Closing price" },
        { name = "volume", type = "INTEGER", mode = "REQUIRED", description = "Shares traded" },
      ]
    }
  }

  views = toset([
    "fx_daily_changes",
    "fx_volatility_30d",
    "gbp_fx_rates",
    "uk_real_interest_rate",
    "stock_daily_returns",
    "pipeline_costs",
  ])
}

resource "google_bigquery_table" "tables" {
  for_each = local.tables

  dataset_id          = google_bigquery_dataset.market_data.dataset_id
  table_id            = each.key
  description         = each.value.description
  deletion_protection = false
  clustering          = length(each.value.clustering) > 0 ? each.value.clustering : null
  schema              = jsonencode(concat(each.value.schema, [local.ingested_at]))

  time_partitioning {
    field = each.value.partition.field
    type  = each.value.partition.type
  }
}

resource "google_bigquery_table" "views" {
  for_each = local.views

  dataset_id          = google_bigquery_dataset.market_data.dataset_id
  table_id            = each.key
  deletion_protection = false

  view {
    query = templatefile("${path.module}/../sql/views/${each.key}.sql", {
      project     = var.project_id
      dataset     = google_bigquery_dataset.market_data.dataset_id
      region      = var.region
      usd_per_tib = var.bigquery_usd_per_tib
    })
    use_legacy_sql = false
  }

  depends_on = [google_bigquery_table.tables]
}
