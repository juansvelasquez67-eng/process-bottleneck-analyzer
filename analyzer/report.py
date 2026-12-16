"""Write outputs/report.md from an event log.  python -m analyzer.report [path]"""
from __future__ import annotations

import sys
from pathlib import Path

from .metrics import automation_candidates, bottlenecks, cycle_times, load, resource_load

ROOT = Path(__file__).resolve().parents[1]


def build_report(path: Path) -> str:
    df = load(path)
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


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "event_log.csv"
    (ROOT / "outputs").mkdir(exist_ok=True)
    text = build_report(path)
    (ROOT / "outputs" / "report.md").write_text(text)
    print(text)
