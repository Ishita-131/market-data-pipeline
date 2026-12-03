-- Bank Rate minus CPI inflation by month: the UK "real" interest rate
WITH bank_rate AS (
  SELECT DATE_TRUNC(date, MONTH) AS month, AVG(rate_pct) AS bank_rate_pct
  FROM `${project}.${dataset}.uk_bank_rate`
  GROUP BY month
),
cpi AS (
  SELECT month, annual_rate_pct AS cpi_pct
  FROM `${project}.${dataset}.uk_inflation`
  WHERE series = 'CPI'
)
SELECT
  month,
  ROUND(bank_rate_pct, 2) AS bank_rate_pct,
  cpi_pct,
  ROUND(bank_rate_pct - cpi_pct, 2) AS real_rate_pct
FROM bank_rate
JOIN cpi USING (month)
