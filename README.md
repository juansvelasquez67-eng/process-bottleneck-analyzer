# process-bottleneck-analyzer

**Point it at a log of who did what and when, and it tells you where your team loses time and which manual task to automate first.**

Most "let's automate this" projects start from a hunch. This tool starts from data: it splits every process into *work* time and *waiting* time, finds the queues that slow everything down, and ranks manual tasks by the hours they eat each month and how repeatable they are.

> Sample data is a synthetic event log of a 6-person analytics team over 12 weeks. No real company data.

## What it found in the sample log

From [`outputs/report.md`](outputs/report.md):

- **Biggest queue:** *Senior review* of ad-hoc data requests holds **32% of all waiting time** (8.4 h average wait), almost all on one person. That is a staffing/approval-rule problem, not an automation problem.
- **First thing to automate:** *Query data* for ad-hoc requests: **27 h/month** of steady, repeatable manual work.
- **Flow efficiency is 10–18%** across processes: work is fast, waiting is slow.

| Question | Metric | Function |
|---|---|---|
| How long does a process take end to end? | median / p90 cycle time | `cycle_times` |
| How much of that is real work? | flow efficiency = work / (work + wait) | `cycle_times` |
| Where do things get stuck? | waiting time in front of each activity, share of all waiting | `bottlenecks` |
| What should we automate first? | hours/month × repeatability (1 − coefficient of variation) | `automation_candidates` |
| Who is overloaded? | logged hours per person per week | `resource_load` |

## Run it

```bash
pip install -r requirements.txt
python data/generate_log.py          # optional: regenerate the synthetic log
python -m analyzer.report            # writes outputs/report.md
streamlit run app.py                 # interactive dashboard, upload your own CSV
python -m pytest -q                  # 6 tests
```

Your own data only needs these columns: `case_id, process, activity, resource, manual, start, end`. A time-tracking export, a ticketing system or a simple Google Form where people log tasks is enough.

## Why it is built this way

- **Wait time is measured, not guessed:** it is the gap between the end of one activity and the start of the next in the same case.
- **Bottleneck ≠ slow task.** A 15-minute review that waits 8 hours in a queue costs more cycle time than a 90-minute task that starts right away. The tool ranks both separately.
- **Automation score favors steady tasks.** Highly variable tasks usually hide judgment calls; steady ones are cheaper to automate.

## Credits

Concepts (event log, cycle time, flow efficiency) come from process mining. For full process discovery and conformance checking see [pm4py](https://github.com/process-intelligence-solutions/pm4py) (AGPL-3.0). This repo does not include or copy pm4py code; it is a lightweight pandas implementation.

## About

Built by Juan Sebastián Velásquez. It is a public, generic version of an idea I use at work: measure how long each step of a team's processes takes, then propose automations and agents where the data says they pay off. MIT license.
