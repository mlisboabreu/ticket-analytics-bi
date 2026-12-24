"""Descriptive statistics and one group comparison, on the fact view."""
import pandas as pd
from scipy import stats as sps


def describe_hours(facts: pd.DataFrame, column: str = "resolution_hours", by: str = "priority") -> pd.DataFrame:
    """Count, mean, median, std, coefficient of variation and p90 per group."""
    g = facts.dropna(subset=[column]).groupby(by)[column]
    out = g.agg(count="count", mean="mean", median="median", std="std").round(2)
    out["cv_pct"] = (out["std"] / out["mean"] * 100).round(1)
    out["p90"] = g.quantile(0.9).round(2)
    return out.reset_index()


def compare_two_groups(facts: pd.DataFrame, group_col: str, a: str, b: str,
                       value_col: str = "first_response_hours") -> dict:
    """Mann-Whitney U test (no normality assumption): is `a` different from `b`?"""
    x = facts.loc[facts[group_col] == a, value_col].dropna()
    y = facts.loc[facts[group_col] == b, value_col].dropna()
    res = sps.mannwhitneyu(x, y, alternative="two-sided")
    return {
        "group_a": a, "group_b": b, "value": value_col,
        "median_a": round(float(x.median()), 2), "median_b": round(float(y.median()), 2),
        "n_a": int(len(x)), "n_b": int(len(y)),
        "p_value": float(res.pvalue), "significant_at_5pct": bool(res.pvalue < 0.05),
    }
