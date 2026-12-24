"""
Process Turnaround, Bottleneck & SLA Exceptions
===============================================
SIMULATED DATA ONLY. Fixed-seed synthetic process cases created for
portfolio / interview discussion. No TwinLine data is used and no claim is
made about TwinLine's actual operations.

Questions
---------
1. Where does turnaround time (TAT) actually sit - which stage is the
   bottleneck, and is it waiting time or working time?
2. Which exception types drive SLA breaches, and what would fixing the
   bottleneck / top exception do to breach rate and median TAT?

Method
------
5,000 simulated cases flow through Intake -> Validation -> Review ->
Approval -> Closure. Each stage has wait + process time (lognormal);
case type, priority and exception flags (missing documents, rework,
approver unavailable, system queue) add stage-specific delay. SLA is set
by case type. Counterfactuals re-score the same cases after (a) cutting
bottleneck-stage wait by 25% and (b) halving the top exception's added
delay - same cases, one change at a time.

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

SEED = 99
N_CASES = 5_000
BASE = Path(__file__).resolve().parent
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)

STAGES = ["Intake", "Validation", "Review", "Approval", "Closure"]
# median wait hours, median process hours per stage (simulated)
STAGE_PARAMS = {
    "Intake": (1.5, 0.8), "Validation": (5.0, 1.6), "Review": (9.0, 3.2),
    "Approval": (14.0, 1.2), "Closure": (2.5, 1.0),
}
CASE_TYPES = {  # share, SLA hours, time multiplier
    "Onboarding": (0.34, 84, 1.10), "Invoice approval": (0.28, 60, 0.85),
    "Contract review": (0.16, 144, 1.45), "Support escalation": (0.22, 30, 0.55),
}
EXCEPTIONS = {  # probability, stage hit, added-delay multiplier on that stage
    "Missing documents": (0.17, "Validation", 1.9),
    "Rework loop": (0.12, "Review", 2.1),
    "Approver unavailable": (0.15, "Approval", 2.4),
    "System queue": (0.10, "Intake", 1.7),
}


def simulate() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    type_names = list(CASE_TYPES)
    type_p = [v[0] for v in CASE_TYPES.values()]
    rows = []
    for case_id in range(1, N_CASES + 1):
        case_type = rng.choice(type_names, p=type_p)
        _, sla, mult = CASE_TYPES[case_type]
        priority = rng.choice(["High", "Normal", "Low"], p=[0.22, 0.56, 0.22])
        priority_mult = {"High": 0.72, "Normal": 1.0, "Low": 1.28}[priority]

        flags = {name: bool(rng.random() < p)
                 for name, (p, _, _) in EXCEPTIONS.items()}
        row = {"case_id": case_id, "case_type": case_type,
               "priority": priority, "sla_hours": sla,
               "data_label": "SIMULATED"}
        for name, flag in flags.items():
            row[f"exception_{name.lower().replace(' ', '_')}"] = flag

        total = 0.0
        for stage in STAGES:
            wait_med, proc_med = STAGE_PARAMS[stage]
            wait = float(rng.lognormal(np.log(wait_med), 0.65)) * mult * priority_mult
            proc = float(rng.lognormal(np.log(proc_med), 0.45)) * mult
            added = 0.0
            for name, (_, hit_stage, delay_mult) in EXCEPTIONS.items():
                if flags[name] and hit_stage == stage:
                    added = (wait + proc) * (delay_mult - 1)
            row[f"{stage.lower()}_wait_hours"] = round(wait, 3)
            row[f"{stage.lower()}_process_hours"] = round(proc, 3)
            row[f"{stage.lower()}_exception_delay_hours"] = round(added, 3)
            row[f"{stage.lower()}_total_hours"] = round(wait + proc + added, 3)
            total += wait + proc + added
        row["tat_hours"] = round(total, 3)
        row["sla_breached"] = bool(total > sla)
        row["exception_count"] = int(sum(flags.values()))
        rows.append(row)
    return pd.DataFrame(rows)


def stage_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for stage in STAGES:
        s = stage.lower()
        rows.append({
            "stage": stage,
            "median_wait_hours": df[f"{s}_wait_hours"].median(),
            "median_process_hours": df[f"{s}_process_hours"].median(),
            "median_total_hours": df[f"{s}_total_hours"].median(),
            "p90_total_hours": df[f"{s}_total_hours"].quantile(0.90),
            "mean_share_of_tat_pct": (df[f"{s}_total_hours"] / df.tat_hours).mean() * 100,
            "median_hours_breached_cases": df.loc[df.sla_breached, f"{s}_total_hours"].median(),
            "median_hours_within_sla_cases": df.loc[~df.sla_breached, f"{s}_total_hours"].median(),
        })
    return pd.DataFrame(rows).round(3)


def main() -> None:
    df = simulate()
    stages = stage_summary(df)
    bottleneck = stages.loc[stages.mean_share_of_tat_pct.idxmax()]
    b_stage = str(bottleneck.stage).lower()

    sla_table = (df.groupby(["case_type", "priority"])
                 .agg(cases=("case_id", "count"), sla_hours=("sla_hours", "first"),
                      median_tat_hours=("tat_hours", "median"),
                      p90_tat_hours=("tat_hours", lambda s: s.quantile(0.90)),
                      breach_pct=("sla_breached", lambda s: s.mean() * 100))
                 .reset_index().round(2))

    exc_rows = []
    for name, (_, hit_stage, _) in EXCEPTIONS.items():
        col = f"exception_{name.lower().replace(' ', '_')}"
        with_exc, without = df[df[col]], df[~df[col]]
        exc_rows.append({
            "exception": name, "stage_hit": hit_stage,
            "cases": int(len(with_exc)),
            "case_share_pct": len(with_exc) / len(df) * 100,
            "breach_pct_with": with_exc.sla_breached.mean() * 100,
            "breach_pct_without": without.sla_breached.mean() * 100,
            "breach_lift_pp": (with_exc.sla_breached.mean()
                               - without.sla_breached.mean()) * 100,
            "median_tat_with_hours": with_exc.tat_hours.median(),
            "median_tat_without_hours": without.tat_hours.median(),
            "total_exception_delay_hours": df[f"{hit_stage.lower()}_exception_delay_hours"].sum(),
        })
    exceptions = pd.DataFrame(exc_rows).sort_values(
        "breach_lift_pp", ascending=False).round(2)
    top_exc = exceptions.iloc[0]
    top_exc_stage = str(top_exc.stage_hit).lower()

    # Counterfactuals on the same cases, one change at a time.
    tat_a = df.tat_hours - 0.25 * df[f"{b_stage}_wait_hours"]
    tat_b = df.tat_hours - 0.50 * df[f"{top_exc_stage}_exception_delay_hours"]
    breach = lambda tat: float((tat > df.sla_hours).mean() * 100)  # noqa: E731

    clean = df[df.exception_count == 0]
    summary = {
        "data_label": "SIMULATED fixed-seed synthetic data; no TwinLine data used",
        "seed": SEED, "cases": int(len(df)),
        "median_tat_hours": round(float(df.tat_hours.median()), 2),
        "p90_tat_hours": round(float(df.tat_hours.quantile(0.90)), 2),
        "sla_breach_pct": round(float(df.sla_breached.mean() * 100), 2),
        "cases_with_any_exception_pct": round(float((df.exception_count > 0).mean() * 100), 2),
        "breach_pct_no_exceptions": round(float(clean.sla_breached.mean() * 100), 2),
        "breach_pct_with_exceptions": round(
            float(df[df.exception_count > 0].sla_breached.mean() * 100), 2),
        "bottleneck_stage": str(bottleneck.stage),
        "bottleneck_mean_share_of_tat_pct": float(bottleneck.mean_share_of_tat_pct),
        "bottleneck_median_wait_hours": float(bottleneck.median_wait_hours),
        "bottleneck_median_process_hours": float(bottleneck.median_process_hours),
        "bottleneck_p90_total_hours": float(bottleneck.p90_total_hours),
        "top_exception": str(top_exc.exception),
        "top_exception_case_share_pct": float(top_exc.case_share_pct),
        "top_exception_breach_lift_pp": float(top_exc.breach_lift_pp),
        "counterfactual_cut_bottleneck_wait_25pct_breach_pct": round(breach(tat_a), 2),
        "counterfactual_cut_bottleneck_wait_25pct_median_tat_hours": round(float(tat_a.median()), 2),
        "counterfactual_halve_top_exception_delay_breach_pct": round(breach(tat_b), 2),
        "counterfactual_halve_top_exception_delay_median_tat_hours": round(float(tat_b.median()), 2),
    }

    df.to_csv(OUT / "simulated_cases.csv", index=False)
    stages.to_csv(OUT / "stage_summary.csv", index=False)
    sla_table.to_csv(OUT / "sla_by_type_priority.csv", index=False)
    exceptions.to_csv(OUT / "exception_summary.csv", index=False)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
    axes[0].barh(stages.stage, stages.median_wait_hours, color="#f59e0b", label="Median wait")
    axes[0].barh(stages.stage, stages.median_process_hours,
                 left=stages.median_wait_hours, color="#2563eb", label="Median process")
    axes[0].set_xlabel("Median hours")
    axes[0].set_title("Stage time: wait vs process (simulated)")
    axes[0].legend(fontsize=8, frameon=False)
    axes[0].invert_yaxis()
    breach_by_type = df.groupby("case_type").sla_breached.mean() * 100
    axes[1].bar(breach_by_type.index, breach_by_type.values, color="#b91c1c")
    axes[1].set_ylabel("SLA breach %")
    axes[1].set_title("SLA breach rate by case type (simulated)")
    axes[1].tick_params(axis="x", rotation=18)
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "bottleneck_and_sla.png", dpi=180)
    plt.close(fig)

    findings = f"""# Findings - Process Turnaround, Bottleneck & SLA Exceptions

