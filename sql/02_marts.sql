-- MART: one wide fact view plus the indicator views the dashboard reads.
-- Every indicator is defined in docs/indicators.md.

CREATE VIEW mart.ticket_facts AS
WITH base AS (
  SELECT
    t.ticket_id, t.order_id, t.reason, t.priority, t.channel, t.created_at, t.status,
    t.reopened_count, t.quality_flags,
    o.branch_id, b.name AS branch, b.state,
    o.product_id, p.name AS product, p.category AS product_category,
    EXTRACT(EPOCH FROM (t.first_response_at - t.created_at)) / 3600.0 AS first_response_hours,
    EXTRACT(EPOCH FROM (t.resolved_at - t.created_at)) / 3600.0       AS resolution_hours,
    s.first_response_target_h, s.resolution_target_h
  FROM staging.tickets t
  JOIN staging.orders o      ON o.order_id = t.order_id
  JOIN staging.branches b    ON b.branch_id = o.branch_id
  JOIN staging.products p    ON p.product_id = o.product_id
  JOIN staging.sla_targets s ON s.priority = t.priority
)
SELECT *,
  -- NULL (not FALSE) when the event has not happened or was not recorded.
  first_response_hours <= first_response_target_h AS first_response_met,
  resolution_hours <= resolution_target_h         AS resolution_met,
  reopened_count > 0                              AS reopened
FROM base;

CREATE VIEW mart.kpi_monthly AS
WITH m AS (
  SELECT
    date_trunc('month', created_at)::date AS month,
    COUNT(*) AS tickets,
    ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY first_response_hours))::numeric, 2) AS median_first_response_h,
    ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY resolution_hours))::numeric, 2)     AS median_resolution_h,
    ROUND(AVG(first_response_met::int) * 100, 1) AS first_response_sla_pct,
    ROUND(AVG(resolution_met::int) * 100, 1)     AS resolution_sla_pct,
    ROUND(AVG(reopened::int) * 100, 1)           AS reopen_rate_pct
  FROM mart.ticket_facts
  GROUP BY 1
)
SELECT m.*, tickets - LAG(tickets) OVER (ORDER BY month) AS change_vs_prev_month
FROM m;

CREATE VIEW mart.kpi_by_reason AS
SELECT
  reason,
  COUNT(*) AS tickets,
  ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS share_pct,
  ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY resolution_hours))::numeric, 2) AS median_resolution_h,
  ROUND(AVG(resolution_met::int) * 100, 1) AS resolution_sla_pct,
  ROUND(AVG(reopened::int) * 100, 1)       AS reopen_rate_pct
FROM mart.ticket_facts
GROUP BY reason;

CREATE VIEW mart.kpi_by_branch AS
SELECT
  branch, state,
  COUNT(*) AS tickets,
  ROUND((percentile_cont(0.5) WITHIN GROUP (ORDER BY first_response_hours))::numeric, 2) AS median_first_response_h,
  ROUND(AVG(first_response_met::int) * 100, 1) AS first_response_sla_pct,
  ROUND(AVG(resolution_met::int) * 100, 1)     AS resolution_sla_pct
FROM mart.ticket_facts
GROUP BY branch, state;

CREATE VIEW mart.kpi_by_product_category AS
SELECT
  product_category,
  COUNT(*) AS tickets,
  ROUND(AVG(resolution_met::int) * 100, 1) AS resolution_sla_pct,
  ROUND(AVG(reopened::int) * 100, 1)       AS reopen_rate_pct
FROM mart.ticket_facts
GROUP BY product_category;
