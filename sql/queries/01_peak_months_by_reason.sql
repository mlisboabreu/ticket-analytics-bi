-- Question: which reasons spike in the planting season (Sep-Nov)?
-- Compares each reason's monthly average inside vs outside the season (JOIN not needed: uses the fact view).
WITH monthly AS (
  SELECT reason,
         date_trunc('month', created_at)::date AS month,
         COUNT(*) AS tickets
  FROM mart.ticket_facts
  GROUP BY 1, 2
)
SELECT reason,
       ROUND(AVG(tickets) FILTER (WHERE EXTRACT(MONTH FROM month) IN (9, 10, 11)), 1) AS avg_in_season,
       ROUND(AVG(tickets) FILTER (WHERE EXTRACT(MONTH FROM month) NOT IN (9, 10, 11)), 1) AS avg_off_season,
       ROUND(AVG(tickets) FILTER (WHERE EXTRACT(MONTH FROM month) IN (9, 10, 11))
           / NULLIF(AVG(tickets) FILTER (WHERE EXTRACT(MONTH FROM month) NOT IN (9, 10, 11)), 0), 2) AS season_ratio
FROM monthly
GROUP BY reason
ORDER BY season_ratio DESC;
