# Analysis queries

Standalone queries to run in `psql` after the pipeline has loaded the database. Each file starts with the business question it answers.

| File | Question | SQL used |
|------|----------|----------|
| `01_peak_months_by_reason.sql` | Which reasons spike in the planting season (Sep-Nov)? | CTE, `AVG`, `FILTER`, conditional aggregation |
| `02_worst_branches_sla.sql` | Which branches miss the resolution SLA most, with enough volume to matter? | view from `mart`, `HAVING`-style volume filter |
| `03_top_reopen_products.sql` | Which products generate the most reopened tickets? | JOIN, `GROUP BY`, ratios |
| `04_orders_without_tickets.sql` | What share of orders per branch never needed support? | `NOT EXISTS` (a LEFT JOIN would double-count orders with several tickets) |

```bash
docker compose exec -T db psql -U analytics -d analytics < sql/queries/02_worst_branches_sla.sql
```
