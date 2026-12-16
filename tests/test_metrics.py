from pathlib import Path

import pandas as pd
import pytest

from analyzer.metrics import (BusinessCalendar, automation_candidates, bottlenecks, cycle_times, load, prepare,
                              resource_load)

ROOT = Path(__file__).resolve().parents[1]


COLS = ["case_id", "process", "activity", "resource", "manual", "start", "end"]


def make_log(rows, **kwargs):
    df = pd.DataFrame(rows, columns=COLS)
    df[["start", "end"]] = df[["start", "end"]].apply(pd.to_datetime)
    return prepare(df, **kwargs)


def tiny_log():
    rows = [  # one case: 1h work, 3h wait, 1h work
        ("C1", "Report", "Export", "a", True, "2026-12-01 08:00", "2026-12-01 09:00"),
        ("C1", "Report", "Review", "boss", True, "2026-12-01 12:00", "2026-12-01 13:00"),
        ("C2", "Report", "Export", "a", True, "2026-12-08 08:00", "2026-12-08 09:00"),
        ("C2", "Report", "Review", "boss", True, "2026-12-08 10:00", "2026-12-08 11:00"),
    ]
    return make_log(rows)


def test_wait_is_gap_between_activities():
    df = tiny_log()
    assert df.loc[(df.case_id == "C1") & (df.activity == "Review"), "wait_min"].item() == 180
    assert df.loc[df.activity == "Export", "wait_min"].sum() == 0


def test_cycle_time_and_flow_efficiency():
    ct = cycle_times(tiny_log())
    assert ct.loc["Report", "work_h"] == 4
    assert ct.loc["Report", "wait_h"] == 4
    assert ct.loc["Report", "flow_efficiency"] == 0.5


def test_bottleneck_is_the_review_queue():
    bn = bottlenecks(tiny_log())
    assert bn.index[0] == ("Report", "Review")
    assert bn.iloc[0]["share_of_all_wait"] == 1.0


def test_only_manual_work_is_ranked_for_automation():
    df = tiny_log()
    df.loc[df.activity == "Export", "manual"] = False
    ac = automation_candidates(df, weeks=1, min_runs=1)
    assert list(ac.index) == [("Report", "Review")]


def test_sample_log_loads_and_ranks():
    df = load(ROOT / "data" / "event_log.csv")
    assert {"work_min", "wait_min"} <= set(df.columns)
    assert len(automation_candidates(df)) == 8


