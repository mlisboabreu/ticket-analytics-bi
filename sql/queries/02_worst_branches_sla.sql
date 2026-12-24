-- Question: which branches miss the resolution SLA most, with enough volume to matter?
SELECT branch, state, tickets, resolution_sla_pct
FROM mart.kpi_by_branch
WHERE tickets >= 100
ORDER BY resolution_sla_pct ASC
LIMIT 5;
