-- Question: what share of orders per branch never needed support?
-- NOT EXISTS keeps one row per order even when an order has several tickets.
SELECT b.name AS branch,
       COUNT(*) AS orders,
       COUNT(*) FILTER (
         WHERE NOT EXISTS (SELECT 1 FROM staging.tickets t WHERE t.order_id = o.order_id)
       ) AS orders_without_ticket,
       ROUND(100.0 * COUNT(*) FILTER (
         WHERE NOT EXISTS (SELECT 1 FROM staging.tickets t WHERE t.order_id = o.order_id)
       ) / COUNT(*), 1) AS pct_without_ticket
FROM staging.orders o
JOIN staging.branches b ON b.branch_id = o.branch_id
GROUP BY b.name
ORDER BY pct_without_ticket;
