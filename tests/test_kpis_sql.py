"""Checks the SQL indicators against numbers calculated by hand on a 4-ticket dataset."""
import pandas as pd
import pytest

from ticket_analytics.db import load_staging, query, run_sql_file

TS = pd.Timestamp


@pytest.fixture(scope="module")
def tiny(engine):
    run_sql_file(engine, "01_schema.sql")
    branches = pd.DataFrame([(1, "Filial A", "SP")], columns=["branch_id", "name", "state"])
    products = pd.DataFrame([(1, "Semente X", "Sementes")], columns=["product_id", "name", "category"])
    orders = pd.DataFrame({"order_id": [1, 2, 3], "branch_id": 1, "product_id": 1,
                           "order_date": pd.to_datetime(["2025-01-01"] * 3), "amount": [100.0, 200.0, 300.0]})
    cols = ["ticket_id", "order_id", "reason", "priority", "channel", "created_at", "first_response_at",
            "resolved_at", "reopened_count", "status", "quality_flags"]
    rows = [
        # high: first-response target 1h, resolution 24h
        (1, 1, "Atraso na entrega", "high", "chat", TS("2025-01-10 08:00"), TS("2025-01-10 08:30"), TS("2025-01-10 18:00"), 0, "resolved", ""),
        (2, 2, "Atraso na entrega", "high", "chat", TS("2025-01-11 09:00"), TS("2025-01-11 11:00"), TS("2025-01-12 15:00"), 1, "resolved", ""),
        # medium: 4h / 72h
        (3, 3, "Dúvida técnica", "medium", "email", TS("2025-01-12 10:00"), TS("2025-01-12 13:00"), TS("2025-01-15 18:00"), 0, "resolved", ""),
        # open ticket in February: nothing happened yet
        (4, 3, "Dúvida técnica", "low", "phone", TS("2025-02-01 10:00"), pd.NaT, pd.NaT, 0, "open", ""),
    ]
    load_staging(engine, branches, products, orders, pd.DataFrame(rows, columns=cols))
    run_sql_file(engine, "02_marts.sql")


def test_fact_view_computes_hours_and_sla_flags(engine, tiny):
    f = query(engine, "SELECT * FROM mart.ticket_facts ORDER BY ticket_id")
    assert list(f["first_response_hours"].round(2).iloc[:3]) == [0.5, 2.0, 3.0]
    assert list(f["resolution_hours"].round(1).iloc[:3]) == [10.0, 30.0, 80.0]
    assert list(f["first_response_met"].iloc[:3]) == [True, False, True]
    assert list(f["resolution_met"].iloc[:3]) == [True, False, False]
    # the open ticket has NULL flags, not FALSE
    assert pd.isna(f.loc[3, "resolution_met"]) and pd.isna(f.loc[3, "first_response_met"])
    assert f.loc[0, "branch"] == "Filial A" and f.loc[0, "product_category"] == "Sementes"


def test_monthly_kpis_match_hand_calculation(engine, tiny):
    m = query(engine, "SELECT * FROM mart.kpi_monthly ORDER BY month").set_index("month")
    jan, feb = m.iloc[0], m.iloc[1]
    assert jan["tickets"] == 3
    assert float(jan["median_first_response_h"]) == 2.0
    assert float(jan["median_resolution_h"]) == 30.0
    assert float(jan["first_response_sla_pct"]) == 66.7
    assert float(jan["resolution_sla_pct"]) == 33.3
    assert float(jan["reopen_rate_pct"]) == 33.3
    assert feb["tickets"] == 1 and feb["change_vs_prev_month"] == -2
    assert pd.isna(feb["first_response_sla_pct"])  # nothing measurable yet


def test_reason_kpis_match_hand_calculation(engine, tiny):
    r = query(engine, "SELECT * FROM mart.kpi_by_reason").set_index("reason")
    assert r.loc["Atraso na entrega", "tickets"] == 2
    assert float(r.loc["Atraso na entrega", "share_pct"]) == 50.0
    assert float(r.loc["Atraso na entrega", "median_resolution_h"]) == 20.0  # median of 10 and 30
    assert float(r.loc["Atraso na entrega", "reopen_rate_pct"]) == 50.0
    assert float(r.loc["Dúvida técnica", "median_resolution_h"]) == 80.0   # the open ticket is ignored
    assert float(r.loc["Dúvida técnica", "resolution_sla_pct"]) == 0.0


def test_database_rejects_invalid_rows(engine, tiny):
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError):  # resolved before created
        with engine.begin() as c:
            c.execute(text("INSERT INTO staging.tickets (ticket_id, order_id, reason, priority, channel, created_at, resolved_at, status) "
                           "VALUES (99, 1, 'x', 'high', 'chat', '2025-01-02', '2025-01-01', 'resolved')"))
    with pytest.raises(IntegrityError):  # unknown order
        with engine.begin() as c:
            c.execute(text("INSERT INTO staging.tickets (ticket_id, order_id, reason, priority, channel, created_at, status) "
                           "VALUES (98, 777, 'x', 'high', 'chat', '2025-01-02', 'open')"))
