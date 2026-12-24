"""
Customer Cohort Retention & Revenue Concentration
=================================================
SIMULATED DATA ONLY. Fixed-seed synthetic customers created for portfolio /
interview discussion. No TwinLine data is used and no claim is made about
TwinLine's actual customers.

Questions
---------
1. How well does each monthly acquisition cohort retain, and does cohort
   quality improve or deteriorate over time?
2. How concentrated is revenue - what share sits with the top 1/5/10/20%
   of customers, and which segments / channels carry the risk?

Method
------
Customer-level simulation: 12 monthly cohorts, segment (SMB / Mid-market /
Enterprise) and acquisition channel drive a monthly churn hazard and monthly
revenue. Retention is measured as % of the original cohort still active at
each age; concentration uses each customer's total observed revenue
(top-share, Gini coefficient, Lorenz curve). Later cohorts are right-censored
(they have had fewer months to churn or spend), so cross-cohort LTV is
compared only at equal ages - stated wherever it matters.

Run:  python3 analysis.py
Outputs are written to ./outputs/ and FINDINGS.md is regenerated.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

SEED = 123
BASE = Path(__file__).resolve().parent
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)
MONTHS = 12  # observation window: Jan-Dec 2025 (simulated)


def simulate() -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(SEED)
    segments = {  # share, monthly churn hazard, median monthly revenue (INR)
        "SMB": (0.68, 0.075, 3_800),
        "Mid-market": (0.24, 0.038, 16_000),
        "Enterprise": (0.08, 0.016, 75_000),
    }
    channels = {  # share, churn-hazard multiplier
        "Organic": (0.34, 0.85), "Referral": (0.18, 0.75),
        "Partner": (0.23, 1.05), "Paid": (0.25, 1.55),
    }
    seg_names, seg_p = list(segments), [v[0] for v in segments.values()]
    ch_names, ch_p = list(channels), [v[0] for v in channels.values()]

    customers, activity = [], []
    cid = 0
    for cohort in range(MONTHS):
        n = int(rng.integers(450, 701))
        # Injected (simulated) story: Paid share rises in later cohorts,
        # quietly diluting cohort quality even as acquisition grows.
        p = np.array(ch_p, dtype=float)
        p[3] += 0.030 * cohort
        p = p / p.sum()
        for _ in range(n):
            cid += 1
            segment = rng.choice(seg_names, p=seg_p)
            channel = rng.choice(ch_names, p=p)
            _, hazard, median_rev = segments[segment]
            hazard = min(hazard * channels[channel][1], 0.60)
            # Geometric lifetime in months (active in acquisition month).
            lifetime = int(rng.geometric(hazard))
            observed_months = min(lifetime, MONTHS - cohort)
            base_rev = float(rng.lognormal(np.log(median_rev), 0.55))
            growth = float(rng.normal(0.008, 0.02))
            total_rev = 0.0
            for age in range(observed_months):
                rev = base_rev * (1 + growth) ** age * float(rng.lognormal(0, 0.12))
                total_rev += rev
                activity.append({"customer_id": cid, "cohort_month": cohort + 1,
                                 "age_months": age, "segment": segment,
                                 "channel": channel, "revenue_inr": round(rev, 2)})
            customers.append({
                "customer_id": cid, "cohort_month": cohort + 1,
                "segment": segment, "channel": channel,
                "monthly_churn_hazard": round(hazard, 4),
                "observed_active_months": observed_months,
                "churned_within_window": bool(lifetime <= MONTHS - cohort),
                "total_observed_revenue_inr": round(total_rev, 2),
                "data_label": "SIMULATED",
            })
    return pd.DataFrame(customers), pd.DataFrame(activity)


def gini(values: np.ndarray) -> float:
    x = np.sort(np.asarray(values, dtype=float))
    n = len(x)
    return float((2 * np.sum((np.arange(1, n + 1)) * x)) / (n * x.sum()) - (n + 1) / n)


def main() -> None:
    cust, act = simulate()
    total_rev = cust.total_observed_revenue_inr.sum()
    ranked = cust.sort_values("total_observed_revenue_inr", ascending=False)
    top_share = {}
    for pct in (1, 5, 10, 20):
        k = max(1, int(round(len(cust) * pct / 100)))
        top_share[pct] = float(ranked.head(k).total_observed_revenue_inr.sum() / total_rev * 100)
    g = gini(cust.total_observed_revenue_inr.values)

    # Cohort retention matrix: % of original cohort active at each age.
    cohort_size = cust.groupby("cohort_month").size()
    active = (act.groupby(["cohort_month", "age_months"]).customer_id.nunique()
              .unstack(fill_value=np.nan))
    retention = (active.div(cohort_size, axis=0) * 100).round(2)
    retention.index.name = "cohort_month (1=Jan 2025, simulated)"

    def retention_at(age: int, cohorts: range) -> float:
        rows = [c for c in cohorts if c in retention.index and age in retention.columns
                and pd.notna(retention.loc[c, age])]
        weights = cohort_size.loc[rows]
        return float(np.average(retention.loc[rows, age], weights=weights))

    # Equal-age comparison only (avoids right-censoring bias):
    early_6m = retention_at(6, range(1, 4))    # cohorts 1-3 at age 6
    late_6m = retention_at(6, range(4, 7))     # cohorts 4-6 at age 6
    overall_3m = retention_at(3, range(1, 10))
    overall_6m = retention_at(6, range(1, 7))

    cohort_summary = cust.groupby("cohort_month").agg(
        customers=("customer_id", "count"),
        paid_share_pct=("channel", lambda s: (s == "Paid").mean() * 100),
        observed_revenue_lakh=("total_observed_revenue_inr", lambda s: s.sum() / 100_000),
    ).round(2)
    # Revenue per acquired customer in first 3 months; cohorts 11-12 have
    # no full 3-month window in the data, so they are left blank (NaN).
    first3 = (act[act.age_months < 3].groupby("cohort_month").revenue_inr.sum()
              / cohort_size)
    first3.loc[first3.index > MONTHS - 2] = np.nan
    cohort_summary["revenue_per_customer_first3m_inr"] = first3.round(0)

    segment_summary = cust.groupby("segment").agg(
        customers=("customer_id", "count"),
        churned_within_window_pct=("churned_within_window", lambda s: s.mean() * 100),
        observed_revenue_lakh=("total_observed_revenue_inr", lambda s: s.sum() / 100_000),
        median_monthly_revenue_inr=("total_observed_revenue_inr",
                                    lambda s: np.nan),  # filled below
    )
    monthly_rev = act.groupby(["segment", "customer_id"]).revenue_inr.mean().reset_index()
    segment_summary["median_monthly_revenue_inr"] = (
        monthly_rev.groupby("segment").revenue_inr.median().round(0))
    segment_summary["customer_share_pct"] = segment_summary.customers / len(cust) * 100
    segment_summary["revenue_share_pct"] = (
        segment_summary.observed_revenue_lakh / segment_summary.observed_revenue_lakh.sum() * 100)
    segment_summary = segment_summary.round(2)

    channel_summary = cust.groupby("channel").agg(
        customers=("customer_id", "count"),
        churned_within_window_pct=("churned_within_window", lambda s: s.mean() * 100),
        observed_revenue_lakh=("total_observed_revenue_inr", lambda s: s.sum() / 100_000),
    ).round(2)
    channel_summary["revenue_share_pct"] = (
        channel_summary.observed_revenue_lakh / channel_summary.observed_revenue_lakh.sum() * 100).round(2)
    # Equal-age channel quality: cohorts 1-6 only, % still active at age 6.
    # (Raw churned-within-window mixes cohorts with different exposure time.)
    early_cust = cust[cust.cohort_month <= 6].copy()
    active_age6 = set(act.loc[act.age_months == 6, "customer_id"])
    early_cust["active_age6"] = early_cust.customer_id.isin(active_age6)
    channel_summary["retention_age6_cohorts1_6_pct"] = (
        early_cust.groupby("channel").active_age6.mean() * 100).round(2)

    ent = segment_summary.loc["Enterprise"]
    smb = segment_summary.loc["SMB"]
    paid = channel_summary.loc["Paid"]
    referral = channel_summary.loc["Referral"]

    # Transparent save scenario: retain 10% of churned SMB customers for
    # 6 extra months at the SMB median monthly revenue.
    churned_smb = int(((cust.segment == "SMB") & cust.churned_within_window).sum())
    save_scenario_lakh = (0.10 * churned_smb
                          * float(smb.median_monthly_revenue_inr) * 6 / 100_000)
    top1_revenue_lakh = top_share[1] / 100 * total_rev / 100_000

    summary = {
        "data_label": "SIMULATED fixed-seed synthetic data; no TwinLine data used",
        "seed": SEED, "customers": int(len(cust)), "cohorts": MONTHS,
        "observed_revenue_lakh": round(total_rev / 100_000, 2),
        "retention_age3_pct_weighted": round(overall_3m, 2),
        "retention_age6_pct_weighted": round(overall_6m, 2),
        "retention_age6_cohorts1_3_pct": round(early_6m, 2),
        "retention_age6_cohorts4_6_pct": round(late_6m, 2),
        **{f"top{pct}pct_revenue_share_pct": round(v, 2) for pct, v in top_share.items()},
        "gini_customer_revenue": round(g, 3),
        "enterprise_customer_share_pct": float(ent.customer_share_pct),
        "enterprise_revenue_share_pct": float(ent.revenue_share_pct),
        "smb_customer_share_pct": float(smb.customer_share_pct),
        "smb_revenue_share_pct": float(smb.revenue_share_pct),
        "paid_retention_age6_cohorts1_6_pct": float(paid.retention_age6_cohorts1_6_pct),
        "referral_retention_age6_cohorts1_6_pct": float(referral.retention_age6_cohorts1_6_pct),
        "churned_smb_customers": churned_smb,
        "scenario_save_10pct_churned_smb_6m_lakh": round(save_scenario_lakh, 2),
        "top1pct_revenue_lakh": round(top1_revenue_lakh, 2),
    }

    cust.to_csv(OUT / "simulated_customers.csv", index=False)
    act.round(2).to_csv(OUT / "simulated_monthly_activity.csv", index=False)
    retention.to_csv(OUT / "cohort_retention_matrix_pct.csv")
    cohort_summary.to_csv(OUT / "cohort_summary.csv")
    segment_summary.to_csv(OUT / "segment_summary.csv")
    channel_summary.to_csv(OUT / "channel_summary.csv")
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
    for cohort in (1, 3, 6, 9, 12):
        axes[0].plot(retention.columns, retention.loc[cohort], marker="o",
                     ms=3, label=f"Cohort {cohort}")
    axes[0].set_xlabel("Months since acquisition (age)")
    axes[0].set_ylabel("% of cohort still active")
    axes[0].set_title("Cohort retention curves (simulated)")
    axes[0].legend(fontsize=8, frameon=False)
    x = np.sort(cust.total_observed_revenue_inr.values)
    lorenz = np.concatenate([[0], np.cumsum(x) / x.sum()])
    axes[1].plot(np.linspace(0, 1, len(lorenz)), lorenz, color="#b91c1c")
    axes[1].plot([0, 1], [0, 1], "--", color="#64748b", lw=1)
    axes[1].set_xlabel("Cumulative share of customers (poorest first)")
    axes[1].set_ylabel("Cumulative share of observed revenue")
    axes[1].set_title(f"Revenue concentration (Gini = {g:.3f}, simulated)")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "retention_and_concentration.png", dpi=180)
    plt.close(fig)

    findings = f"""# Findings - Customer Cohort Retention & Revenue Concentration

