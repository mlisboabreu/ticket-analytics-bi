from ticket_analytics.db import query
from ticket_analytics.quality import run_checks


def test_all_quality_checks_pass_on_cleaned_data(engine, big_db):
    result = run_checks(engine)
    assert len(result) >= 10
    failed = result[~result["passed"]]
    assert failed.empty, failed.to_string()


def test_checks_detect_a_broken_row(engine, big_db):
    # Bypass the cleaner on purpose: NULL out a reason and the check must fail.
    from sqlalchemy import text
    with engine.begin() as c:
        c.execute(text("ALTER TABLE staging.tickets ALTER COLUMN reason DROP NOT NULL"))
        c.execute(text("UPDATE staging.tickets SET reason = NULL WHERE ticket_id = (SELECT MIN(ticket_id) FROM staging.tickets)"))
    result = run_checks(engine).set_index("check")
    assert not result.loc["reason is never null", "passed"]
    assert result.loc["reason is never null", "offending_rows"] == 1


def test_reconciliation_raw_to_staging(engine, big_db):
    s = big_db["stats"]
    raw_rows = int(query(engine, "SELECT COUNT(*) FROM raw.tickets").iloc[0, 0])
    staging_rows = int(query(engine, "SELECT COUNT(*) FROM staging.tickets").iloc[0, 0])
    assert raw_rows == s["raw_rows"]
    assert raw_rows - s["duplicates_removed"] - s["orphans_removed"] == staging_rows
