from pathlib import Path

from streamlit.testing.v1 import AppTest

from ticket_analytics.db import query

DASHBOARD = Path(__file__).resolve().parents[1] / "src" / "ticket_analytics" / "dashboard.py"


def test_dashboard_renders_metrics_and_filters(engine, big_db):
    at = AppTest.from_file(str(DASHBOARD), default_timeout=60).run()
    assert not at.exception
    labels = [m.label for m in at.metric]
    assert labels == ["Tickets", "First response in SLA", "Resolved in SLA", "Reopen rate", "Median resolution (h)"]
    total = int(query(engine, "SELECT COUNT(*) FROM mart.ticket_facts").iloc[0, 0])
    assert at.metric[0].value == f"{total:,}"

    at.sidebar.multiselect[2].select("high").run()  # filter by priority
    high = int(query(engine, "SELECT COUNT(*) FROM mart.ticket_facts WHERE priority = 'high'").iloc[0, 0])
    assert at.metric[0].value == f"{high:,}"
