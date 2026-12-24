"""Cleaning rules for the raw tickets export. Each rule is documented in docs/data_quality.md."""
import pandas as pd

from .reasons import CANONICAL_REASONS, REASON_LOOKUP, normalize_text

MISSING_REASON = "Não informado"
OTHER_REASON = "Outros"
ACCEPTED_REASONS = CANONICAL_REASONS + [MISSING_REASON, OTHER_REASON]


def map_reason(value) -> tuple[str, str]:
    """Return (canonical reason, flag). Flag is '' when the value was mapped cleanly."""
    if value is None or (isinstance(value, float) and pd.isna(value)) or not str(value).strip():
        return MISSING_REASON, "reason_missing"
    canonical = REASON_LOOKUP.get(normalize_text(str(value)))
    if canonical is None:
        return OTHER_REASON, "reason_unmapped"
    return canonical, ""


def clean_tickets(raw: pd.DataFrame, valid_order_ids: set[int] | None = None) -> tuple[pd.DataFrame, dict]:
    """Clean the raw (all-text) tickets. Returns the staging frame and counts of what was changed."""
    stats = {"raw_rows": len(raw)}
    df = raw.copy()

    # Rule 1: the same ticket exported twice -> keep the first row per ticket_id.
    df = df.drop_duplicates(subset="ticket_id", keep="first").copy()
    stats["duplicates_removed"] = stats["raw_rows"] - len(df)

    # Rule 2: types. Unparseable values become NaT/NaN instead of crashing the load.
    for col in ["ticket_id", "order_id"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["ticket_id", "order_id"]).copy()
    df["ticket_id"] = df["ticket_id"].astype(int)
    df["order_id"] = df["order_id"].astype(int)
    df["reopened_count"] = pd.to_numeric(df["reopened_count"], errors="coerce").fillna(0).astype(int).clip(lower=0)
    for col in ["created_at", "first_response_at", "resolved_at"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    df = df.dropna(subset=["created_at"]).copy()

    # Rule 3: tickets pointing to unknown orders cannot be joined -> drop and count them.
    stats["orphans_removed"] = 0
    if valid_order_ids is not None:
        keep = df["order_id"].isin(valid_order_ids)
        stats["orphans_removed"] = int((~keep).sum())
        df = df[keep].copy()

    # Rule 4: standardise categorical text.
    df["priority"] = df["priority"].astype(str).str.strip().str.lower()
    df["channel"] = df["channel"].astype(str).str.strip().str.lower()
    df["status"] = df["status"].astype(str).str.strip().str.lower()

    # Rule 5: reasons -> canonical list, with flags for missing/unmapped.
    mapped = df["reason"].map(map_reason)
    df["reason"] = mapped.map(lambda m: m[0])
    flags = mapped.map(lambda m: [m[1]] if m[1] else [])

    # Rule 6: impossible timestamps (before creation) are blanked, not guessed.
    for col in ["first_response_at", "resolved_at"]:
        bad = df[col].notna() & (df[col] < df["created_at"])
        df.loc[bad, col] = pd.NaT
        flags = flags.where(~bad, flags.map(lambda f, c=col: f + [f"{c}_before_created"]))

    # Rule 7: a missing first response is kept as NULL (excluded from SLA), but flagged.
    miss_fr = df["first_response_at"].isna() & ~flags.map(lambda f: any("first_response_at" in x for x in f))
    flags = flags.where(~miss_fr, flags.map(lambda f: f + ["first_response_missing"]))

    # Rule 8: open tickets cannot have a resolution date.
    df.loc[df["status"] == "open", "resolved_at"] = pd.NaT

    df["quality_flags"] = flags.map(",".join)
    for f in ["reason_missing", "reason_unmapped", "first_response_missing"]:
        stats[f] = int(df["quality_flags"].str.contains(f).sum())
    stats["timestamps_blanked"] = int(df["quality_flags"].str.contains("_before_created").sum())
    stats["clean_rows"] = len(df)

    cols = ["ticket_id", "order_id", "reason", "priority", "channel", "created_at",
            "first_response_at", "resolved_at", "reopened_count", "status", "quality_flags"]
    return df[cols].sort_values("ticket_id").reset_index(drop=True), stats
