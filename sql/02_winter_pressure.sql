-- Q: Is local A&E performance worse in winter, and is a trust's performance
-- lower in months when its own attendances are higher than usual?
-- (CTE, CASE, window AVG for trust demeaning, LAG for month-on-month change)
WITH local AS (
  SELECT *, CASE WHEN CAST(strftime('%m', month) AS INTEGER) IN (12,1,2)
                 THEN 'Winter' ELSE 'Rest of year' END AS season
  FROM ae_monthly WHERE is_local = 1 AND month >= '2023-01-01'),
seasonal AS (
  SELECT season, COUNT(*) AS trust_months,
         ROUND(AVG(attendances_type1)) AS avg_attendances,
         ROUND(100.0 * SUM(within_4h_type1) / SUM(attendances_type1), 1) AS pct_within_4h
  FROM local GROUP BY season),
demeaned AS (
  SELECT provider_code, month,
         attendances_type1 - AVG(attendances_type1) OVER (PARTITION BY provider_code) AS att_vs_own_avg,
         pct_within_4h_type1 - AVG(pct_within_4h_type1) OVER (PARTITION BY provider_code) AS pct_vs_own_avg,
         pct_within_4h_type1 - LAG(pct_within_4h_type1) OVER (PARTITION BY provider_code ORDER BY month) AS pct_change_prev_month
  FROM ae_monthly WHERE is_local = 1)
SELECT * FROM seasonal;
-- Demeaned correlation is computed in src/analysis.py from the same logic;
-- the demeaned CTE above shows the SQL window-function equivalent.
