"""Data quality checks, written as SQL so anyone can read them. Run by the pipeline and by pytest."""
import pandas as pd

from .clean import ACCEPTED_REASONS
from .db import query

ACCEPTED_SQL = ", ".join(f"'{r}'" for r in ACCEPTED_REASONS)

# name -> SQL that returns the number of offending rows (0 = pass).
CHECKS = {
    "ticket_id is unique": "SELECT COUNT(*) - COUNT(DISTINCT ticket_id) FROM staging.tickets",
    "reason is never null": "SELECT COUNT(*) FROM staging.tickets WHERE reason IS NULL",
    "reason is in the accepted list": f"SELECT COUNT(*) FROM staging.tickets WHERE reason NOT IN ({ACCEPTED_SQL})",
    "every ticket has a known order": (
        "SELECT COUNT(*) FROM staging.tickets t LEFT JOIN staging.orders o ON o.order_id = t.order_id "
        "WHERE o.order_id IS NULL"),
    "no timestamp before creation": (
        "SELECT COUNT(*) FROM staging.tickets WHERE resolved_at < created_at OR first_response_at < created_at"),
    "open tickets have no resolution date": (
        "SELECT COUNT(*) FROM staging.tickets WHERE status = 'open' AND resolved_at IS NOT NULL"),
    "fact view keeps every ticket": (
        "SELECT (SELECT COUNT(*) FROM staging.tickets) - (SELECT COUNT(*) FROM mart.ticket_facts)"),
    "monthly KPI tickets add up to staging": (
        "SELECT ABS((SELECT SUM(tickets) FROM mart.kpi_monthly) - (SELECT COUNT(*) FROM staging.tickets))"),
    "reason shares add up to 100%": "SELECT CASE WHEN ABS(SUM(share_pct) - 100) <= 0.5 THEN 0 ELSE 1 END FROM mart.kpi_by_reason",
    "SLA percentages are between 0 and 100": (
        "SELECT COUNT(*) FROM mart.kpi_monthly WHERE first_response_sla_pct NOT BETWEEN 0 AND 100 "
        "OR resolution_sla_pct NOT BETWEEN 0 AND 100"),
}


def run_checks(engine) -> pd.DataFrame:
    rows = []
    for name, sql in CHECKS.items():
        bad = int(query(engine, sql).iloc[0, 0] or 0)
        rows.append({"check": name, "offending_rows": bad, "passed": bad == 0})
    return pd.DataFrame(rows)
