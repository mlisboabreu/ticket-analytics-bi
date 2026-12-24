"""Streamlit dashboard over the mart views.  Run: streamlit run src/ticket_analytics/dashboard.py"""
import pandas as pd
import streamlit as st

from ticket_analytics.db import get_engine, query

st.set_page_config(page_title="Support ticket indicators", layout="wide")
st.title("Support ticket indicators")
st.caption("Synthetic agribusiness customer-service data. Definitions: docs/indicators.md")


@st.cache_data(ttl=60)
def load_facts() -> pd.DataFrame:
    return query(get_engine(), "SELECT * FROM mart.ticket_facts")


facts = load_facts()
if facts.empty:
    st.warning("No data yet. Run the pipeline first (see README).")
    st.stop()

with st.sidebar:
    st.header("Filters")
    branches = st.multiselect("Branch", sorted(facts["branch"].unique()))
    categories = st.multiselect("Product category", sorted(facts["product_category"].unique()))
    priorities = st.multiselect("Priority", ["high", "medium", "low"])

view = facts
if branches:
    view = view[view["branch"].isin(branches)]
if categories:
    view = view[view["product_category"].isin(categories)]
if priorities:
    view = view[view["priority"].isin(priorities)]

if view.empty:
    st.info("No tickets match these filters.")
    st.stop()


def pct(series: pd.Series) -> str:
    s = series.dropna()
    return f"{s.astype(bool).mean() * 100:.1f}%" if len(s) else "n/a"


c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Tickets", f"{len(view):,}")
c2.metric("First response in SLA", pct(view["first_response_met"]))
c3.metric("Resolved in SLA", pct(view["resolution_met"]))
c4.metric("Reopen rate", pct(view["reopened"]))
c5.metric("Median resolution (h)", f"{view['resolution_hours'].median():.1f}")

view = view.assign(month=pd.to_datetime(view["created_at"]).dt.to_period("M").dt.to_timestamp())

left, right = st.columns(2)
with left:
    st.subheader("Tickets per month (planting season Sep-Nov)")
    st.line_chart(view.groupby("month").size().rename("tickets"))
with right:
    st.subheader("Resolved-in-SLA % by reason")
    by_reason = view.groupby("reason")["resolution_met"].apply(
        lambda s: s.dropna().astype(bool).mean() * 100).rename("resolution SLA %")
    st.bar_chart(by_reason)

st.subheader("By reason")
table = view.groupby("reason").agg(
    tickets=("ticket_id", "count"),
    median_resolution_h=("resolution_hours", "median"),
    reopen_rate_pct=("reopened", lambda s: s.astype(bool).mean() * 100),
).round(1).sort_values("tickets", ascending=False)
st.dataframe(table, use_container_width=True)
