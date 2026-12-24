# Customer Cohort Retention & Revenue Concentration

> **Simulated data only** (fixed seed 123). No TwinLine data was used; this
> project demonstrates method on synthetic customers.

## Questions

1. How well does each monthly acquisition cohort retain, and is cohort
   quality improving or deteriorating?
2. How concentrated is revenue - what share sits with the top 1 / 5 / 10 /
   20% of customers, and which segments and channels carry the risk?

## Data and method

- 6,692 simulated customers in 12 monthly cohorts; segment (SMB /
  Mid-market / Enterprise) and acquisition channel (Organic / Referral /
  Partner / Paid) drive monthly churn hazard and revenue.
- Retention = % of the original cohort still active at each age. Cohort and
  channel comparisons are made **at equal ages** because later cohorts are
  right-censored (less time to churn or spend) - comparing raw totals would
  flatter newer cohorts.
- Concentration uses each customer's total observed revenue: top-share
  percentages, Gini coefficient, and a Lorenz curve.

## Key results (simulated)

- Observed revenue INR 5,695.0 lakh across 6,692 customers (observed window,
  not annualised). Weighted retention: **81.0% at 3 months, 67.3% at
  6 months**.
- **Finding -> Action -> Impact (concentration):** Enterprise is 8.3% of
  customers but 52.0% of observed revenue; the top 1% of customers alone is
  18.8% (INR 1,070.1 lakh), top 10% is 62.5%, top 20% is 77.4%
  (Gini 0.728). Named-owner coverage and a churn early-warning review for the
  top decile protect a revenue pool that a customer-count KPI hides.
- **Finding -> Action -> Impact (cohort quality):** At the same age
  (6 months), cohorts 4-6 retain 66.6% vs 68.0% for cohorts 1-3 (-1.4 pp)
  as the Paid mix rises; Paid retains 56.9% at 6 months vs 74.9% for
  Referral. Judging channels on 6-month retained revenue per customer -
  not sign-ups - stops buying growth that churns before payback.
- **Finding -> Action -> Impact (SMB save play):** 1,779 SMB customers
  churned in-window. Saving 10% of them for 6 extra months at the SMB median
  monthly revenue (INR 3,884) is worth **INR 41.5 lakh** - a
  stated-assumption scenario, not a forecast.

Full narrative: [FINDINGS.md](FINDINGS.md).

## Run

```bash
python3 analysis.py
```

## Outputs (`outputs/`)

| File | Contents |
|------|----------|
| `simulated_customers.csv` | Customer-level simulated cohort, segment, channel, revenue |
| `simulated_monthly_activity.csv` | Customer-month revenue panel |
| `cohort_retention_matrix_pct.csv` | % of each cohort active at each age |
| `cohort_summary.csv` | Cohort size, Paid mix, revenue, first-3-month revenue per customer |
| `segment_summary.csv` | Customers, churn, revenue share, median monthly revenue by segment |
| `channel_summary.csv` | Channel size, revenue share, equal-age 6-month retention |
| `summary.json` | Headline retention, concentration, and scenario metrics |
| `retention_and_concentration.png` | Cohort retention curves + Lorenz curve |

## Caveats / live adaptation

Churn hazards and revenue levels are simulated. In live use, define churn
(contract end vs inactivity), handle censoring with survival methods, and
separate one-off from recurring revenue before quoting LTV.
