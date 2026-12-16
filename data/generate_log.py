"""Synthetic event log for an analytics team (12 weeks, 6 people).

Each row is one activity of one case (one run of a process). Waits between
activities are where queues and hand-offs hide. Fixed seed: reproducible.
"""
from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 11
OUT = Path(__file__).parent / "event_log.csv"
PEOPLE = ["analyst_1", "analyst_2", "analyst_3", "senior_1", "manager_1", "designer_1"]

# process -> runs per week, list of (activity, role pool, work-minutes mean, wait-minutes mean before it, manual?)
PROCESSES = {
    "Weekly performance report": (3, [
        ("Export data from platforms", ["analyst_1", "analyst_2"], 45, 60, True),
        ("Clean and merge files", ["analyst_1", "analyst_2"], 90, 30, True),
        ("QA numbers", ["senior_1"], 40, 600, True),
        ("Write commentary", ["senior_1", "analyst_3"], 60, 120, True),
        ("Manager review", ["manager_1"], 20, 900, True),
        ("Send to client", ["analyst_3"], 10, 60, True)]),
    "Ad-hoc data request": (6, [
        ("Clarify request", ["analyst_1", "analyst_2", "analyst_3"], 20, 240, True),
        ("Query data", ["analyst_1", "analyst_2", "analyst_3"], 60, 120, True),
        ("Build chart", ["analyst_1", "analyst_2", "analyst_3"], 30, 30, True),
        ("Senior review", ["senior_1"], 15, 480, True),
        ("Deliver answer", ["analyst_1", "analyst_2", "analyst_3"], 10, 30, True)]),
    "Monthly survey refresh": (0.25, [
        ("Download survey export", ["analyst_2"], 20, 60, True),
        ("Validate and flag errors", ["analyst_2"], 180, 60, True),
        ("Draft insights", ["senior_1"], 120, 1440, True),
        ("Build deck charts", ["designer_1"], 150, 720, True),
        ("Manager review", ["manager_1"], 30, 1440, True)]),
    "Dashboard data load": (5, [
        ("Scheduled load", ["system"], 5, 0, False),
        ("Spot-check load", ["analyst_3"], 10, 180, True)]),
}


def build(seed: int = SEED) -> list[dict]:
    rng = random.Random(seed)
    rows, case_n = [], 0
    start = datetime(2026, 9, 7, 8, 0)
    for week in range(12):
        for process, (per_week, steps) in PROCESSES.items():
            runs = int(per_week) + (1 if rng.random() < per_week % 1 else 0)
            for _ in range(runs):
                case_n += 1
                t = start + timedelta(weeks=week, days=rng.randint(0, 4), hours=rng.randint(0, 6))
                for activity, pool, work, wait, manual in steps:
                    t += timedelta(minutes=rng.expovariate(1 / wait) if wait else 0)
                    dur = max(2, rng.gauss(work, work * 0.25))
                    rows.append({"case_id": f"C{case_n:04d}", "process": process, "activity": activity,
                                 "resource": rng.choice(pool), "manual": manual,
                                 "start": t.isoformat(timespec="minutes"),
                                 "end": (t + timedelta(minutes=dur)).isoformat(timespec="minutes")})
                    t += timedelta(minutes=dur)
    return rows


if __name__ == "__main__":
    rows = build()
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} events, {rows[-1]['case_id']} cases, to {OUT}")
