"""Excel workbook for people who work in spreadsheets: KPI sheets plus a reconciliation sheet with formulas."""
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def export_workbook(path: Path, monthly: pd.DataFrame, by_reason: pd.DataFrame, by_branch: pd.DataFrame,
                    stats: dict, staging_rows: int) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        monthly.assign(month=pd.to_datetime(monthly["month"]).dt.strftime("%Y-%m")).to_excel(
            xw, sheet_name="KPI monthly", index=False)
        by_reason.to_excel(xw, sheet_name="By reason", index=False)
        by_branch.to_excel(xw, sheet_name="By branch", index=False)

        ws = xw.book.create_sheet("Reconciliation")
        n_months = len(monthly)
        rows = [
            ("Item", "Value", "Source"),
            ("Raw rows received", stats["raw_rows"], "raw.tickets"),
            ("Duplicates removed", stats["duplicates_removed"], "cleaning rule 1"),
            ("Unknown-order tickets removed", stats["orphans_removed"], "cleaning rule 3"),
            ("Expected clean rows", "=B2-B3-B4", "formula"),
            ("Rows in staging.tickets", staging_rows, "database count"),
            ("Difference", "=B5-B6", "formula (must be 0)"),
            ("Tickets summed from 'KPI monthly'", f"=SUM('KPI monthly'!B2:B{n_months + 1})", "formula"),
            ("Difference vs staging", "=B8-B6", "formula (must be 0)"),
            ("Result", '=IF(AND(B7=0,B9=0),"OK","CHECK")', "formula"),
        ]
        for r in rows:
            ws.append(r)
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="DDEBF7")
        ws.column_dimensions["A"].width = 38
        ws.column_dimensions["C"].width = 24

        for sheet in xw.book.worksheets:
            for i, col in enumerate(sheet.columns, start=1):
                width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                if sheet.title != "Reconciliation":
                    sheet.column_dimensions[get_column_letter(i)].width = min(max(width + 2, 10), 40)
            sheet.freeze_panes = "A2"
    return path
