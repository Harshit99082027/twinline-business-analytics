# Findings - Customer Cohort Retention & Revenue Concentration

> **Simulated data only** (fixed seed 123, 6,692 synthetic customers,
> 12 monthly cohorts). No TwinLine data was used; figures illustrate method.
> Later cohorts are right-censored, so cohort comparisons use equal ages.

## Headline
- Observed revenue: INR 5,695.0 lakh across 6,692 customers.
- Weighted retention: 81.0% at age 3 months, 67.3% at age 6 months.
- Concentration: top 1% of customers = 18.8% of observed revenue (INR 1,070.1 lakh); top 10% = 62.5%; top 20% = 77.4%. Gini = 0.728.

## Finding -> Action -> Impact
1. **Finding:** Enterprise is 8.3% of customers but 52.0% of observed revenue, while SMB is 68.0% of customers and 18.0% of revenue. Revenue risk is concentrated in a small account base.
   **Action:** Give the top decile named-owner coverage and a churn early-warning review; report concentration monthly alongside total revenue.
   **Impact:** Losing the top 1% alone would remove INR 1,070.1 lakh (18.8% of observed revenue) - a risk invisible in a customer-count KPI.
2. **Finding:** At the same age (6 months), cohorts 4-6 retain 66.6% vs 68.0% for cohorts 1-3 (-1.4 pp), as the Paid-channel mix rises. At equal age, Paid customers retain 56.9% at 6 months (cohorts 1-6) vs 74.9% for Referral.
   **Action:** Judge acquisition channels on 6-month retained revenue per customer, not sign-ups; shift marginal spend toward Referral/Organic until Paid cohort quality recovers.
   **Impact:** Stops buying growth that churns before payback and makes the cohort-quality trend a managed KPI.
3. **Finding:** 1,779 SMB customers churned inside the window - the volume churn pool, even though each account is small.
   **Action:** Run a low-touch SMB save play (onboarding check-in + usage trigger) targeted before the high-hazard early months.
   **Impact (scenario, assumption stated):** Saving just 10% of churned SMB customers for 6 extra months at the SMB median monthly revenue (INR 3,884) is worth INR 41.5 lakh of revenue.

## Caveats
Churn hazards and revenue levels are simulated. In live use, define churn
(contract end vs inactivity), handle censoring with survival methods, and
separate one-off from recurring revenue before quoting LTV.
