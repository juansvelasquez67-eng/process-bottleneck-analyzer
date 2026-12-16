# Where the team loses time

Event log: `event_log.csv` · 170 cases · 706 activities · waits and cycle times in business hours (Mon-Fri, 09:00-18:00)

## Headline

- Biggest queue: **Senior review** in *Ad-hoc data request* — 35% of all waiting time, 6.8 h average wait, mostly on `senior_1`.
- First thing to automate: **Clean and merge files** in *Weekly performance report* — 19.0 h/month of steady manual work (repeatability 0.86), worth about **$653/month** at $40/h.
- Most manual hours: **Query data** in *Ad-hoc data request* — 26.4 h/month, but repeatability is only 0.34: run-to-run time varies a lot, a sign of judgment work. It may suit an assistant better than full automation.
- Lowest flow efficiency: *Dashboard data load* — only 10% of its cycle time is actual work.

## Cycle time by process

| process                   |   cases |   median_cycle_h |   p90_cycle_h |   work_h |   wait_h |   flow_efficiency |
|:--------------------------|--------:|-----------------:|--------------:|---------:|---------:|------------------:|
| Monthly survey refresh    |       2 |            57.93 |         77.49 |    19    |    96.87 |              0.16 |
| Weekly performance report |      36 |            15.85 |         27.16 |   155.83 |   506.2  |              0.24 |
| Ad-hoc data request       |      72 |             9.73 |         20.26 |   160.65 |   676.5  |              0.19 |
| Dashboard data load       |      60 |             1.88 |          5.36 |    15.18 |   135.32 |              0.1  |

## Bottlenecks (waiting in front of an activity)

|                                                 |   runs |   avg_wait_h |   total_wait_h | main_resource   |   share_of_all_wait |
|:------------------------------------------------|-------:|-------------:|---------------:|:----------------|--------------------:|
| ('Ad-hoc data request', 'Senior review')        |     72 |        6.807 |        490.133 | senior_1        |               0.346 |
| ('Weekly performance report', 'Manager review') |     36 |        6.809 |        245.133 | manager_1       |               0.173 |
| ('Dashboard data load', 'Spot-check load')      |     60 |        2.255 |        135.317 | analyst_3       |               0.096 |
| ('Weekly performance report', 'QA numbers')     |     36 |        3.539 |        127.417 | senior_1        |               0.09  |
| ('Ad-hoc data request', 'Query data')           |     72 |        1.594 |        114.75  | analyst_2       |               0.081 |

## Automation candidates

`score` = hours/month × repeatability. `est_savings_usd_month` = score × $40/h (assumed loaded cost; repeatability is a rough proxy for the share of time automation removes; build and run costs not included).

|                                                             |   runs |   avg_min |   hours_per_month |   repeatability |   score |   est_savings_usd_month |
|:------------------------------------------------------------|-------:|----------:|------------------:|----------------:|--------:|------------------------:|
| ('Weekly performance report', 'Clean and merge files')      |     36 |     87.92 |             18.99 |            0.86 |   16.33 |                  653.14 |
| ('Ad-hoc data request', 'Query data')                       |     72 |     61.18 |             26.43 |            0.34 |    9.11 |                  364.34 |
| ('Ad-hoc data request', 'Build chart')                      |     72 |     30.18 |             13.04 |            0.7  |    9.1  |                  364.07 |
| ('Weekly performance report', 'Export data from platforms') |     36 |     44.86 |              9.69 |            0.9  |    8.68 |                  347.38 |
| ('Weekly performance report', 'QA numbers')                 |     36 |     39    |              8.43 |            0.78 |    6.55 |                  261.85 |
| ('Ad-hoc data request', 'Senior review')                    |     72 |     15.56 |              6.72 |            0.56 |    3.79 |                  151.45 |
| ('Weekly performance report', 'Write commentary')           |     36 |     58.22 |             12.58 |            0.28 |    3.58 |                  143.11 |
| ('Ad-hoc data request', 'Deliver answer')                   |     72 |      9.94 |              4.3  |            0.8  |    3.46 |                  138.3  |

## Load per person (hours/week of logged work)

| resource   |   hours_per_week |
|:-----------|-----------------:|
| analyst_2  |              8.2 |
| analyst_1  |              7.5 |
| analyst_3  |              6.6 |
| senior_1   |              5   |
| manager_1  |              1.1 |
| designer_1 |              0.4 |
