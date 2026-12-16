# Where the team loses time

Event log: `event_log.csv` · 170 cases · 706 activities

## Headline

- Biggest queue: **Senior review** in *Ad-hoc data request* — 32% of all waiting time, 8.4 h average wait, mostly on `senior_1`.
- First thing to automate: **Query data** in *Ad-hoc data request* — 27.4 h/month of steady manual work.
- Lowest flow efficiency: *Dashboard data load* — only 10% of its cycle time is actual work.

## Cycle time by process

| process                   |   cases |   median_cycle_h |   p90_cycle_h |   work_h |   wait_h |   flow_efficiency |
|:--------------------------|--------:|-----------------:|--------------:|---------:|---------:|------------------:|
| Monthly survey refresh    |       2 |            85.31 |        102.21 |    18.28 |   152.33 |              0.11 |
| Weekly performance report |      36 |            23.76 |         36.52 |   164.9  |   750.25 |              0.18 |
| Ad-hoc data request       |      72 |            10.37 |         23.09 |   164.67 |   829.72 |              0.17 |
| Dashboard data load       |      60 |             2.18 |          5.17 |    14.98 |   140.93 |              0.1  |

## Bottlenecks (waiting in front of an activity)

|                                                 |   runs |   avg_wait_h |   total_wait_h | main_resource   |   share_of_all_wait |
|:------------------------------------------------|-------:|-------------:|---------------:|:----------------|--------------------:|
| ('Ad-hoc data request', 'Senior review')        |     72 |        8.419 |        606.133 | senior_1        |               0.324 |
| ('Weekly performance report', 'QA numbers')     |     36 |        9.594 |        345.383 | senior_1        |               0.184 |
| ('Weekly performance report', 'Manager review') |     36 |        8.137 |        292.917 | manager_1       |               0.156 |
| ('Ad-hoc data request', 'Query data')           |     72 |        2.18  |        156.967 | analyst_1       |               0.084 |
| ('Dashboard data load', 'Spot-check load')      |     60 |        2.349 |        140.933 | analyst_3       |               0.075 |

## Automation candidates

|                                                             |   runs |   avg_min |   hours_per_month |   repeatability |   score |
|:------------------------------------------------------------|-------:|----------:|------------------:|----------------:|--------:|
| ('Ad-hoc data request', 'Query data')                       |     72 |     61.81 |             27.41 |            0.78 |   21.42 |
| ('Weekly performance report', 'Clean and merge files')      |     36 |     93.89 |             20.82 |            0.79 |   16.38 |
| ('Weekly performance report', 'Write commentary')           |     36 |     59.36 |             13.17 |            0.79 |   10.4  |
| ('Ad-hoc data request', 'Build chart')                      |     72 |     30.76 |             13.65 |            0.74 |   10.11 |
| ('Weekly performance report', 'Export data from platforms') |     36 |     49.22 |             10.92 |            0.74 |    8.09 |
| ('Weekly performance report', 'QA numbers')                 |     36 |     41.28 |              9.15 |            0.74 |    6.77 |
| ('Ad-hoc data request', 'Clarify request')                  |     72 |     20.26 |              8.99 |            0.73 |    6.52 |
| ('Ad-hoc data request', 'Senior review')                    |     72 |     14.57 |              6.46 |            0.72 |    4.67 |

## Load per person (hours/week of logged work)

| resource   |   hours_per_week |
|:-----------|-----------------:|
| analyst_2  |              8.4 |
| analyst_1  |              7.7 |
| analyst_3  |              7.1 |
| senior_1   |              5.6 |
| manager_1  |              1.1 |
| designer_1 |              0.5 |
