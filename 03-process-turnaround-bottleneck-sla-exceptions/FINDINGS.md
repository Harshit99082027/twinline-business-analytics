# Findings - Process Turnaround, Bottleneck & SLA Exceptions

> **Simulated data only** (fixed seed 99, 5,000 synthetic cases).
> No TwinLine data was used; figures illustrate method.

## Headline
- Median turnaround: 46.2 hours; p90: 89.2 hours.
- SLA breach rate: 19.8% overall - 11.3% for cases with no exception vs 30.9% with at least one (43.3% of cases have an exception).

## Finding -> Action -> Impact
1. **Finding:** Approval is the bottleneck at 37.5% of mean TAT share, and it is a waiting problem, not a working problem: median wait 12.4 hours vs median process 1.1 hours (p90 stage total 42.4 hours).
   **Action:** Add approver delegation / queue cover and an ageing alert at Approval before adding headcount to processing steps.
   **Impact (counterfactual on the same cases):** Cutting Approval wait by 25% moves breach rate 19.8% -> 15.2% and median TAT 46.2 -> 42.9 hours.
2. **Finding:** "Approver unavailable" is the most damaging exception: 14.5% of cases, breach rate 45.3% with it vs 15.5% without (+29.8 pp lift), median TAT 65.6 vs 44.1 hours.
   **Action:** Attack this exception at source (checklist / cover rota / input validation at the stage it hits: Approval) and track its rate as a weekly KPI.
   **Impact (counterfactual on the same cases):** Halving its added delay moves breach rate 19.8% -> 17.7% and median TAT to 45.3 hours.
3. **Finding:** Breaches concentrate where exceptions and tight SLAs overlap (see `outputs/sla_by_type_priority.csv`); clean cases breach at only 11.3%.
   **Action:** Report SLA by case type x priority with exception rate beside it, so a breach spike is diagnosed as demand, staffing, or exception quality within one review.
   **Impact:** Prevents the usual misdiagnosis of "team is slow" when the true driver is exception inflow - the gap here is 19.6 pp.

## Caveats
Stage times, SLAs and exception rates are simulated. In live use, extract
stage timestamps from the workflow system, agree whether SLA clocks pause
while waiting on the customer, and validate exception coding before acting.