> **Simulated data only** (fixed seed {SEED}, {len(cust):,} synthetic customers,
> 12 monthly cohorts). No TwinLine data was used; figures illustrate method.
> Later cohorts are right-censored, so cohort comparisons use equal ages.

## Headline
- Observed revenue: INR {total_rev / 100_000:,.1f} lakh across {len(cust):,} customers.
- Weighted retention: {overall_3m:.1f}% at age 3 months, {overall_6m:.1f}% at age 6 months.
- Concentration: top 1% of customers = {top_share[1]:.1f}% of observed revenue (INR {top1_revenue_lakh:,.1f} lakh); top 10% = {top_share[10]:.1f}%; top 20% = {top_share[20]:.1f}%. Gini = {g:.3f}.

## Finding -> Action -> Impact
1. **Finding:** Enterprise is {ent.customer_share_pct:.1f}% of customers but {ent.revenue_share_pct:.1f}% of observed revenue, while SMB is {smb.customer_share_pct:.1f}% of customers and {smb.revenue_share_pct:.1f}% of revenue. Revenue risk is concentrated in a small account base.
   **Action:** Give the top decile named-owner coverage and a churn early-warning review; report concentration monthly alongside total revenue.
   **Impact:** Losing the top 1% alone would remove INR {top1_revenue_lakh:,.1f} lakh ({top_share[1]:.1f}% of observed revenue) - a risk invisible in a customer-count KPI.
