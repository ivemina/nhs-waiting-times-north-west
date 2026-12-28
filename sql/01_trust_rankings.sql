-- Q: Which local trusts have best/worst A&E 4-hour performance in the latest
-- month, and how far are they from England? (CTE + window RANK)
WITH latest AS (SELECT MAX(month) AS m FROM ae_monthly),
england AS (
  SELECT 100.0 * SUM(within_4h_type1) / SUM(attendances_type1) AS eng_pct
  FROM ae_monthly, latest WHERE month = latest.m)
SELECT a.provider_name, a.attendances_type1,
       ROUND(a.pct_within_4h_type1, 1) AS pct_within_4h,
       ROUND(a.pct_within_4h_type1 - e.eng_pct, 1) AS pp_vs_england,
       RANK() OVER (ORDER BY a.pct_within_4h_type1 DESC) AS local_rank,
       a.waits_12plus_dta
FROM ae_monthly a, latest, england e
WHERE a.month = latest.m AND a.is_local = 1
ORDER BY local_rank;
