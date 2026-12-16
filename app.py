"""Streamlit dashboard.  streamlit run app.py"""
from pathlib import Path

import pandas as pd
import streamlit as st

from analyzer.metrics import automation_candidates, bottlenecks, cycle_times, load, prepare, resource_load

st.set_page_config(page_title="Process bottleneck analyzer", layout="wide")
st.title("Where does the team lose time?")

uploaded = st.sidebar.file_uploader("Event log CSV", type="csv",
                                    help="Columns: case_id, process, activity, resource, manual, start, end")
df = load(uploaded) if uploaded else load(Path(__file__).parent / "data" / "event_log.csv")
processes = st.sidebar.multiselect("Processes", sorted(df["process"].unique()), default=sorted(df["process"].unique()))
df = df[df["process"].isin(processes)]
if df.empty:
    st.warning("Pick at least one process.")
    st.stop()

ct, bn, ac = cycle_times(df), bottlenecks(df, top=10), automation_candidates(df, top=10)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Cases", df["case_id"].nunique())
c2.metric("Work hours", f"{df['work_min'].sum() / 60:,.0f}")
c3.metric("Wait hours", f"{df['wait_min'].sum() / 60:,.0f}")
c4.metric("Flow efficiency", f"{df['work_min'].sum() / (df['work_min'].sum() + df['wait_min'].sum()):.0%}")

st.subheader("Cycle time by process")
st.dataframe(ct, use_container_width=True)
st.bar_chart(ct[["work_h", "wait_h"]], horizontal=True)

left, right = st.columns(2)
with left:
    st.subheader("Bottlenecks: waiting in front of an activity")
    st.dataframe(bn.reset_index(), use_container_width=True, hide_index=True)
with right:
    st.subheader("What to automate first")
    st.dataframe(ac.reset_index(), use_container_width=True, hide_index=True)

st.subheader("Load per person")
st.bar_chart(resource_load(df))
