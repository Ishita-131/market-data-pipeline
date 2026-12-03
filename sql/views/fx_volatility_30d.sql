-- Annualised volatility of daily log returns over the last 30 published rates
WITH returns AS (
  SELECT
    date,
    currency,
    LN(rate / LAG(rate) OVER (PARTITION BY currency ORDER BY date)) AS log_return
  FROM `${project}.${dataset}.fx_rates`
)
SELECT
  date,
  currency,
  ROUND(
    STDDEV_SAMP(log_return) OVER (
      PARTITION BY currency ORDER BY date ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
    ) * SQRT(252) * 100,
    2
  ) AS annualised_volatility_pct
FROM returns
WHERE log_return IS NOT NULL
