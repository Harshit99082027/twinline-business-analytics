# Findings - Business KPI Variance Driver Bridge

> **Simulated data only** (fixed seed 42, 432 month x region x channel x
> product-line cells). No TwinLine data was used; figures illustrate method.

## Headline
- Revenue: INR 2,591.2 lakh actual vs INR 2,537.5 lakh budget (+2.11%).
- Gross profit: INR 874.4 lakh vs INR 937.3 lakh budget (-6.71%, INR -62.9 lakh).
- Gross margin: 33.75% actual vs 36.94% budget (-3.19 pp) - the business grew the top line while leaking margin.

## Finding -> Action -> Impact
1. **Finding:** The exact bridge splits the INR -62.9 lakh GP variance into volume INR +31.3 lakh, price INR -25.3 lakh and unit cost INR -68.9 lakh (components reconcile with zero residual). Volume is not the problem; price and cost are.
   **Action:** Put discount approval and unit-cost escalation on a weekly exception report instead of reviewing only revenue vs budget.
   **Impact:** Management attention moves to the two drivers that actually explain the miss, quantified above, rather than chasing more volume into a leaking margin.
2. **Finding:** Partner-channel price effect is INR -38.1 lakh, the clearest price-leakage pool; West-region unit-cost effect is INR -33.3 lakh, the clearest cost pool.
   **Action:** Renegotiate / cap Partner discounting and audit West input-cost pass-through first.
   **Impact (scenario, assumption stated):** Recovering only half of each pool adds INR 35.7 lakh of GP, equal to 3.81% of budget GP - before any volume growth.
3. **Finding:** The 5 most adverse of 36 segments contribute 42.5% of all adverse segment variance. Worst: West / Partner / Core (INR -9.8 lakh); best: South / Digital / Premium (INR +6.5 lakh).
   **Action:** Run segment-level corrective plans for the top-5 adverse cells and copy the best cell's price/volume playbook where transferable.
   **Impact:** A short, owned list covers 42.5% of the adverse variance instead of a diffuse company-wide cost drive.

## Caveats
Budget and actuals are simulated with injected segment effects; in live use,
replace the simulation with ERP/CRM extracts, agree budget version and
currency/period definitions with Finance, and add mix/FX effects if relevant.