> **Simulated data only** (fixed seed {SEED}, {len(df):,} synthetic cases).
> No TwinLine data was used; figures illustrate method.

## Headline
- Median turnaround: {summary['median_tat_hours']:.1f} hours; p90: {summary['p90_tat_hours']:.1f} hours.
- SLA breach rate: {summary['sla_breach_pct']:.1f}% overall - {summary['breach_pct_no_exceptions']:.1f}% for cases with no exception vs {summary['breach_pct_with_exceptions']:.1f}% with at least one ({summary['cases_with_any_exception_pct']:.1f}% of cases have an exception).

## Finding -> Action -> Impact
1. **Finding:** {bottleneck.stage} is the bottleneck at {bottleneck.mean_share_of_tat_pct:.1f}% of mean TAT share, and it is a waiting problem, not a working problem: median wait {bottleneck.median_wait_hours:.1f} hours vs median process {bottleneck.median_process_hours:.1f} hours (p90 stage total {bottleneck.p90_total_hours:.1f} hours).
   **Action:** Add approver delegation / queue cover and an ageing alert at {bottleneck.stage} before adding headcount to processing steps.
   **Impact (counterfactual on the same cases):** Cutting {bottleneck.stage} wait by 25% moves breach rate {summary['sla_breach_pct']:.1f}% -> {summary['counterfactual_cut_bottleneck_wait_25pct_breach_pct']:.1f}% and median TAT {summary['median_tat_hours']:.1f} -> {summary['counterfactual_cut_bottleneck_wait_25pct_median_tat_hours']:.1f} hours.
