"""
Business KPI Variance Driver Bridge
===================================
SIMULATED DATA ONLY. This project uses a fixed-seed synthetic dataset created
for portfolio / interview discussion. It contains no TwinLine data and makes
no claim about TwinLine's actual performance.

Question
--------
When gross profit misses budget, how much of the gap is volume, price, and
unit cost - and which region / channel / product segments drive it?

Method
------
For every month x region x channel x product-line cell:
    Gross profit = Quantity x (Price - Unit cost)
Exact bridge (components sum to the total variance, no residual):
    Volume effect = (Q_actual - Q_budget) x (P_budget - C_budget)
    Price effect  = Q_actual x (P_actual - P_budget)
    Cost effect   = -Q_actual x (C_actual - C_budget)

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

SEED = 42
BASE = Path(__file__).resolve().parent
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)
LAKH = 100_000  # INR 1 lakh; money outputs are reported in INR lakh


def simulate() -> pd.DataFrame:
    """Fixed-seed simulated budget-vs-actual KPI panel (432 cells)."""
    rng = np.random.default_rng(SEED)
    months = pd.period_range("2025-01", "2025-12", freq="M").astype(str)
    regions = {"North": 1.15, "South": 1.05, "East": 0.80, "West": 1.00}
    channels = {"Direct": 1.00, "Partner": 0.85, "Digital": 0.70}
    products = {  # base monthly units, budget price (INR), budget unit cost (INR)
        "Core": (180, 4_200, 2_900),
        "Premium": (84, 9_800, 6_100),
        "Services": (60, 7_500, 4_200),
    }
    # Injected (simulated) operating stories, so the bridge has signal:
    volume_shift = {("Digital", "Premium"): 0.22, ("Digital", "Core"): 0.12,
                    ("Partner", "Core"): -0.10, ("Direct", "Services"): 0.08}
    price_shift = {"Partner": -0.055, "Direct": 0.012, "Digital": -0.018}
    cost_shift = {"West": 0.075, "East": 0.045, "North": 0.020, "South": 0.010}

    rows = []
    for mi, month in enumerate(months):
        seasonality = 1 + 0.10 * np.sin(2 * np.pi * (mi - 1) / 12)
        for region, r_mult in regions.items():
            for channel, c_mult in channels.items():
                for product, (base_q, base_p, base_c) in products.items():
                    q_budget = base_q * r_mult * c_mult * seasonality
                    p_budget = base_p * (1 + 0.004 * mi)
                    c_budget = base_c * (1 + 0.003 * mi)

                    q_actual = q_budget * (
                        1 + volume_shift.get((channel, product), 0.0)
                        + rng.normal(0, 0.045)
                    )
                    p_actual = p_budget * (
                        1 + price_shift[channel]
                        + (0.02 if product == "Premium" else 0.0)
                        + rng.normal(0, 0.012)
                    )
                    c_actual = c_budget * (
                        1 + cost_shift[region]
                        + (0.03 if product == "Services" else 0.0)
                        + rng.normal(0, 0.015)
                    )
                    rows.append({
                        "month": month, "region": region, "channel": channel,
                        "product_line": product,
                        "qty_budget": round(q_budget), "qty_actual": round(q_actual),
                        "price_budget_inr": round(p_budget, 2),
                        "price_actual_inr": round(p_actual, 2),
                        "unit_cost_budget_inr": round(c_budget, 2),
                        "unit_cost_actual_inr": round(c_actual, 2),
                        "data_label": "SIMULATED",
                    })
    df = pd.DataFrame(rows)
    df["revenue_budget_lakh"] = df.qty_budget * df.price_budget_inr / LAKH
    df["revenue_actual_lakh"] = df.qty_actual * df.price_actual_inr / LAKH
    df["gp_budget_lakh"] = df.qty_budget * (df.price_budget_inr - df.unit_cost_budget_inr) / LAKH
    df["gp_actual_lakh"] = df.qty_actual * (df.price_actual_inr - df.unit_cost_actual_inr) / LAKH
    df["gp_variance_lakh"] = df.gp_actual_lakh - df.gp_budget_lakh
    df["volume_effect_lakh"] = (
        (df.qty_actual - df.qty_budget)
        * (df.price_budget_inr - df.unit_cost_budget_inr) / LAKH
    )
    df["price_effect_lakh"] = df.qty_actual * (df.price_actual_inr - df.price_budget_inr) / LAKH
    df["cost_effect_lakh"] = -df.qty_actual * (df.unit_cost_actual_inr - df.unit_cost_budget_inr) / LAKH
    # Exactness check: bridge must reconcile to the rupee (within rounding).
    residual = (df.volume_effect_lakh + df.price_effect_lakh
                + df.cost_effect_lakh - df.gp_variance_lakh).abs().max()
    assert residual < 1e-6, f"Bridge does not reconcile: {residual}"
    return df


def dimension_table(df: pd.DataFrame) -> pd.DataFrame:
    frames = []
    for dim in ["month", "region", "channel", "product_line"]:
        g = df.groupby(dim).agg(
            revenue_budget_lakh=("revenue_budget_lakh", "sum"),
            revenue_actual_lakh=("revenue_actual_lakh", "sum"),
            gp_budget_lakh=("gp_budget_lakh", "sum"),
            gp_actual_lakh=("gp_actual_lakh", "sum"),
            volume_effect_lakh=("volume_effect_lakh", "sum"),
            price_effect_lakh=("price_effect_lakh", "sum"),
            cost_effect_lakh=("cost_effect_lakh", "sum"),
        ).reset_index().rename(columns={dim: "segment"})
        g.insert(0, "dimension", dim)
        frames.append(g)
    out = pd.concat(frames, ignore_index=True)
    out["revenue_variance_pct"] = (out.revenue_actual_lakh / out.revenue_budget_lakh - 1) * 100
    out["gp_variance_lakh"] = out.gp_actual_lakh - out.gp_budget_lakh
    out["gp_variance_pct"] = (out.gp_actual_lakh / out.gp_budget_lakh - 1) * 100
    out["margin_budget_pct"] = out.gp_budget_lakh / out.revenue_budget_lakh * 100
    out["margin_actual_pct"] = out.gp_actual_lakh / out.revenue_actual_lakh * 100
    out["margin_variance_pp"] = out.margin_actual_pct - out.margin_budget_pct
    return out.round(3)


def main() -> None:
    df = simulate()
    totals = {c: float(df[c].sum()) for c in [
        "revenue_budget_lakh", "revenue_actual_lakh", "gp_budget_lakh",
        "gp_actual_lakh", "gp_variance_lakh", "volume_effect_lakh",
        "price_effect_lakh", "cost_effect_lakh"]}
    totals["revenue_variance_pct"] = (totals["revenue_actual_lakh"] / totals["revenue_budget_lakh"] - 1) * 100
    totals["gp_variance_pct"] = (totals["gp_actual_lakh"] / totals["gp_budget_lakh"] - 1) * 100
    totals["margin_budget_pct"] = totals["gp_budget_lakh"] / totals["revenue_budget_lakh"] * 100
    totals["margin_actual_pct"] = totals["gp_actual_lakh"] / totals["revenue_actual_lakh"] * 100

    bridge = pd.DataFrame([
        {"bridge_step": "Budget gross profit", "value_lakh": totals["gp_budget_lakh"]},
        {"bridge_step": "Volume effect", "value_lakh": totals["volume_effect_lakh"]},
        {"bridge_step": "Price effect", "value_lakh": totals["price_effect_lakh"]},
        {"bridge_step": "Unit-cost effect", "value_lakh": totals["cost_effect_lakh"]},
        {"bridge_step": "Actual gross profit", "value_lakh": totals["gp_actual_lakh"]},
    ]).round(3)

    dims = dimension_table(df)
    segments = (df.groupby(["region", "channel", "product_line"])
                .agg(gp_budget_lakh=("gp_budget_lakh", "sum"),
                     gp_actual_lakh=("gp_actual_lakh", "sum"),
                     gp_variance_lakh=("gp_variance_lakh", "sum"),
                     volume_effect_lakh=("volume_effect_lakh", "sum"),
                     price_effect_lakh=("price_effect_lakh", "sum"),
                     cost_effect_lakh=("cost_effect_lakh", "sum"))
                .reset_index())
    segments["gp_variance_pct"] = (segments.gp_actual_lakh / segments.gp_budget_lakh - 1) * 100
    segments = segments.sort_values("gp_variance_lakh").round(3)

    adverse = segments[segments.gp_variance_lakh < 0]
    top5_adverse_share = (adverse.head(5).gp_variance_lakh.sum()
                          / adverse.gp_variance_lakh.sum() * 100)
    worst = segments.iloc[0]
    best = segments.iloc[-1]
    partner_price_leak = float(df.loc[df.channel == "Partner", "price_effect_lakh"].sum())
    west_cost_drag = float(df.loc[df.region == "West", "cost_effect_lakh"].sum())
    # Transparent recovery scenarios (assumptions stated, not forecasts):
    recover_half_partner_price = abs(partner_price_leak) * 0.50
    recover_half_west_cost = abs(west_cost_drag) * 0.50
    scenario_gp_pct_of_budget = (
        (recover_half_partner_price + recover_half_west_cost)
        / totals["gp_budget_lakh"] * 100)

    summary = {
        "data_label": "SIMULATED fixed-seed synthetic data; no TwinLine data used",
        "seed": SEED, "cells": int(len(df)), "months": 12,
        **{k: round(v, 3) for k, v in totals.items()},
        "top5_adverse_segment_share_of_adverse_variance_pct": round(float(top5_adverse_share), 2),
        "worst_segment": f"{worst.region} / {worst.channel} / {worst.product_line}",
        "worst_segment_gp_variance_lakh": float(worst.gp_variance_lakh),
        "best_segment": f"{best.region} / {best.channel} / {best.product_line}",
        "best_segment_gp_variance_lakh": float(best.gp_variance_lakh),
        "partner_price_effect_lakh": round(partner_price_leak, 3),
        "west_cost_effect_lakh": round(west_cost_drag, 3),
        "scenario_recover_half_partner_price_lakh": round(recover_half_partner_price, 3),
        "scenario_recover_half_west_cost_lakh": round(recover_half_west_cost, 3),
        "scenario_combined_pct_of_budget_gp": round(float(scenario_gp_pct_of_budget), 2),
    }

    df.round(3).to_csv(OUT / "simulated_monthly_kpi.csv", index=False)
    bridge.to_csv(OUT / "variance_bridge.csv", index=False)
    dims.to_csv(OUT / "variance_by_dimension.csv", index=False)
    segments.to_csv(OUT / "segment_contributions.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    # Waterfall chart
    labels = ["Budget\nGP", "Volume", "Price", "Unit cost", "Actual\nGP"]
    values = [totals["gp_budget_lakh"], totals["volume_effect_lakh"],
              totals["price_effect_lakh"], totals["cost_effect_lakh"],
              totals["gp_actual_lakh"]]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    running = values[0]
    ax.bar(0, values[0], color="#334155")
    for i, v in enumerate(values[1:4], start=1):
        ax.bar(i, abs(v), bottom=running + min(v, 0),
               color="#16a34a" if v >= 0 else "#dc2626")
        running += v
    ax.bar(4, values[4], color="#334155")
    for i, v in enumerate(values):
        y = v if i in (0, 4) else sum(values[:i]) + max(v, 0)
        ax.annotate(f"{v:+,.0f}" if i in (1, 2, 3) else f"{v:,.0f}",
                    (i, y), textcoords="offset points", xytext=(0, 6),
                    ha="center", fontsize=9)
    ax.set_xticks(range(5), labels)
    ax.set_ylabel("Gross profit (INR lakh, simulated)")
    ax.set_title("Gross-profit variance bridge: budget to actual (simulated)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "variance_bridge.png", dpi=180)
    plt.close(fig)

    findings = f"""# Findings - Business KPI Variance Driver Bridge

