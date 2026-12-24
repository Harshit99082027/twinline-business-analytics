# Business KPI Variance Driver Bridge

> **Simulated data only** (fixed seed 42). No TwinLine data was used; this
> project demonstrates method on a synthetic budget-vs-actual panel.

## Question

Revenue beat budget, yet gross profit missed. How much of the profit gap is
volume, how much is price, and how much is unit cost - and which
region / channel / product-line segments should management act on first?

## Data and method

- 432 simulated cells: 12 months x 4 regions x 3 channels x 3 product lines,
  each with budget and actual quantity, price, and unit cost.
- Gross profit = quantity x (price - unit cost). The variance is split with
  an exact bridge (no residual, asserted in code):
  - Volume effect = (Q_actual - Q_budget) x (P_budget - C_budget)
  - Price effect = Q_actual x (P_actual - P_budget)
  - Cost effect = -Q_actual x (C_actual - C_budget)
- Segment contributions rank all 36 region x channel x product-line cells so
  corrective action can be targeted, not spread company-wide.

## Key results (simulated)

- Revenue INR 2,591.2 lakh actual vs INR 2,537.5 lakh budget (**+2.11%**),
  but gross profit INR 874.4 lakh vs INR 937.3 lakh (**-6.71%**, INR -62.9 lakh);
  gross margin 33.75% vs 36.94% budget (-3.19 pp).
- **Finding -> Action -> Impact:** The bridge attributes the miss to volume
  **+INR 31.3 lakh**, price **-INR 25.3 lakh**, unit cost **-INR 68.9 lakh** -
  volume is not the problem. Acting on the two clearest pools (Partner-channel
  price leakage, INR -38.1 lakh; West-region unit-cost drag, INR -33.3 lakh)
  and recovering only half of each would add **INR 35.7 lakh** of gross profit
  (3.81% of budget GP) before any volume growth - a stated-assumption
  scenario, not a forecast.
- The 5 most adverse of 36 segments drive 42.5% of all adverse variance
  (worst: West / Partner / Core, INR -9.8 lakh; best: South / Digital /
  Premium, INR +6.5 lakh), so a short owned action list covers nearly half
  the problem.

Full narrative: [FINDINGS.md](FINDINGS.md).

## Run

```bash
python3 analysis.py
```

## Outputs (`outputs/`)

| File | Contents |
|------|----------|
| `simulated_monthly_kpi.csv` | Cell-level simulated budget/actual KPI panel with bridge effects |
| `variance_bridge.csv` | Budget GP -> volume -> price -> cost -> actual GP |
| `variance_by_dimension.csv` | Revenue / GP / margin variance by month, region, channel, product line |
| `segment_contributions.csv` | All 36 segments ranked by GP variance with driver split |
| `summary.json` | Headline metrics and scenario sizing |
| `variance_bridge.png` | Waterfall chart of the bridge |

## Caveats / live adaptation

Segment effects are injected into the simulation. In live use, replace it
with ERP/CRM extracts, lock the budget version and period/currency
definitions with Finance, and add mix or FX effects to the bridge if the
business needs them.
