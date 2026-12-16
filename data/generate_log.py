"""Synthetic event log for an analytics team (12 weeks, 6 people).

Each row is one activity of one case (one run of a process). Waits between
activities are where queues and hand-offs hide. Fixed seed: reproducible.

Activities happen in business hours (Mon-Fri 09:00-18:00): waits are drawn in
business minutes and a task that would run past closing starts the next working
morning. Each task has its own variability (coefficient of variation): exporting
data is steady, writing commentary or querying ad-hoc data is not.
"""
from __future__ import annotations

import csv
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 11
OUT = Path(__file__).parent / "event_log.csv"
PEOPLE = ["analyst_1", "analyst_2", "analyst_3", "senior_1", "manager_1", "designer_1"]

OPEN_H, CLOSE_H = 9, 18
MAX_TASK_MIN = 8 * 60  # a single sitting always fits in one working day

# process -> runs per week, list of
# (activity, role pool, work-minutes mean, work CV, business-minutes wait mean before it, manual?)
PROCESSES = {
    "Weekly performance report": (3, [
        ("Export data from platforms", ["analyst_1", "analyst_2"], 45, 0.10, 60, True),
        ("Clean and merge files", ["analyst_1", "analyst_2"], 90, 0.15, 30, True),
        ("QA numbers", ["senior_1"], 40, 0.30, 360, True),
        ("Write commentary", ["senior_1", "analyst_3"], 60, 0.80, 120, True),
        ("Manager review", ["manager_1"], 20, 0.40, 480, True),
        ("Send to client", ["analyst_3"], 10, 0.20, 60, True)]),
    "Ad-hoc data request": (6, [
        ("Clarify request", ["analyst_1", "analyst_2", "analyst_3"], 20, 0.60, 180, True),
        ("Query data", ["analyst_1", "analyst_2", "analyst_3"], 60, 0.50, 90, True),
        ("Build chart", ["analyst_1", "analyst_2", "analyst_3"], 30, 0.35, 30, True),
        ("Senior review", ["senior_1"], 15, 0.40, 420, True),
        ("Deliver answer", ["analyst_1", "analyst_2", "analyst_3"], 10, 0.20, 30, True)]),
    "Monthly survey refresh": (0.25, [
        ("Download survey export", ["analyst_2"], 20, 0.10, 60, True),
        ("Validate and flag errors", ["analyst_2"], 180, 0.25, 60, True),
        ("Draft insights", ["senior_1"], 120, 0.60, 900, True),
        ("Build deck charts", ["designer_1"], 150, 0.35, 540, True),
        ("Manager review", ["manager_1"], 30, 0.40, 900, True)]),
    "Dashboard data load": (5, [
        ("Scheduled load", ["system"], 5, 0.05, 0, False),
        ("Spot-check load", ["analyst_3"], 10, 0.15, 120, True)]),
}


def next_open(t: datetime) -> datetime:
    """Move t forward to the next moment inside business hours."""
    if t.hour >= CLOSE_H:
        t = (t + timedelta(days=1)).replace(hour=OPEN_H, minute=0)
    elif t.hour < OPEN_H:
        t = t.replace(hour=OPEN_H, minute=0)
    while t.weekday() >= 5:
        t = (t + timedelta(days=1)).replace(hour=OPEN_H, minute=0)
    return t


def add_business_minutes(t: datetime, minutes: float) -> datetime:
    t = next_open(t)
    while minutes > 0:
        left_today = (t.replace(hour=CLOSE_H, minute=0) - t).total_seconds() / 60
        if minutes < left_today:
            return t + timedelta(minutes=minutes)
        minutes -= left_today
        t = next_open(t.replace(hour=CLOSE_H, minute=0))
    return t


def duration(rng: random.Random, mean: float, cv: float) -> float:
    """Lognormal task duration with the given mean and coefficient of variation (2 min to 8 h)."""
    sigma2 = math.log(1 + cv ** 2)
    return min(MAX_TASK_MIN, max(2.0, rng.lognormvariate(math.log(mean) - sigma2 / 2, math.sqrt(sigma2))))


def build(seed: int = SEED) -> list[dict]:
    rng = random.Random(seed)
    rows, case_n = [], 0
    start = datetime(2026, 9, 7, OPEN_H, 0)  # a Monday
    for week in range(12):
        for process, (per_week, steps) in PROCESSES.items():
            runs = int(per_week) + (1 if rng.random() < per_week % 1 else 0)
            for _ in range(runs):
                case_n += 1
                t = start + timedelta(weeks=week, days=rng.randint(0, 4), minutes=rng.randint(0, 7 * 60))
                for activity, pool, work, cv, wait, manual in steps:
                    t = add_business_minutes(t, rng.expovariate(1 / wait) if wait else 0)
                    dur = round(duration(rng, work, cv))
                    if t + timedelta(minutes=dur) > t.replace(hour=CLOSE_H, minute=0):
                        t = next_open(t.replace(hour=CLOSE_H, minute=0))  # do not start what cannot finish today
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