> **Simulated data only** (fixed seed {SEED}, {len(df)} month x region x channel x
> product-line cells). No TwinLine data was used; figures illustrate method.

## Headline
- Revenue: INR {totals['revenue_actual_lakh']:,.1f} lakh actual vs INR {totals['revenue_budget_lakh']:,.1f} lakh budget ({totals['revenue_variance_pct']:+.2f}%).
- Gross profit: INR {totals['gp_actual_lakh']:,.1f} lakh vs INR {totals['gp_budget_lakh']:,.1f} lakh budget ({totals['gp_variance_pct']:+.2f}%, INR {totals['gp_variance_lakh']:+,.1f} lakh).
- Gross margin: {totals['margin_actual_pct']:.2f}% actual vs {totals['margin_budget_pct']:.2f}% budget ({totals['margin_actual_pct'] - totals['margin_budget_pct']:+.2f} pp) - the business grew the top line while leaking margin.

## Finding -> Action -> Impact
1. **Finding:** The exact bridge splits the INR {totals['gp_variance_lakh']:+,.1f} lakh GP variance into volume INR {totals['volume_effect_lakh']:+,.1f} lakh, price INR {totals['price_effect_lakh']:+,.1f} lakh and unit cost INR {totals['cost_effect_lakh']:+,.1f} lakh (components reconcile with zero residual). Volume is not the problem; price and cost are.
   **Action:** Put discount approval and unit-cost escalation on a weekly exception report instead of reviewing only revenue vs budget.
   **Impact:** Management attention moves to the two drivers that actually explain the miss, quantified above, rather than chasing more volume into a leaking margin.
