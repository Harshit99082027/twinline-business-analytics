# Process Turnaround, Bottleneck & SLA Exceptions

> **Simulated data only** (fixed seed 99). No TwinLine data was used; this
> project demonstrates method on synthetic process cases.

## Questions

1. Where does turnaround time (TAT) actually sit - which stage is the
   bottleneck, and is it waiting time or working time?
2. Which exception types drive SLA breaches, and what would fixing the
   bottleneck or the top exception do to breach rate and median TAT?

## Data and method

- 5,000 simulated cases (Onboarding, Invoice approval, Contract review,
  Support escalation) flow through Intake -> Validation -> Review ->
  Approval -> Closure. Each stage records wait time, process time, and any
  exception-added delay separately.
- Exception flags (missing documents, rework loop, approver unavailable,
  system queue) hit specific stages; SLA hours are set by case type.
- Improvement scenarios are **same-case counterfactuals**: re-score the
  identical 5,000 cases after one change at a time, so the impact estimate
  is not confounded by case mix.

## Key results (simulated)

- Median TAT 46.25 hours, p90 89.18 hours; SLA breach rate **19.8%**
  overall - 30.9% for cases with at least one exception vs 11.3% without
  (43.3% of cases have an exception).
- **Finding -> Action -> Impact (bottleneck):** Approval is 37.5% of mean
  TAT share and is a waiting problem: median wait 12.4 hours vs median
  process 1.1 hours (p90 stage total 42.4 hours). Approver delegation /
  queue cover before processing headcount: cutting Approval wait 25% moves
  breach rate 19.8% -> **15.2%** and median TAT to **42.85 hours** in the
  counterfactual.
- **Finding -> Action -> Impact (top exception):** "Approver unavailable"
  hits 14.5% of cases with a +29.8 pp breach lift (45.3% breach with it vs
  15.5% without; median TAT 65.6 vs 44.1 hours). Halving its added delay
  moves breach rate to **17.7%** and median TAT to 45.31 hours.
- Reporting SLA by case type x priority with exception rate beside it
  prevents misdiagnosing exception inflow as "the team is slow" - the
  clean-vs-exception breach gap here is 19.6 pp.

Full narrative: [FINDINGS.md](FINDINGS.md).

## Run

```bash
python3 analysis.py
```

## Outputs (`outputs/`)

| File | Contents |
|------|----------|
| `simulated_cases.csv` | Case-level stage wait / process / exception delay, TAT, SLA flag |
| `stage_summary.csv` | Median wait vs process, p90, TAT share by stage |
| `sla_by_type_priority.csv` | Cases, median/p90 TAT, breach % by case type x priority |
| `exception_summary.csv` | Exception frequency, breach lift, median TAT impact |
| `summary.json` | Headline TAT, breach, bottleneck, and counterfactual metrics |
| `bottleneck_and_sla.png` | Stage wait-vs-process chart + breach rate by case type |

## Caveats / live adaptation

Stage times, SLAs, and exception rates are simulated. In live use, extract
stage timestamps from the workflow system, agree whether SLA clocks pause
while waiting on the customer, and validate exception coding before acting.
