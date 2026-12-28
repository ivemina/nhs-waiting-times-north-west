-- Q: Latest RTT month - which specialties hold the most >52-week waits across
-- the six local trusts, and which trust has the longest waits? (CTEs + RANK)
WITH latest AS (SELECT MAX(month) AS m FROM rtt_monthly),
specialty AS (
  SELECT treatment_function, SUM(incomplete_pathways) AS total_waiting,
         SUM(over_52_weeks) AS over_52,
         ROUND(100.0 * SUM(over_52_weeks) / SUM(incomplete_pathways), 2) AS pct_over_52
  FROM rtt_monthly, latest
  WHERE month = latest.m AND is_local = 1 AND treatment_function_code != 'C_999'
  GROUP BY treatment_function)
SELECT *, RANK() OVER (ORDER BY over_52 DESC) AS rank_by_long_waits
FROM specialty ORDER BY over_52 DESC LIMIT 10;