2. **Finding:** Partner-channel price effect is INR {partner_price_leak:+,.1f} lakh, the clearest price-leakage pool; West-region unit-cost effect is INR {west_cost_drag:+,.1f} lakh, the clearest cost pool.
   **Action:** Renegotiate / cap Partner discounting and audit West input-cost pass-through first.
   **Impact (scenario, assumption stated):** Recovering only half of each pool adds INR {recover_half_partner_price + recover_half_west_cost:,.1f} lakh of GP, equal to {scenario_gp_pct_of_budget:.2f}% of budget GP - before any volume growth.
3. **Finding:** The 5 most adverse of 36 segments contribute {top5_adverse_share:.1f}% of all adverse segment variance. Worst: {summary['worst_segment']} (INR {worst.gp_variance_lakh:+,.1f} lakh); best: {summary['best_segment']} (INR {best.gp_variance_lakh:+,.1f} lakh).
   **Action:** Run segment-level corrective plans for the top-5 adverse cells and copy the best cell's price/volume playbook where transferable.
   **Impact:** A short, owned list covers {top5_adverse_share:.1f}% of the adverse variance instead of a diffuse company-wide cost drive.

## Caveats
Budget and actuals are simulated with injected segment effects; in live use,
replace the simulation with ERP/CRM extracts, agree budget version and
currency/period definitions with Finance, and add mix/FX effects if relevant.
"""
    (BASE / "FINDINGS.md").write_text(findings)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
