# market-data-pipeline

[![CI](https://github.com/Ishita-131/market-data-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/Ishita-131/market-data-pipeline/actions/workflows/ci.yml)

**A scheduled data pipeline on Google Cloud that loads exchange rates, UK interest rates and inflation, and London share prices into BigQuery.** Built with Python, Terraform, Cloud Run, Cloud Scheduler and GitHub Actions.

Every weekday, three Cloud Run jobs fetch public financial data, check it, and upsert it into BigQuery. SQL views then turn the raw tables into analysis: sterling exchange rates, currency volatility, the UK real interest rate and daily share returns.

| Job | Source | Runs (UK time, weekdays) | Loads into |
|---|---|---|---|
| `ecb-fx` | European Central Bank euro reference rates, about 30 currencies | 16:30 | `fx_rates` |
| `uk-macro` | Bank of England Bank Rate; ONS CPI and CPIH inflation | 09:00 | `uk_bank_rate`, `uk_inflation` |
| `stock-prices` | Alpha Vantage daily prices for Lloyds, Barclays, HSBC and NatWest | 22:00 | `stock_prices` |

## Architecture

```mermaid
flowchart LR
    SRC["ECB · Bank of England<br/>ONS · Alpha Vantage"]

    subgraph GCP["Google Cloud · europe-west2 (London)"]
        CS["Cloud Scheduler<br/>3 weekday schedules"]
        CR["Cloud Run jobs<br/>Python 3.12 container"]
        SM["Secret Manager<br/>API key"]
        BQ[("BigQuery<br/>partitioned tables + views")]
        CL["Cloud Logging<br/>structured JSON"]
        AR["Artifact Registry"]
    end

    GA["GitHub Actions<br/>tests · build · deploy"]

    CS -- "starts on schedule" --> CR
    SM -- "API key at run time" --> CR
    CR -- "HTTPS with retries" --> SRC
    CR -- "staging table, then MERGE" --> BQ
    CR -- "logs" --> CL
    GA -- "keyless auth (Workload Identity Federation)" --> AR
    AR -- "container image" --> CR
```

All infrastructure is defined in Terraform (`infra/`). Each run works like this:

1. Cloud Scheduler starts a Cloud Run job through the Cloud Run Admin API, using a service account that can start these jobs and nothing else.
2. The job fetches each source over HTTPS, retrying with backoff on rate limits and server errors.
3. A data-quality gate checks the batch before anything is written: it can't be empty, keys can't be missing or duplicated, and values must be in a sane range (an exchange rate can't be negative, for example). A failed check stops that source.
4. Valid rows go into a temporary staging table and are `MERGE`d into the target table on their key columns. The staging table is always dropped, even if the merge fails.
5. Every step writes a JSON log line, which Cloud Logging turns into a structured entry with severity, source, row counts and duration.

## Design decisions

- **Idempotent loads.** Re-runs and overlapping backfills never create duplicates, because rows are merged on their keys. A row's `ingested_at` changes only when its values change (`IS DISTINCT FROM`, which is NULL-safe).
- **Failure isolation.** Sources run independently, so one API outage doesn't stop the others. The job still exits with an error, so Cloud Run records the failure and retries once.
- **Least privilege.** There are three service accounts. The runner can write to this dataset and read its one secret. The scheduler can only start these jobs. The deployer can only push images and update the jobs.
- **No long-lived keys.** GitHub Actions authenticates through Workload Identity Federation, restricted to this repository's `main` branch. The Alpha Vantage key lives in Secret Manager and never touches the repository, Terraform state, logs or error messages.
- **Cost attribution.** Every BigQuery job is labelled with `pipeline` and `source`. The `pipeline_costs` view reports bytes billed and estimated cost per source per day from `INFORMATION_SCHEMA`.
- **Partitioning and clustering.** Tables are partitioned by month (inflation by year) and clustered by currency, symbol or series, so queries scan only what they need.
- **Data stays in London.** Every resource, the Terraform state bucket and the secret's replica are in `europe-west2`.
- **Small, safe container.** A slim Python image runs as a non-root user. XML is parsed with `defusedxml`.
- **Infrastructure as code.** Terraform owns everything except the container image, which CI deploys; Terraform ignores image changes so the two never fight.

## Data model

| Table | One row per | Partitioned by | Clustered by |
|---|---|---|---|
| `fx_rates` | date and currency (units per €1) | month | currency |
| `uk_bank_rate` | business day | month | — |
| `uk_inflation` | month and series (CPI, CPIH) | year | series |
| `stock_prices` | trading day and symbol | month | symbol |

| View | What it shows |
|---|---|
| `gbp_fx_rates` | ECB rates re-based to sterling (units per £1), including the euro |
| `fx_daily_changes` | Day-on-day % change for every currency |
| `fx_volatility_30d` | Annualised volatility of daily log returns over the last 30 published rates |
| `uk_real_interest_rate` | Monthly average Bank Rate minus CPI inflation |
| `stock_daily_returns` | Day-on-day % return for each share |
| `pipeline_costs` | BigQuery jobs, bytes billed and estimated cost per source per day |

### Example queries

```sql
-- Sterling against the dollar and the euro over the last 30 days
SELECT date, currency, per_gbp
FROM market_data.gbp_fx_rates
WHERE currency IN ('USD', 'EUR')
  AND date >= DATE_SUB(CURRENT_DATE(), INTERVAL 30 DAY)
ORDER BY date DESC, currency;

-- The UK real interest rate over the last year
SELECT month, bank_rate_pct, cpi_pct, real_rate_pct
FROM market_data.uk_real_interest_rate
ORDER BY month DESC
LIMIT 12;

-- What the pipeline has cost to run this month, by source
SELECT source, SUM(jobs) AS jobs, SUM(bytes_billed) AS bytes_billed,
       SUM(estimated_cost_usd) AS estimated_cost_usd
FROM market_data.pipeline_costs
WHERE run_date >= DATE_TRUNC(CURRENT_DATE(), MONTH)
GROUP BY source;
```

## Project layout

```
pipeline/             Python package: one module per source, quality checks, loader, CLI
tests/                Offline unit tests with recorded API responses
sql/views/            BigQuery views, deployed by Terraform
infra/                Terraform: BigQuery, Cloud Run jobs, Scheduler, IAM, Artifact Registry, GitHub OIDC
scripts/bootstrap.sh  One-time project setup: APIs, state bucket, secret
.github/workflows/    CI (lint, tests, Terraform checks, Docker build) and deploy
```

## Run it locally

No cloud account is needed for a dry run, which fetches and validates the data without writing anything.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt

pytest                                                   # unit tests, no network
python -m pipeline.main --source ecb_fx --dry-run
python -m pipeline.main --source boe_bank_rate --source ons_inflation --dry-run
ALPHA_VANTAGE_API_KEY=your-key python -m pipeline.main --source stock_prices --dry-run
```

Add `--start 2024-01-01` to backfill from a date.

## Deploy to your own Google Cloud project

You need a Google Cloud project with billing enabled (new accounts get free-trial credit) and a free [Alpha Vantage API key](https://www.alphavantage.co/support/#api-key). Run everything in [Cloud Shell](https://shell.cloud.google.com), which already has `gcloud`, Terraform and `git`.

**1. Clone and bootstrap.** This enables the APIs, creates a bucket for Terraform state and asks for your API key (input is hidden).

```bash
git clone https://github.com/Ishita-131/market-data-pipeline.git
cd market-data-pipeline
bash scripts/bootstrap.sh YOUR_PROJECT_ID
```

**2. Create the infrastructure.** If you forked this repository, also pass `-var="github_repository=YOUR_GITHUB_USER/market-data-pipeline"`.

```bash
cd infra
terraform init -backend-config="bucket=YOUR_PROJECT_ID-tfstate"
terraform apply -var="project_id=YOUR_PROJECT_ID"
```

**3. Connect GitHub Actions.** Print the four values the deploy workflow needs:

```bash
terraform output github_actions_variables
```

Add each one as a repository variable in GitHub (**Settings → Secrets and variables → Actions → Variables**). They are identifiers, not secrets. Then run the deploy: **Actions → Deploy → Run workflow**. Future pushes to `main` that change the code deploy automatically.

**4. Load some history (optional).**

```bash
gcloud run jobs execute market-data-ecb-fx --region europe-west2 --wait \
  --args="--source,ecb_fx,--start,2024-01-01"
gcloud run jobs execute market-data-uk-macro --region europe-west2 --wait \
  --args="--source,boe_bank_rate,--source,ons_inflation,--start,2020-01-01"
```

Then open BigQuery in the console and try the example queries. Each job's logs are under **Cloud Run → Jobs → (job) → Logs**.

**To remove everything:** run `terraform destroy -var="project_id=YOUR_PROJECT_ID"`, or delete the project.

## Cost

The pipeline is built to run for pennies a month:

- **Cloud Scheduler:** three jobs, which is the free allowance per billing account.
- **Cloud Run:** three short runs each weekday, a few minutes of compute a month.
- **BigQuery:** a few megabytes of data, far inside the monthly free storage (10 GiB) and query (1 TiB) allowances.
- **Artifact Registry:** a clean-up policy keeps the five newest images and deletes older ones after 30 days.
- **Secret Manager:** one secret.

Set a budget alert in **Billing → Budgets & alerts** anyway; it's good practice on any cloud account.

## Testing

Unit tests run offline against recorded responses from each API. They cover the parsers, the data-quality rules, the generated `MERGE` SQL, staging-table clean-up, job labels and command-line behaviour. CI runs ruff (lint and format), the tests, `terraform fmt` and `validate`, and a Docker build on every push and pull request.

## Data sources

- **Euro foreign exchange reference rates:** [European Central Bank](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html). Source: ECB.
- **Official Bank Rate (series IUDBEDR):** [Bank of England Database](https://www.bankofengland.co.uk/boeapps/database/). Source: Bank of England.
- **CPI and CPIH annual rates (series D7G7 and L55O):** [Office for National Statistics](https://www.ons.gov.uk/economy/inflationandpriceindices). Contains public sector information licensed under the Open Government Licence v3.0.
- **Daily share prices:** [Alpha Vantage](https://www.alphavantage.co/). London prices are in pence.

This repository contains code only and does not redistribute any data.

## Next steps

- Alert on failed runs with a log-based metric and an alerting policy
- A Looker Studio dashboard on the views
- Publish each loaded batch to Pub/Sub so other services can react to new data

## About

Built by Ishita Karamchandani, a software engineer working on cloud data platforms. [Connect on LinkedIn](https://www.linkedin.com/in/ishitakaram).

Released under the [MIT Licence](LICENSE).
