"""Write outputs/report.md from an event log.

    python -m analyzer.report [path] [--columns "Ticket=case_id,Step=activity"] [--clock-time]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .metrics import (DEFAULT_CALENDAR, BusinessCalendar, automation_candidates, bottlenecks, cycle_times, load,
                      resource_load)

ROOT = Path(__file__).resolve().parents[1]


def build_report(path: Path, calendar: BusinessCalendar | None = DEFAULT_CALENDAR,
                 columns: dict[str, str] | None = None) -> str:
    df = load(path, calendar=calendar, columns=columns)
    ct, bn, ac, rl = cycle_times(df), bottlenecks(df), automation_candidates(df), resource_load(df)
    top = bn.index[0]
    first = ac.index[0]
    lines = [
        "# Where the team loses time", "",
        f"Event log: `{path.name}` · {df['case_id'].nunique()} cases · {len(df)} activities", "",
        "## Headline", "",
        f"- Biggest queue: **{top[1]}** in *{top[0]}* — {bn.iloc[0]['share_of_all_wait']:.0%} of all waiting time, "
        f"{bn.iloc[0]['avg_wait_h']:.1f} h average wait, mostly on `{bn.iloc[0]['main_resource']}`.",
        f"- First thing to automate: **{first[1]}** in *{first[0]}* — {ac.iloc[0]['hours_per_month']:.1f} h/month of steady manual work.",
        f"- Lowest flow efficiency: *{ct['flow_efficiency'].idxmin()}* — only {ct['flow_efficiency'].min():.0%} of its cycle time is actual work.",
        "", "## Cycle time by process", "", ct.to_markdown(), "",
        "## Bottlenecks (waiting in front of an activity)", "", bn.to_markdown(), "",
        "## Automation candidates", "", ac.to_markdown(), "",
        "## Load per person (hours/week of logged work)", "", rl.to_markdown(), "",
    ]
    return "\n".join(lines)


def parse_columns(spec: str) -> dict[str, str]:
    """Parse "Ticket=case_id,Step=activity" into {"Ticket": "case_id", "Step": "activity"}."""
    pairs = [item.split("=", 1) for item in spec.split(",") if item.strip()]
    if any(len(p) != 2 for p in pairs):
        raise argparse.ArgumentTypeError("use the form yours=ours,yours2=ours2")
    return {k.strip(): v.strip() for k, v in pairs}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("path", nargs="?", type=Path, default=ROOT / "data" / "event_log.csv")
    ap.add_argument("--columns", type=parse_columns, default=None,
                    help="map your column names to ours, e.g. 'Ticket=case_id,Step=activity'")
    ap.add_argument("--clock-time", action="store_true", help="measure waits in clock time, not business hours")
    args = ap.parse_args(argv)
    (ROOT / "outputs").mkdir(exist_ok=True)
    text = build_report(args.path, calendar=None if args.clock_time else DEFAULT_CALENDAR, columns=args.columns)
    (ROOT / "outputs" / "report.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
