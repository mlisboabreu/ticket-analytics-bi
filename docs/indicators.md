# Indicator definitions

All indicators are computed in SQL, in the `mart` views (`sql/02_marts.sql`). Times are in hours, calendar time (no business-hours calendar).

| Indicator | Definition | Notes |
|-----------|------------|-------|
| Tickets | Number of cleaned tickets, by creation month / reason / branch / product category | Duplicates already removed |
| First response time | `first_response_at - created_at` | Reported as **median** (times are skewed) |
| Resolution time | `resolved_at - created_at` | Median, plus mean/std/CV/p90 per priority in `output/resolution_time_by_priority.csv` |
| First response in SLA % | Share of tickets with first response time <= target for the ticket's priority | Tickets without a first response are **excluded** (not counted as misses) |
| Resolved in SLA % | Share of resolved tickets with resolution time <= target | Open tickets and tickets with a blanked timestamp are excluded |
| Reopen rate % | Share of tickets with `reopened_count > 0` | All tickets |
| Share % (by reason) | Tickets of the reason / all tickets | Adds up to 100 |
| Change vs previous month | `tickets(month) - tickets(previous month)` | `LAG()` window function |

## SLA targets

| Priority | First response | Resolution |
|----------|---------------:|-----------:|
| high | 1 h | 24 h |
| medium | 4 h | 72 h |
| low | 8 h | 120 h |

Stored in `staging.sla_targets`, so changing a target is a one-row update.

## Reading the numbers

- The last month in the series (January 2026) is **partial**: it only holds tickets opened up to 20 days after December orders. The drop at the end of the chart is a data-window effect, not a trend.
- SLA percentages ignore tickets where the event was not recorded. This keeps missing data from looking like bad service, but it also means those tickets are invisible in the SLA numbers. The count of such tickets is in `quality_flags`.
- The data is synthetic. Seasonality (Sep-Nov) is built into the order dates, so every reason rises in season; the numbers show the pipeline works, not real agribusiness behaviour.