def test_missing_columns_fail_loudly(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("case_id,start\nC1,2026-12-01\n")  # no activity, no end
    with pytest.raises(ValueError, match="missing columns"):
        load(p)


# --- business hours ---------------------------------------------------------

WEEKEND_GAP = [  # Friday 2026-12-04 ends 17:00, next step starts Monday 2026-12-07 09:00
    ("C1", "Report", "Prepare", "a", True, "2026-12-04 16:00", "2026-12-04 17:00"),
    ("C1", "Report", "Approve", "boss", True, "2026-12-07 09:00", "2026-12-07 09:30"),
]


def test_friday_to_monday_gap_is_one_business_hour():
    df = make_log(WEEKEND_GAP)
    assert df.loc[df.activity == "Approve", "wait_min"].item() == pytest.approx(60)
    assert cycle_times(df).loc["Report", "median_cycle_h"] == 2.5  # Fri 16-18 + Mon 9-9:30


def test_clock_time_mode_counts_nights_and_weekends():
    df = make_log(WEEKEND_GAP, calendar=None)
    assert df.loc[df.activity == "Approve", "wait_min"].item() == 64 * 60


def test_holidays_and_custom_hours_are_skipped():
    cal = BusinessCalendar(work_hours=(8, 17), holidays=("2026-12-07",))
    df = make_log(WEEKEND_GAP, calendar=cal)
    # Fri 17:00 -> Mon is a holiday -> Tue 08:00 opening: zero business minutes; starting Mon 09:00 waits 0.
    assert df.loc[df.activity == "Approve", "wait_min"].item() == 0


def test_overnight_gap_counts_only_working_minutes():
    rows = [("C1", "R", "A", "a", True, "2026-12-01 17:30", "2026-12-01 17:45"),
            ("C1", "R", "B", "b", True, "2026-12-02 10:00", "2026-12-02 10:15")]
    df = make_log(rows)
    assert df.loc[df.activity == "B", "wait_min"].item() == pytest.approx(15 + 60)


def test_invalid_calendar_fails_loudly():
    with pytest.raises(ValueError):
        BusinessCalendar(work_hours=(18, 9))


# --- edge cases ---------------------------------------------------------------

def test_overlapping_activities_never_produce_negative_or_double_waits():
    rows = [("C1", "R", "Long", "a", True, "2026-12-01 09:00", "2026-12-01 12:00"),
            ("C1", "R", "Parallel", "b", True, "2026-12-01 10:00", "2026-12-01 11:00"),
            ("C1", "R", "Next", "c", True, "2026-12-01 13:00", "2026-12-01 14:00")]
    df = make_log(rows)
    waits = df.set_index("activity")["wait_min"]
    assert waits["Parallel"] == 0
    assert waits["Next"] == 60  # measured from the latest end (12:00), not from Parallel's 11:00


def test_single_run_activity_is_not_ranked_as_perfectly_repeatable():
    rows = [("C1", "R", "Once", "a", True, "2026-12-01 09:00", "2026-12-01 10:00")]
    rows += [(f"C{i}", "R", "Often", "a", True, f"2026-12-0{i} 09:00", f"2026-12-0{i} 09:30") for i in range(2, 6)]
    ac = automation_candidates(make_log(rows), weeks=1)
    assert ("R", "Once") not in ac.index
    assert ("R", "Often") in ac.index


@pytest.mark.parametrize("value,expected", [("TRUE", True), ("yes", True), ("1", True), ("False", False),
                                            ("no", False), ("0", False)])
def test_manual_column_as_text(value, expected):
    rows = [("C1", "R", "A", "a", value, "2026-12-01 09:00", "2026-12-01 10:00")]
    assert make_log(rows)["manual"].item() is expected


def test_empty_log_after_filtering_returns_empty_tables():
    df = tiny_log()
    empty = df[df["process"] == "does not exist"]
    assert cycle_times(empty).empty
    assert bottlenecks(empty).empty
    assert automation_candidates(empty).empty
    assert resource_load(empty).empty


def test_timezone_aware_timestamps_use_local_business_hours():
    rows = [("C1", "R", "A", "a", True, "2026-12-04 16:00-05:00", "2026-12-04 17:00-05:00"),
            ("C1", "R", "B", "b", True, "2026-12-07 09:00-05:00", "2026-12-07 09:30-05:00")]
    df = make_log(rows)
    assert df.loc[df.activity == "B", "wait_min"].item() == pytest.approx(60)


# --- column mapping -------------------------------------------------------------

def test_pm4py_xes_column_names_are_detected(tmp_path):
    p = tmp_path / "xes.csv"
    p.write_text("case:concept:name,concept:name,org:resource,start_timestamp,time:timestamp\n"
                 "C1,Export,a,2026-12-01 09:00,2026-12-01 10:00\n"
                 "C1,Review,b,2026-12-01 12:00,2026-12-01 12:30\n")
    df = load(p)
    assert df.loc[df.activity == "Review", "wait_min"].item() == 120
    assert set(df["process"]) == {"all"} and df["manual"].all()


def test_custom_column_mapping_and_single_timestamp(tmp_path):
    p = tmp_path / "tickets.csv"
    p.write_text("Ticket,Step,Done at\nT1,Open,2026-12-01 09:00\nT1,Close,2026-12-01 11:00\n")
    df = load(p, columns={"Ticket": "case_id", "Step": "activity", "Done at": "end"})
    assert df["work_min"].sum() == 0
    assert df.loc[df.activity == "Close", "wait_min"].item() == 120


# --- synthetic sample log -------------------------------------------------------

def test_sample_log_stays_inside_business_hours():
    df = load(ROOT / "data" / "event_log.csv")
    assert (df["start"].dt.day_of_week < 5).all()
    assert (df["start"].dt.hour >= 9).all()
    assert ((df["end"] - df["end"].dt.normalize()) <= pd.Timedelta(hours=18)).all()


def test_sample_log_repeatability_changes_the_ranking():
    ac = automation_candidates(load(ROOT / "data" / "event_log.csv"), top=20)
    assert ac["repeatability"].max() - ac["repeatability"].min() > 0.4
    assert ac["hours_per_month"].idxmax() != ac.index[0]  # most hours is not automatically first


def test_savings_estimate_scales_with_hourly_cost():
    df = tiny_log()
    cheap = automation_candidates(df, weeks=1, min_runs=1, hourly_cost=10)
    dear = automation_candidates(df, weeks=1, min_runs=1, hourly_cost=50)
    assert (dear["est_savings_usd_month"] == (cheap["est_savings_usd_month"] * 5).round(2)).all()
    assert cheap["est_savings_usd_month"].iloc[0] == pytest.approx(cheap["score"].iloc[0] * 10, abs=0.1)
