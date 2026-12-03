-- ECB rates re-based to sterling: units of each currency per 1 GBP
WITH eur_gbp AS (
  SELECT date, rate AS gbp_per_eur
  FROM `${project}.${dataset}.fx_rates`
  WHERE currency = 'GBP'
)
SELECT f.date, f.currency, ROUND(f.rate / g.gbp_per_eur, 6) AS per_gbp
FROM `${project}.${dataset}.fx_rates` AS f
JOIN eur_gbp AS g USING (date)
WHERE f.currency != 'GBP'
UNION ALL
SELECT date, 'EUR' AS currency, ROUND(1 / gbp_per_eur, 6) AS per_gbp
FROM eur_gbp