2. **Finding:** At the same age (6 months), cohorts 4-6 retain {late_6m:.1f}% vs {early_6m:.1f}% for cohorts 1-3 ({late_6m - early_6m:+.1f} pp), as the Paid-channel mix rises. At equal age, Paid customers retain {paid.retention_age6_cohorts1_6_pct:.1f}% at 6 months (cohorts 1-6) vs {referral.retention_age6_cohorts1_6_pct:.1f}% for Referral.
   **Action:** Judge acquisition channels on 6-month retained revenue per customer, not sign-ups; shift marginal spend toward Referral/Organic until Paid cohort quality recovers.
   **Impact:** Stops buying growth that churns before payback and makes the cohort-quality trend a managed KPI.
3. **Finding:** {churned_smb:,} SMB customers churned inside the window - the volume churn pool, even though each account is small.
   **Action:** Run a low-touch SMB save play (onboarding check-in + usage trigger) targeted before the high-hazard early months.
   **Impact (scenario, assumption stated):** Saving just 10% of churned SMB customers for 6 extra months at the SMB median monthly revenue (INR {smb.median_monthly_revenue_inr:,.0f}) is worth INR {save_scenario_lakh:,.1f} lakh of revenue.

## Caveats
Churn hazards and revenue levels are simulated. In live use, define churn
(contract end vs inactivity), handle censoring with survival methods, and
separate one-off from recurring revenue before quoting LTV.
"""
    (BASE / "FINDINGS.md").write_text(findings)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
