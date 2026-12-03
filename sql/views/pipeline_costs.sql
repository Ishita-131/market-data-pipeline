-- BigQuery usage and estimated cost per data source, per day.
-- Every job the pipeline runs is labelled pipeline=market-data and
-- source=<source name>, so cost can be attributed to the source that caused it.
-- The estimate uses the on-demand list price; the first 1 TiB scanned each
-- month is free, so at this pipeline's volumes the real bill is zero.
-- INFORMATION_SCHEMA keeps 180 days of job history.
SELECT
  DATE(creation_time, 'Europe/London') AS run_date,
  (SELECT value FROM UNNEST(labels) WHERE key = 'source') AS source,
  job_type,
  COUNT(*) AS jobs,
  SUM(IFNULL(total_bytes_billed, 0)) AS bytes_billed,
  ROUND(SUM(IFNULL(total_bytes_billed, 0)) / POW(1024, 4) * ${usd_per_tib}, 6) AS estimated_cost_usd,
  ROUND(SUM(IFNULL(total_slot_ms, 0)) / 1000, 1) AS slot_seconds
FROM `${project}`.`region-${region}`.INFORMATION_SCHEMA.JOBS_BY_PROJECT
WHERE EXISTS (
  SELECT 1 FROM UNNEST(labels) WHERE key = 'pipeline' AND value = 'market-data'
)
GROUP BY run_date, source, job_type
