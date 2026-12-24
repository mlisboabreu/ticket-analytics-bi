"""Turns the indicator tables into a written reading (every number comes from the data)."""
import pandas as pd


def _pct(x: float) -> str:
    return f"{x:.1f}%"


def write_reading(facts: pd.DataFrame, monthly: pd.DataFrame, by_reason: pd.DataFrame,
                  by_branch: pd.DataFrame) -> str:
    total = len(facts)
    avg_month = monthly["tickets"].mean()
    peak = monthly.loc[monthly["tickets"].idxmax()]
    peak_above = (peak["tickets"] / avg_month - 1) * 100
    season = monthly[pd.to_datetime(monthly["month"]).dt.month.isin([9, 10, 11])]["tickets"].sum()

    fr_sla = facts["first_response_met"].dropna().astype(bool).mean() * 100
    res_sla = facts["resolution_met"].dropna().astype(bool).mean() * 100
    reopen = facts["reopened"].astype(bool).mean() * 100

    top = by_reason.sort_values("tickets", ascending=False).iloc[0]
    slowest = by_reason.sort_values("median_resolution_h", ascending=False).iloc[0]
    most_reopened = by_reason.sort_values("reopen_rate_pct", ascending=False).iloc[0]
    big = by_branch[by_branch["tickets"] >= 100]
    worst = big.sort_values("resolution_sla_pct").iloc[0]
    best = big.sort_values("resolution_sla_pct").iloc[-1]

    lines = [
        "# Written reading of the indicators",
        "",
        f"*Based on {total} cleaned tickets from synthetic data. Numbers come straight from the `mart` views.*",
        "",
        f"1. **Volume and seasonality.** The busiest month was {pd.to_datetime(peak['month']):%B} with "
        f"{int(peak['tickets'])} tickets, {peak_above:.0f}% above the monthly average ({avg_month:.0f}). "
        f"September to November (planting season) hold {_pct(season / total * 100)} of all tickets.",
        f"2. **Service levels.** {_pct(fr_sla)} of tickets got a first response inside the SLA and "
        f"{_pct(res_sla)} were resolved inside the SLA. {_pct(reopen)} of tickets were reopened at least once.",
        f"3. **Reasons.** The most common reason is \"{top['reason']}\" ({_pct(top['share_pct'])} of tickets). "
        f"The slowest to resolve is \"{slowest['reason']}\" (median {slowest['median_resolution_h']:.1f} h) "
        f"and the most reopened is \"{most_reopened['reason']}\" ({_pct(most_reopened['reopen_rate_pct'])}).",
        f"4. **Branches** (with at least 100 tickets). Best resolution SLA: {best['branch']} "
        f"({_pct(best['resolution_sla_pct'])}). Worst: {worst['branch']} ({_pct(worst['resolution_sla_pct'])}).",
        "",
        "**Caution.** Medians are used for times because the distributions are skewed. "
        "Open tickets and tickets with a missing timestamp are left out of the SLA percentages "
        "(see `docs/data_quality.md`).",
    ]
    return "\n".join(lines) + "\n"
