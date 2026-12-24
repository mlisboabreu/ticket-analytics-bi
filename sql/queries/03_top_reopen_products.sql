-- Question: which products generate the most reopened tickets?
SELECT product, product_category,
       COUNT(*) AS tickets,
       SUM(reopened::int) AS reopened_tickets,
       ROUND(AVG(reopened::int) * 100, 1) AS reopen_rate_pct
FROM mart.ticket_facts
GROUP BY product, product_category
HAVING COUNT(*) >= 50
ORDER BY reopen_rate_pct DESC
LIMIT 5;
