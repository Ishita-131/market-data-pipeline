-- Day-on-day return for each share (London prices are in pence)
SELECT
  date,
  symbol,
  close,
  ROUND(SAFE_DIVIDE(close - LAG(close) OVER w, LAG(close) OVER w) * 100, 4) AS pct_change
FROM `${project}.${dataset}.stock_prices`
WINDOW w AS (PARTITION BY symbol ORDER BY date)
