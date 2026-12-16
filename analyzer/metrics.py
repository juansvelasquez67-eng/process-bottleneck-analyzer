"""Process metrics from an event log: cycle time, work vs wait, bottlenecks, automation ranking.

Expected columns: case_id, process, activity, resource, manual, start, end.
"""
from __future__ import annotations

import pandas as pd

REQUIRED = ["case_id", "process", "activity", "resource", "manual", "start", "end"]


def load(path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = set(REQUIRED) - set(df.columns)
    if missing:
        raise ValueError(f"event log is missing columns: {sorted(missing)}")
    df["start"], df["end"] = pd.to_datetime(df["start"]), pd.to_datetime(df["end"])
    df["manual"] = df["manual"].astype(str).str.lower().isin(["true", "1", "yes"])
    return prepare(df)


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["case_id", "start"]).copy()
    df["work_min"] = (df["end"] - df["start"]).dt.total_seconds() / 60
    prev_end = df.groupby("case_id")["end"].shift()
    df["wait_min"] = ((df["start"] - prev_end).dt.total_seconds() / 60).fillna(0).clip(lower=0)
    return df


def cycle_times(df: pd.DataFrame) -> pd.DataFrame:
    cases = df.groupby(["process", "case_id"]).agg(start=("start", "min"), end=("end", "max"),
                                                    work=("work_min", "sum"), wait=("wait_min", "sum"))
    cases["cycle_h"] = (cases["end"] - cases["start"]).dt.total_seconds() / 3600
    out = cases.groupby("process").agg(cases=("cycle_h", "size"), median_cycle_h=("cycle_h", "median"),
                                       p90_cycle_h=("cycle_h", lambda s: s.quantile(0.9)),
                                       work_h=("work", "sum"), wait_h=("wait", "sum"))
    out[["work_h", "wait_h"]] /= 60
    out["flow_efficiency"] = out["work_h"] / (out["work_h"] + out["wait_h"])
    return out.round(2).sort_values("median_cycle_h", ascending=False)


def bottlenecks(df: pd.DataFrame, top: int = 5) -> pd.DataFrame:
    """Activities ranked by the total waiting they cause (queue in front of them)."""
    g = df.groupby(["process", "activity"]).agg(runs=("case_id", "size"), avg_wait_h=("wait_min", "mean"),
                                                total_wait_h=("wait_min", "sum"),
                                                main_resource=("resource", lambda s: s.mode().iat[0]))
    g[["avg_wait_h", "total_wait_h"]] /= 60
    g["share_of_all_wait"] = g["total_wait_h"] / g["total_wait_h"].sum()
    return g.round(3).sort_values("total_wait_h", ascending=False).head(top)


def automation_candidates(df: pd.DataFrame, weeks: float | None = None, top: int = 8) -> pd.DataFrame:
    """Rank manual activities by hours/month they consume and how repeatable they are.

    score = monthly hours x repeatability, where repeatability = 1 - coefficient of
    variation of duration (steady tasks are easier to automate), floored at 0.1.
    """
    manual = df[df["manual"]]
    if weeks is None:
        weeks = max(1.0, (df["end"].max() - df["start"].min()).days / 7)
    g = manual.groupby(["process", "activity"])["work_min"].agg(["count", "sum", "mean", "std"])
    g["hours_per_month"] = g["sum"] / 60 / weeks * 4.33
    g["repeatability"] = (1 - g["std"].fillna(0) / g["mean"]).clip(lower=0.1, upper=1)
    g["score"] = g["hours_per_month"] * g["repeatability"]
    out = g.rename(columns={"count": "runs", "mean": "avg_min"})[["runs", "avg_min", "hours_per_month", "repeatability", "score"]]
    return out.round(2).sort_values("score", ascending=False).head(top)


def resource_load(df: pd.DataFrame) -> pd.DataFrame:
    weeks = max(1.0, (df["end"].max() - df["start"].min()).days / 7)
    g = df[df["resource"] != "system"].groupby("resource")["work_min"].sum() / 60 / weeks
    return g.rename("hours_per_week").round(1).sort_values(ascending=False).to_frame()
