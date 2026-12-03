-- Day-on-day change in every ECB rate (units of currency per euro)
SELECT
  date,
  currency,
  rate,
  LAG(rate) OVER w AS previous_rate,
  ROUND(SAFE_DIVIDE(rate - LAG(rate) OVER w, LAG(rate) OVER w) * 100, 4) AS pct_change
FROM `${project}.${dataset}.fx_rates`
WINDOW w AS (PARTITION BY currency ORDER BY date)
