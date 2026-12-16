"""Process metrics from an event log: cycle time, work vs wait, bottlenecks, automation ranking.

Expected columns: case_id, process, activity, resource, manual, start, end.
pm4py/XES names (case:concept:name, concept:name, org:resource, start_timestamp,
time:timestamp) are mapped automatically; other names can be mapped with ``columns``.

Waiting time and cycle time are measured in business hours (default Mon-Fri
09:00-18:00) so that nights and weekends do not show up as "queue". Pass
``calendar=None`` to ``prepare``/``load`` to measure in clock time instead.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

REQUIRED = ["case_id", "process", "activity", "resource", "manual", "start", "end"]
_REF_DAY = np.datetime64("1970-01-05", "D")  # a Monday; positions are minutes since this day
_TRUE = {"true", "1", "yes", "y", "t"}
DEFAULT_HOURLY_COST = 40.0  # USD per hour, fully loaded; an assumption, override it
# pm4py / XES standard attribute names -> our names
PM4PY_COLUMNS = {"case:concept:name": "case_id", "concept:name": "activity", "org:resource": "resource",
                 "start_timestamp": "start", "time:timestamp": "end"}


@dataclass(frozen=True)
class BusinessCalendar:
    """Working time used to measure waits: hours of the day, working weekdays (0=Mon), holidays."""

    work_hours: tuple[int, int] = (9, 18)
    workdays: tuple[int, ...] = (0, 1, 2, 3, 4)
    holidays: tuple[str, ...] = ()  # ISO dates, e.g. ("2026-12-25",)

    def __post_init__(self):
        open_h, close_h = self.work_hours
        if not 0 <= open_h < close_h <= 24:
            raise ValueError(f"work_hours must satisfy 0 <= open < close <= 24, got {self.work_hours}")
        if not self.workdays:
            raise ValueError("workdays cannot be empty")

    def position(self, ts: pd.Series) -> np.ndarray:
        """Business minutes elapsed between a fixed reference Monday and each timestamp.

        The business time between two timestamps is the difference of their positions,
        so a Friday 17:00 -> Monday 09:00 gap is 60 minutes with the default calendar.
        """
        if ts.dt.tz is not None:  # use local wall-clock time: business hours are local
            ts = ts.dt.tz_localize(None)
        open_min, close_min = self.work_hours[0] * 60, self.work_hours[1] * 60
        weekmask = [1 if d in self.workdays else 0 for d in range(7)]
        holidays = list(self.holidays)
        days = ts.dt.floor("D").to_numpy().astype("datetime64[D]")
        full_days = np.busday_count(_REF_DAY, days, weekmask=weekmask, holidays=holidays)
        is_workday = np.is_busday(days, weekmask=weekmask, holidays=holidays)
        minute = (ts - ts.dt.floor("D")).dt.total_seconds().to_numpy() / 60
        partial = np.clip(minute - open_min, 0, close_min - open_min) * is_workday
        return full_days * (close_min - open_min) + partial


DEFAULT_CALENDAR = BusinessCalendar()


def normalize_columns(df: pd.DataFrame, columns: dict[str, str] | None = None) -> pd.DataFrame:
    """Rename a log to our column names and fill the optional ones.

    ``columns`` maps your names to ours, e.g. {"Ticket": "case_id"}. pm4py/XES names are
    detected automatically. Optional columns: ``process`` (defaults to "all"), ``resource``
    ("unknown"), ``manual`` (True: every activity counts as manual work) and ``start``
    (single-timestamp logs use ``end`` as start, so work time is 0 and only waits are measured).
    """
    rename = {k: v for k, v in PM4PY_COLUMNS.items() if k in df.columns and v not in df.columns}
    rename.update(columns or {})
    df = df.rename(columns=rename)
    if "start" not in df.columns and "end" in df.columns:
        df["start"] = df["end"]
    for col, default in (("process", "all"), ("resource", "unknown"), ("manual", True)):
        if col not in df.columns:
            df[col] = default
    missing = set(REQUIRED) - set(df.columns)
    if missing:
        raise ValueError(f"event log is missing columns: {sorted(missing)}")
    return df


def load(path, calendar: BusinessCalendar | None = DEFAULT_CALENDAR,
         columns: dict[str, str] | None = None) -> pd.DataFrame:
    df = normalize_columns(pd.read_csv(path), columns)
    df["start"], df["end"] = pd.to_datetime(df["start"]), pd.to_datetime(df["end"])
    return prepare(df, calendar)


def _clock_position(ts: pd.Series) -> np.ndarray:
    if ts.dt.tz is not None:
        ts = ts.dt.tz_convert("UTC").dt.tz_localize(None)
    return (ts - pd.Timestamp(_REF_DAY)).dt.total_seconds().to_numpy() / 60


def prepare(df: pd.DataFrame, calendar: BusinessCalendar | None = DEFAULT_CALENDAR) -> pd.DataFrame:
    """Add work_min (clock duration of the activity) and wait_min (queue before it).

    Wait is the gap between the start of an activity and the latest end of any earlier
    activity of the same case, so parallel/overlapping activities never produce
    negative waits. With a calendar, only business minutes count as waiting.
    """
    df = df.sort_values(["case_id", "start", "end"]).reset_index(drop=True)
    if df["manual"].dtype != bool:
        df["manual"] = df["manual"].astype(str).str.strip().str.lower().isin(_TRUE)
    df["work_min"] = (df["end"] - df["start"]).dt.total_seconds() / 60
    pos = calendar.position if calendar else _clock_position
    df["_pos_start"], df["_pos_end"] = pos(df["start"]), pos(df["end"])
    reached = df.groupby("case_id")["_pos_end"].cummax()
    prev_end = reached.groupby(df["case_id"]).shift()
    df["wait_min"] = (df["_pos_start"] - prev_end).fillna(0).clip(lower=0)
    return df


def _weeks(df: pd.DataFrame) -> float:
    if df.empty:
        return 1.0
    return max(1.0, (df["end"].max() - df["start"].min()).total_seconds() / (7 * 86400))


def cycle_times(df: pd.DataFrame) -> pd.DataFrame:
    """Per process: median/p90 cycle time (business hours if prepared with a calendar)."""
    cases = df.groupby(["process", "case_id"]).agg(first=("_pos_start", "min"), last=("_pos_end", "max"),
                                                    work=("work_min", "sum"), wait=("wait_min", "sum"))
    cases["cycle_h"] = (cases["last"] - cases["first"]) / 60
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
    total = g["total_wait_h"].sum()
    g["share_of_all_wait"] = g["total_wait_h"] / total if total else 0.0
    return g.round(3).sort_values("total_wait_h", ascending=False).head(top)


def automation_candidates(df: pd.DataFrame, weeks: float | None = None, top: int = 8,
                          min_runs: int = 3, hourly_cost: float = DEFAULT_HOURLY_COST) -> pd.DataFrame:
    """Rank manual activities by hours/month they consume and how repeatable they are.

    score = monthly hours x repeatability, where repeatability = 1 - coefficient of
    variation of duration (steady tasks are easier to automate), floored at 0.1.
    est_savings_usd_month = score x hourly_cost: repeatability is used as a rough proxy for
    the share of the time automation can remove. It ignores build and run costs.
    Activities with fewer than ``min_runs`` runs are left out: their variability is unknown.
    """
    manual = df[df["manual"]]
    weeks = weeks or _weeks(df)
    g = manual.groupby(["process", "activity"])["work_min"].agg(["count", "sum", "mean", "std"])
    g = g[g["count"] >= min_runs]
    g["hours_per_month"] = g["sum"] / 60 / weeks * 4.33
    g["repeatability"] = (1 - g["std"] / g["mean"]).clip(lower=0.1, upper=1)
    g["score"] = g["hours_per_month"] * g["repeatability"]
    g["est_savings_usd_month"] = g["score"] * hourly_cost
    out = g.rename(columns={"count": "runs", "mean": "avg_min"})[
        ["runs", "avg_min", "hours_per_month", "repeatability", "score", "est_savings_usd_month"]]
    return out.round(2).sort_values("score", ascending=False).head(top)


def resource_load(df: pd.DataFrame) -> pd.DataFrame:
    g = df[df["resource"] != "system"].groupby("resource")["work_min"].sum() / 60 / _weeks(df)
    return g.rename("hours_per_week").round(1).sort_values(ascending=False).to_frame()
