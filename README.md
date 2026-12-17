# process-bottleneck-analyzer

[![CI](https://github.com/juansvelasquez67-eng/process-bottleneck-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/juansvelasquez67-eng/process-bottleneck-analyzer/actions/workflows/ci.yml) [![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://process-bottleneck-analyzer.streamlit.app/)

**Point it at a log of who did what and when, and it tells you where your team loses time and which manual task to automate first.**

Most "let's automate this" projects start from a hunch. This tool starts from data: it splits every process into *work* time and *waiting* time (counted in business hours, so nights and weekends are not "queue"), finds the queues that slow everything down, and ranks manual tasks by the hours they eat each month, how repeatable they are, and what that time costs.

> Sample data is a synthetic event log of a 6-person analytics team over 12 weeks. No real company data.

**Live demo:** [process-bottleneck-analyzer.streamlit.app](https://process-bottleneck-analyzer.streamlit.app/) (loads the sample log; upload your own CSV from the sidebar).

![Work vs waiting per process, and manual hours vs automation score](docs/overview.png)

## What it found in the sample log

From [`outputs/report.md`](outputs/report.md) (waits in business hours, Mon–Fri 09:00–18:00):

- **Biggest queue:** *Senior review* of ad-hoc data requests holds **35% of all waiting time** (6.8 business hours average wait, about a working day), almost all on one person. That is a staffing/approval-rule problem, not an automation problem.
- **First thing to automate:** *Clean and merge files* in the weekly report: **19.0 h/month** of steady manual work (repeatability 0.86), worth about **$653/month** at an assumed $40/h.
- **Most hours is not the same as first to automate:** *Query data* uses more time (**26.4 h/month**) but its duration varies a lot from run to run (repeatability 0.34), a sign of judgment work. It ranks second, and an assistant may suit it better than full automation.
- **Flow efficiency is 10–24%** across processes: work is fast, waiting is slow.

Why business hours matter: measured in clock time, the same log shows a 26.8 h average wait at Senior review and 4–6% flow efficiency, because every night and weekend counts as queue. Run `python -m analyzer.report --clock-time` to see the comparison.

| Question | Metric | Function |
|---|---|---|
| How long does a process take end to end? | median / p90 cycle time (business hours) | `cycle_times` |
| How much of that is real work? | flow efficiency = work / (work + wait) | `cycle_times` |
| Where do things get stuck? | waiting time in front of each activity, share of all waiting | `bottlenecks` |
| What should we automate first? | hours/month × repeatability (1 − coefficient of variation), and USD/month | `automation_candidates` |
| Who is overloaded? | logged hours per person per week | `resource_load` |

## Run it

```bash
pip install -r requirements.txt
python data/generate_log.py          # optional: regenerate the synthetic log
python -m analyzer.report            # writes outputs/report.md
python -m analyzer.plot              # writes docs/overview.png
streamlit run app.py                 # interactive dashboard, upload your own CSV
python -m pytest -q                  # 27 tests, including a headless run of the dashboard
```

Report options: `--hourly-cost 55` (loaded USD/hour for the savings estimate), `--clock-time` (no business-hours calendar), `--columns "Ticket=case_id,Step=activity"` (map your column names).

### Your own data

The columns are `case_id, process, activity, resource, manual, start, end`. A time-tracking export, a ticketing system or a simple form where people log tasks is enough.

- **pm4py / XES exports work as they are:** `case:concept:name`, `concept:name`, `org:resource`, `start_timestamp` and `time:timestamp` are mapped automatically.
- `process`, `resource` and `manual` are optional (defaults: `all`, `unknown`, every task manual). `manual` accepts `True/False`, `yes/no` or `1/0`.
- A log with only one timestamp per activity still gives waits and cycle times; work time is then 0.
- Business hours, working days and holidays are set in `BusinessCalendar(work_hours=(9, 18), workdays=(0, 1, 2, 3, 4), holidays=("2026-12-25",))`.

### Deploy your own copy (Streamlit Community Cloud, free)

The live demo above runs on Streamlit Community Cloud. To deploy a fork:


1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
2. *Create app* → repository `juansvelasquez67-eng/process-bottleneck-analyzer`, branch `main`, main file `app.py`.
3. Deploy. `requirements.txt` is read automatically and the app loads the sample log by default.

## Why it is built this way

- **Wait is measured, not guessed:** it is the business time between the latest end of the earlier activities in a case and the start of the next one. Parallel activities never produce negative or double-counted waits.
- **Bottleneck ≠ slow task.** A 15-minute review that waits a full working day in a queue costs more cycle time than a 90-minute task that starts right away. The tool ranks both separately.
- **Automation score favors steady tasks.** Highly variable tasks usually hide judgment calls; steady ones are cheaper to automate. Tasks with fewer than 3 runs are left out because their variability is unknown.
- **The savings figure is a rough estimate.** `est_savings_usd_month = hours/month × repeatability × hourly cost`. It uses repeatability as a proxy for the share of time automation removes, and it does not include build or running costs. It is a way to order candidates, not a budget.

## Credits

- Concepts (event log, cycle time, flow efficiency, business-hours durations, XES attribute names) come from process mining and [pm4py](https://github.com/process-intelligence-solutions/pm4py) (AGPL-3.0). This repo does not include or copy pm4py code; it is a lightweight pandas implementation that reads the same column names.
- The CI reproducibility step (regenerate the outputs, then `git diff --exit-code`) follows a common pattern in data projects that commit generated artifacts.

## About

Built by Juan Sebastián Velásquez. It is a public, generic version of an idea I use at work: measure how long each step of a team's processes takes, then propose automations and agents where the data says they pay off. MIT license.

Built with Claude Code as a pair programmer: I set the requirements, business rules and acceptance tests, and reviewed every change.
