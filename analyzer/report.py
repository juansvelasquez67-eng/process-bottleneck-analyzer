"""Write outputs/report.md from an event log.

    python -m analyzer.report [path] [--columns "Ticket=case_id,Step=activity"] [--clock-time]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .metrics import (DEFAULT_CALENDAR, DEFAULT_HOURLY_COST, BusinessCalendar, automation_candidates, bottlenecks, cycle_times, load,
                      resource_load)

ROOT = Path(__file__).resolve().parents[1]


def build_report(path: Path, calendar: BusinessCalendar | None = DEFAULT_CALENDAR,
                 columns: dict[str, str] | None = None, hourly_cost: float = DEFAULT_HOURLY_COST) -> str:
    df = load(path, calendar=calendar, columns=columns)
    ac = automation_candidates(df, hourly_cost=hourly_cost)
    ct, bn, rl = cycle_times(df), bottlenecks(df), resource_load(df)
    top = bn.index[0]
    first = ac.index[0]
    most_hours = ac["hours_per_month"].idxmax()
    if calendar:
        names, wd = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], sorted(calendar.workdays)
        contiguous = wd == list(range(wd[0], wd[-1] + 1)) and len(wd) > 2
        days = f"{names[wd[0]]}-{names[wd[-1]]}" if contiguous else ", ".join(names[d] for d in wd)
        clock = f"business hours ({days}, {calendar.work_hours[0]:02d}:00-{calendar.work_hours[1]:02d}:00)"
    else:
        clock = "clock time (nights and weekends count as waiting)"
    lines = [
        "# Where the team loses time", "",
        f"Event log: `{path.name}` · {df['case_id'].nunique()} cases · {len(df)} activities · "
        f"waits and cycle times in {clock}", "",
        "## Headline", "",
        f"- Biggest queue: **{top[1]}** in *{top[0]}* — {bn.iloc[0]['share_of_all_wait']:.0%} of all waiting time, "
        f"{bn.iloc[0]['avg_wait_h']:.1f} h average wait, mostly on `{bn.iloc[0]['main_resource']}`.",
        f"- First thing to automate: **{first[1]}** in *{first[0]}* — {ac.iloc[0]['hours_per_month']:.1f} h/month "
        f"of steady manual work (repeatability {ac.iloc[0]['repeatability']:.2f}), "
        f"worth about **${ac.iloc[0]['est_savings_usd_month']:,.0f}/month** at ${hourly_cost:,.0f}/h.",
        *([f"- Most manual hours: **{most_hours[1]}** in *{most_hours[0]}* — "
           f"{ac.loc[most_hours, 'hours_per_month']:.1f} h/month, but repeatability is only "
           f"{ac.loc[most_hours, 'repeatability']:.2f}: run-to-run time varies a lot, a sign of judgment work. "
           f"It may suit an assistant better than full automation."] if most_hours != first else []),
        f"- Lowest flow efficiency: *{ct['flow_efficiency'].idxmin()}* — only {ct['flow_efficiency'].min():.0%} of its cycle time is actual work.",
        "", "## Cycle time by process", "", ct.to_markdown(), "",
        "## Bottlenecks (waiting in front of an activity)", "", bn.to_markdown(), "",
        "## Automation candidates", "",
        f"`score` = hours/month × repeatability. `est_savings_usd_month` = score × ${hourly_cost:,.0f}/h "
        "(assumed loaded cost; repeatability is a rough proxy for the share of time automation removes; "
        "build and run costs not included).", "", ac.to_markdown(), "",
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
    ap.add_argument("--hourly-cost", type=float, default=DEFAULT_HOURLY_COST,
                    help=f"loaded cost per hour in USD for the savings estimate (default {DEFAULT_HOURLY_COST:g})")
    ap.add_argument("--clock-time", action="store_true", help="measure waits in clock time, not business hours")
    args = ap.parse_args(argv)
    (ROOT / "outputs").mkdir(exist_ok=True)
    text = build_report(args.path, calendar=None if args.clock_time else DEFAULT_CALENDAR,
                        columns=args.columns, hourly_cost=args.hourly_cost)
    (ROOT / "outputs" / "report.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
