import pandas as pd

from ticket_analytics.db import query
from ticket_analytics.model import train_and_evaluate
from ticket_analytics.stats import compare_two_groups, describe_hours


def test_describe_hours_is_consistent():
    facts = pd.DataFrame({"priority": ["a", "a", "a", "b"], "resolution_hours": [1.0, 2.0, 3.0, None]})
    d = describe_hours(facts).set_index("priority")
    assert d.loc["a", "count"] == 3 and d.loc["a", "mean"] == 2.0 and d.loc["a", "median"] == 2.0
    assert "b" not in d.index  # all-null group is dropped


def test_group_comparison_detects_a_clear_difference():
    facts = pd.DataFrame({"channel": ["x"] * 30 + ["y"] * 30, "first_response_hours": list(range(30)) + list(range(100, 130))})
    r = compare_two_groups(facts, "channel", "x", "y")
    assert r["significant_at_5pct"] and r["median_a"] < r["median_b"]


def test_model_beats_the_majority_baseline(engine, big_db):
    facts = query(engine, "SELECT * FROM mart.ticket_facts")
    res = train_and_evaluate(facts)
    assert res["train_rows"] + res["test_rows"] == facts["resolution_met"].notna().sum()
    assert res["model"]["roc_auc"] > 0.65
    assert res["model"]["recall"] > res["baseline_most_frequent"]["recall"]
    assert len(res["top_drivers"]) == 5
