import pandas as pd
from openpyxl import load_workbook

from ticket_analytics.db import query
from ticket_analytics.excel_export import export_workbook
from ticket_analytics.reading import write_reading


def frames(engine):
    return (query(engine, "SELECT * FROM mart.ticket_facts"),
            query(engine, "SELECT * FROM mart.kpi_monthly ORDER BY month"),
            query(engine, "SELECT * FROM mart.kpi_by_reason"),
            query(engine, "SELECT * FROM mart.kpi_by_branch"))


def test_excel_has_sheets_and_reconciliation_formulas(engine, big_db, tmp_path):
    facts, monthly, by_reason, by_branch = frames(engine)
    path = export_workbook(tmp_path / "k.xlsx", monthly, by_reason, by_branch, big_db["stats"], len(facts))
    wb = load_workbook(path)
    assert wb.sheetnames == ["KPI monthly", "By reason", "By branch", "Reconciliation"]
    rec = wb["Reconciliation"]
    assert rec["B2"].value == big_db["stats"]["raw_rows"]
    assert rec["B5"].value == "=B2-B3-B4"
    assert rec["B8"].value == f"=SUM('KPI monthly'!B2:B{len(monthly) + 1})"
    assert wb["KPI monthly"].max_row == len(monthly) + 1


def test_written_reading_quotes_real_numbers(engine, big_db):
    facts, monthly, by_reason, by_branch = frames(engine)
    text = write_reading(facts, monthly, by_reason, by_branch)
    busiest = monthly.loc[monthly["tickets"].idxmax()]
    assert str(int(busiest["tickets"])) in text
    assert f"{len(facts)} cleaned tickets" in text
    assert by_reason.sort_values("tickets").iloc[-1]["reason"] in text
