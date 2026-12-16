"""Streamlit dashboard.  streamlit run app.py"""
from pathlib import Path

import streamlit as st

from analyzer.metrics import (DEFAULT_HOURLY_COST, PM4PY_COLUMNS, BusinessCalendar, automation_candidates,
                              bottlenecks, cycle_times, load, resource_load)

st.set_page_config(page_title="Process bottleneck analyzer", layout="wide")
st.title("Where does the team lose time?")

uploaded = st.sidebar.file_uploader(
    "Event log CSV", type="csv",
    help="Columns: case_id, process, activity, resource, manual, start, end. "
         f"pm4py/XES names are also accepted: {', '.join(PM4PY_COLUMNS)}")
business = st.sidebar.toggle("Count waits in business hours only", value=True)
hours = st.sidebar.slider("Business hours", 0, 24, (9, 18), disabled=not business)
hourly_cost = st.sidebar.number_input("Loaded cost per hour (USD)", min_value=0.0, value=DEFAULT_HOURLY_COST, step=5.0)

calendar = BusinessCalendar(work_hours=hours) if business and hours[0] < hours[1] else None
try:
    df = load(uploaded if uploaded else Path(__file__).parent / "data" / "event_log.csv", calendar=calendar)
except ValueError as exc:
    st.error(str(exc))
    st.stop()
processes = st.sidebar.multiselect("Processes", sorted(df["process"].unique()), default=sorted(df["process"].unique()))
df = df[df["process"].isin(processes)]
if df.empty:
    st.warning("Pick at least one process.")
    st.stop()

ct, bn = cycle_times(df), bottlenecks(df, top=10)
ac = automation_candidates(df, top=10, hourly_cost=hourly_cost)
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Cases", df["case_id"].nunique())
c2.metric("Work hours", f"{df['work_min'].sum() / 60:,.0f}")
c3.metric("Wait hours", f"{df['wait_min'].sum() / 60:,.0f}")
c4.metric("Flow efficiency", f"{df['work_min'].sum() / (df['work_min'].sum() + df['wait_min'].sum()):.0%}")
c5.metric("Est. savings, top 3 (USD/month)", f"{ac['est_savings_usd_month'].head(3).sum():,.0f}")

st.subheader("Cycle time by process")
st.caption("Waits and cycle times in " + (f"business hours ({hours[0]:02d}:00-{hours[1]:02d}:00, Mon-Fri)"
                                          if calendar else "clock time"))
st.dataframe(ct, width="stretch")
st.bar_chart(ct[["work_h", "wait_h"]], horizontal=True)

left, right = st.columns(2)
with left:
    st.subheader("Bottlenecks: waiting in front of an activity")
    st.dataframe(bn.reset_index(), width="stretch", hide_index=True)
with right:
    st.subheader("What to automate first")
    st.caption("score = hours/month × repeatability; savings = score × hourly cost (build and run costs not included)")
    st.dataframe(ac.reset_index(), width="stretch", hide_index=True)

st.subheader("Load per person")
st.bar_chart(resource_load(df))