2. **Finding:** "{top_exc.exception}" is the most damaging exception: {top_exc.case_share_pct:.1f}% of cases, breach rate {top_exc.breach_pct_with:.1f}% with it vs {top_exc.breach_pct_without:.1f}% without ({top_exc.breach_lift_pp:+.1f} pp lift), median TAT {top_exc.median_tat_with_hours:.1f} vs {top_exc.median_tat_without_hours:.1f} hours.
   **Action:** Attack this exception at source (checklist / cover rota / input validation at the stage it hits: {top_exc.stage_hit}) and track its rate as a weekly KPI.
   **Impact (counterfactual on the same cases):** Halving its added delay moves breach rate {summary['sla_breach_pct']:.1f}% -> {summary['counterfactual_halve_top_exception_delay_breach_pct']:.1f}% and median TAT to {summary['counterfactual_halve_top_exception_delay_median_tat_hours']:.1f} hours.
3. **Finding:** Breaches concentrate where exceptions and tight SLAs overlap (see `outputs/sla_by_type_priority.csv`); clean cases breach at only {summary['breach_pct_no_exceptions']:.1f}%.
   **Action:** Report SLA by case type x priority with exception rate beside it, so a breach spike is diagnosed as demand, staffing, or exception quality within one review.
   **Impact:** Prevents the usual misdiagnosis of "team is slow" when the true driver is exception inflow - the gap here is {summary['breach_pct_with_exceptions'] - summary['breach_pct_no_exceptions']:.1f} pp.

## Caveats
Stage times, SLAs and exception rates are simulated. In live use, extract
stage timestamps from the workflow system, agree whether SLA clocks pause
while waiting on the customer, and validate exception coding before acting.
"""
    (BASE / "FINDINGS.md").write_text(findings)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
