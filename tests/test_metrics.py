from pathlib import Path

import pandas as pd
import pytest

from analyzer.metrics import automation_candidates, bottlenecks, cycle_times, load, prepare

ROOT = Path(__file__).resolve().parents[1]


def tiny_log():
    rows = [  # one case: 1h work, 3h wait, 1h work
        ("C1", "Report", "Export", "a", True, "2026-12-01 08:00", "2026-12-01 09:00"),
        ("C1", "Report", "Review", "boss", True, "2026-12-01 12:00", "2026-12-01 13:00"),
        ("C2", "Report", "Export", "a", True, "2026-12-08 08:00", "2026-12-08 09:00"),
        ("C2", "Report", "Review", "boss", True, "2026-12-08 10:00", "2026-12-08 11:00"),
    ]
    df = pd.DataFrame(rows, columns=["case_id", "process", "activity", "resource", "manual", "start", "end"])
    df[["start", "end"]] = df[["start", "end"]].apply(pd.to_datetime)
    return prepare(df)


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
    ac = automation_candidates(df, weeks=1)
    assert list(ac.index) == [("Report", "Review")]


def test_sample_log_loads_and_ranks():
    df = load(ROOT / "data" / "event_log.csv")
    assert {"work_min", "wait_min"} <= set(df.columns)
    assert len(automation_candidates(df)) == 8


def test_missing_columns_fail_loudly(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("case_id,start\nC1,2026-12-01\n")
    with pytest.raises(ValueError, match="missing columns"):
        load(p)
