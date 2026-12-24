import pandas as pd

from ticket_analytics.clean import MISSING_REASON, OTHER_REASON, clean_tickets, map_reason
from ticket_analytics.reasons import normalize_text


def raw_row(**kw):
    base = dict(ticket_id="1", order_id="10", reason="Atraso na entrega", priority="high", channel="chat",
                created_at="2025-03-01 10:00:00", first_response_at="2025-03-01 10:30:00",
                resolved_at="2025-03-01 20:00:00", reopened_count="0", status="resolved")
    base.update(kw)
    return base


def clean(*rows, orders=None):
    return clean_tickets(pd.DataFrame(rows), orders)


def test_normalize_text_strips_accents_case_and_spaces():
    assert normalize_text("  DÚVIDA   Técnica ") == "duvida tecnica"


def test_reason_variants_map_to_one_canonical_value():
    for variant in ["Atraso na entrega", "ATRASO ENTREGA", "  entrega atrasada ", "atrasou a entrega"]:
        assert map_reason(variant) == ("Atraso na entrega", "")
    assert map_reason("Duvida Tecnica")[0] == "Dúvida técnica"


def test_missing_and_unknown_reasons_are_flagged_not_dropped():
    assert map_reason(None) == (MISSING_REASON, "reason_missing")
    assert map_reason("   ") == (MISSING_REASON, "reason_missing")
    assert map_reason("xyz??") == (OTHER_REASON, "reason_unmapped")


def test_duplicates_removed_keeping_first_and_counted():
    df, stats = clean(raw_row(), raw_row(), raw_row(ticket_id="2"))
    assert len(df) == 2
    assert stats["duplicates_removed"] == 1 and stats["raw_rows"] == 3


def test_resolved_before_created_is_blanked_and_flagged():
    df, stats = clean(raw_row(resolved_at="2025-03-01 07:00:00"))
    assert pd.isna(df.loc[0, "resolved_at"])
    assert "resolved_at_before_created" in df.loc[0, "quality_flags"]
    assert stats["timestamps_blanked"] == 1


def test_missing_first_response_is_kept_as_null_and_flagged():
    df, stats = clean(raw_row(first_response_at=None))
    assert pd.isna(df.loc[0, "first_response_at"])
    assert "first_response_missing" in df.loc[0, "quality_flags"]
    assert stats["first_response_missing"] == 1


def test_orphan_tickets_are_removed_when_order_is_unknown():
    df, stats = clean(raw_row(order_id="10"), raw_row(ticket_id="2", order_id="999"), orders={10})
    assert list(df["ticket_id"]) == [1]
    assert stats["orphans_removed"] == 1


def test_open_ticket_never_keeps_a_resolution_date():
    df, _ = clean(raw_row(status="open"))
    assert pd.isna(df.loc[0, "resolved_at"])


def test_categorical_text_is_standardised_and_bad_numbers_survive():
    df, _ = clean(raw_row(priority=" HIGH ", channel="WhatsApp", reopened_count="abc"))
    assert df.loc[0, "priority"] == "high" and df.loc[0, "channel"] == "whatsapp"
    assert df.loc[0, "reopened_count"] == 0
