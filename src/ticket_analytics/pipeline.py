"""End-to-end run: generate -> load raw -> clean -> load staging -> build marts -> checks -> analysis -> outputs.

    python -m ticket_analytics.pipeline [--tickets 4500]
"""
import argparse
import json

import pandas as pd

from . import config
from .clean import clean_tickets
from .db import get_engine, load_raw, load_staging, query, run_sql_file
from .excel_export import export_workbook
from .generate_data import generate
from .model import train_and_evaluate
from .quality import run_checks
from .reading import write_reading
from .stats import compare_two_groups, describe_hours


def build_database(engine, data: dict) -> dict:
    """Schema -> raw -> cleaned staging -> marts. Returns the cleaning stats."""
    run_sql_file(engine, "01_schema.sql")
    load_raw(engine, data["tickets_raw"])
    tickets, stats = clean_tickets(data["tickets_raw"], set(data["orders"]["order_id"]))
    load_staging(engine, data["branches"], data["products"], data["orders"], tickets)
    run_sql_file(engine, "02_marts.sql")
    return stats


def run(n_tickets: int = 4500, n_orders: int = 3000) -> dict:
    engine = get_engine()
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    data = generate(n_orders=n_orders, n_tickets=n_tickets)
    data["tickets_raw"].to_csv(config.DATA_DIR / "tickets_raw.csv", index=False)
    clean_stats = build_database(engine, data)

    checks = run_checks(engine)
    checks.to_csv(config.OUTPUT_DIR / "quality_checks.csv", index=False)

    facts = query(engine, "SELECT * FROM mart.ticket_facts")
    monthly = query(engine, "SELECT * FROM mart.kpi_monthly ORDER BY month")
    by_reason = query(engine, "SELECT * FROM mart.kpi_by_reason ORDER BY tickets DESC")
    by_branch = query(engine, "SELECT * FROM mart.kpi_by_branch ORDER BY branch")

    describe = describe_hours(facts)
    describe.to_csv(config.OUTPUT_DIR / "resolution_time_by_priority.csv", index=False)
    comparison = compare_two_groups(facts, "channel", "whatsapp", "email")
    model_result = train_and_evaluate(facts)

    (config.OUTPUT_DIR / "reading.md").write_text(write_reading(facts, monthly, by_reason, by_branch), encoding="utf-8")
    export_workbook(config.OUTPUT_DIR / "ticket_kpis.xlsx", monthly, by_reason, by_branch,
                    clean_stats, staging_rows=len(facts))
    summary = {"cleaning": clean_stats, "checks_passed": bool(checks["passed"].all()),
               "channel_comparison": comparison, "model": model_result}
    (config.OUTPUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(checks.to_string(index=False))
    if not checks["passed"].all():
        raise SystemExit("Data quality checks failed")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tickets", type=int, default=4500)
    parser.add_argument("--orders", type=int, default=3000)
    args = parser.parse_args()
    run(args.tickets, args.orders)
