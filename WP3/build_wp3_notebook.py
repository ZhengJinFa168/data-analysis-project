"""
Generate and execute WP3_Data_Science_Modeling.ipynb cleanly,
synchronized 100% with results/wp3_metrics.json and figures/chart1..6.png.
"""

from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

WP3_DIR = Path("/Users/andreabrugnera/Documents/Andrea/UPM/Data Analysis/data-analysis-project/WP3")
NB_PATH = WP3_DIR / "WP3_Data_Science_Modeling.ipynb"


def md_cell(text: str):
    return nbf.v4.new_markdown_cell(text.strip() + "\n")


def code_cell(code: str):
    return nbf.v4.new_code_cell(code.strip() + "\n")


def build_notebook():
    nb = nbf.v4.new_notebook()
    cells = []

    cells.append(
        md_cell(
            """
# WP3 — Finger Lakes Prolonged Stay Risk Modeling (`FCT_DAY1_WORKLIST`)

This notebook summarizes the end-to-end CRISP-DM modeling pipeline (`train_and_evaluate_wp3.py`) that powers the Finger Lakes 07:00 AM discharge-planning worklist.

**Key methodological guardrails addressed in this revision:**
1. **Boundary transparency (`0.601–0.641` AUC interval):** Public SPARCS does not record Day-1 Emergency Department triage notes, and `apr_drg_code` / `apr_severity_of_illness_code` are coded at discharge (where severity increases alongside in-hospital complications). We report both the **Strict Day-1 Lower Bound** (8 admission/arrival fields, zero diagnosis) and the **Discharge-DRG Upper Bound** (13 fields including discharge DRG/Severity as a clinical complexity proxy).
2. **Two-stage chronological training (`2018 -> 2019`, then `2018+2019 -> 2023`):** Candidate models are compared on `2019` Validation (`107,157` KPI stays, trained on `2018`). After selection, models are refit on combined `2018 + 2019` (`223,694` adult stays) before scoring unseen `2023` Test (`94,132` KPI stays / `99,880` all adult stays) once.
3. **Incremental model lift vs. random 30% (`+$3.12M to +$4.57M/year` Base):** Flagging 30% of stays randomly already yields `+$5.05M/year` under WP1 Base Case assumptions (`1.0d` saved, `50%` bed backfill). We foreground the model's incremental lift over random alongside total program net (`+$8.17M to +$9.62M/year`).
4. **Statistical-only bootstrap intervals & scenario range (`-$2.31M` to `+$25.95M`):** Bootstrap `95% CI` is reported strictly for `AUC` and `Recall@30%`, never for projected dollar amounts.
5. **Recommendation (`IMPROVE`):** WP1's Year-1 H1 target (`>=65%` recall @ 30%) is **not met** (`38.8%–42.8%`). Launch a **90-day 4-hospital Rochester hub pilot** (`76.2%` of stays, `89.3%` of excess days) ingesting live Day-1 ED text, `lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby`.
            """
        )
    )

    cells.append(
        code_cell(
            """
import json
from pathlib import Path
import pandas as pd
from IPython.display import display, Image

WP3_DIR = Path(".")
metrics = json.loads((WP3_DIR / "results" / "wp3_metrics.json").read_text())
print("Loaded metrics keys:", list(metrics.keys()))
            """
        )
    )

    cells.append(
        md_cell(
            """
## 1. Chronological Splits & Frozen 2017 NY Ruler (`DIM_DRG_RULER`)
`2017` NY Statewide cell P75 benchmarks (`1,020` cells) remain strictly frozen. Years `2020–2022` are excluded because of COVID-19 disruption.
            """
        )
    )

    cells.append(
        code_cell(
            """
s = metrics["splits"]
print(f"Frozen 2017 NY Statewide Ruler cells: {s['ruler_2017_ny_cells']:,}")

split_rows = []
labels = [
    ("y2018", "2018 Validation Train"),
    ("y2019", "2019 Validation"),
    ("y2018_19_refit", "2018+2019 Final Refit"),
    ("y2023", "2023 Unseen Test"),
]
for key, label in labels:
    d = s[key]
    split_rows.append({
        "Split": label,
        "All Adult Stays": f"{d['all_stays']:,}",
        "All Prolonged %": f"{d['all_prolonged_rate']*100:.1f}%",
        "All Excess / 100": f"{d['all_excess_per_100']:.1f}",
        "KPI Stays": f"{d['kpi_stays']:,}",
        "KPI Prolonged %": f"{d['kpi_prolonged_rate']*100:.1f}%",
        "KPI Excess / 100": f"{d['kpi_excess_per_100']:.1f}",
    })
display(pd.DataFrame(split_rows))
            """
        )
    )

    cells.append(
        md_cell(
            """
## 2. Data Understanding (`2018–2019` Train vs. `2023` Unseen Test)
Demographic, arrival, payer, and site distributions remain consistent, while baseline prolonged burden increased from `18.9%` (`116.6` excess days/100) to `24.4%` (`192.8` excess days/100) post-COVID.
            """
        )
    )

    cells.append(
        code_cell(
            """
du_tr = metrics["data_understanding"]["train_2018_19_all"]
du_te = metrics["data_understanding"]["test_2023_kpi"]

du_table = pd.DataFrame([
    {"Signal": "Age 70+ share", "2018-19 All": f"{du_tr['share_70plus']*100:.1f}%", "2023 KPI": f"{du_te['share_70plus']*100:.1f}%"},
    {"Signal": "Unplanned admission share", "2018-19 All": f"{du_tr['share_unplanned']*100:.1f}%", "2023 KPI": f"{du_te['share_unplanned']*100:.1f}%"},
    {"Signal": "ED arrival share", "2018-19 All": f"{du_tr['share_ed_arrival']*100:.1f}%", "2023 KPI": f"{du_te['share_ed_arrival']*100:.1f}%"},
    {"Signal": "Medicare payer share", "2018-19 All": f"{du_tr['share_medicare']*100:.1f}%", "2023 KPI": f"{du_te['share_medicare']*100:.1f}%"},
    {"Signal": "Medicaid payer share", "2018-19 All": f"{du_tr['share_medicaid']*100:.1f}%", "2023 KPI": f"{du_te['share_medicaid']*100:.1f}%"},
    {"Signal": "4 Rochester Hubs share", "2018-19 All": f"{du_tr['share_rochester_hub']*100:.1f}%", "2023 KPI": f"{du_te['share_rochester_hub']*100:.1f}%"},
    {"Signal": "Missing 3-digit ZIP", "2018-19 All": f"{du_tr['share_missing_zip']*100:.1f}% ({du_tr['missing_zip_count']:,})", "2023 KPI": f"{du_te['share_missing_zip']*100:.1f}% ({du_te['missing_zip_count']:,})"},
])
display(du_table)
            """
        )
    )

    cells.append(
        md_cell(
            """
## 3. Model Selection (`2019` Val) & Final Evaluation (`2023` Test, Refit on `2018+2019`)
Notice how statistical bootstrap `95% CI` covers `AUC` and `Recall@30%` only. Dollar net lift over random (`+$5.05M/yr` Base) is shown separately.
            """
        )
    )

    cells.append(
        code_cell(
            """
rows = []
r30 = metrics["random_30_benchmark"]
rows.append({
    "Model": "Random 30% Benchmark",
    "2019 Val AUC": "0.500",
    "2023 Test AUC": "0.500",
    "2023 Rec@30%": "30.0%",
    "2023 Prec@30%": "24.4%",
    "TP Caught": f"{r30['tp']:,}",
    "Base Lift vs Rand": "$0.00M",
    "Base Total Net": f"+${r30['net']['Base (1.0d, 50%)']/1e6:.2f}M",
})

entries = [
    ("Lower Bound HGB (8 Day-1 fields, no diag)", metrics["lower_bound_admin"]),
    ("Simple Clinical Heuristic (WP1 EDA)", metrics["models"]["Simple Clinical Heuristic (from WP1 EDA)"]),
    ("Logistic Regression", metrics["models"]["Logistic Regression"]),
    ("Random Forest", metrics["models"]["Random Forest"]),
    ("Upper Bound HGB (+ Discharge DRG/Sev Proxy)", metrics["models"]["HistGradientBoosting"]),
]
for name, d in entries:
    rows.append({
        "Model": name,
        "2019 Val AUC": f"{d['val']['auc']:.3f}",
        "2023 Test AUC": f"{d['test']['auc']:.3f}",
        "2023 Rec@30%": f"{d['test']['recall_at_30']*100:.1f}%",
        "2023 Prec@30%": f"{d['test']['precision_at_30']*100:.1f}%",
        "TP Caught": f"{d['test']['tp']:,}",
        "Base Lift vs Rand": f"+${d['test_lift_net_Base (1.0d, 50%)']/1e6:.2f}M",
        "Base Total Net": f"+${d['test_net_Base (1.0d, 50%)']/1e6:.2f}M",
    })
display(pd.DataFrame(rows))

bci = metrics["bootstrap_stat_ci"]
print("Lower Bound 95% Statistical CI:", bci["lower_bound_admin"])
print("Upper Bound 95% Statistical CI:", bci["upper_bound_hgb"])

display(Image(filename=str(WP3_DIR / "figures" / "chart1_model_comparison.png"), width=900))
            """
        )
    )

    cells.append(
        md_cell(
            """
## 4. Decile Risk Concentration & H2 Post-Acute Check
Decile 1 holds `476.3` excess days per 100 stays and `55.3%` post-acute transfers (`52.5%` across top 30% vs. `29.0%` in bottom 30%), supporting prioritized social-work triage.
            """
        )
    )

    cells.append(
        code_cell(
            """
dec_rows = []
for b in metrics["deciles_compact"]:
    dec_rows.append({
        "Bucket": b["bucket"],
        "Stays": f"{b['stays']:,}",
        "Prolonged %": f"{b['prolonged_rate']*100:.1f}%",
        "Excess / 100": f"{b['excess_per_100']:.1f}",
        "Post-Acute %": f"{b['post_acute_rate']*100:.1f}%",
        "Cum Recall": f"{b['cum_recall']*100:.1f}%",
        "Cum Excess Cap": f"{b['cum_excess_capture']*100:.1f}%",
        "Cum Base Lift vs Rand": f"+${b['cum_lift_vs_random_base']/1e6:.2f}M",
        "Cum Base Total Net": f"+${b['cum_net_base']/1e6:.2f}M",
    })
display(pd.DataFrame(dec_rows))
display(Image(filename=str(WP3_DIR / "figures" / "chart2_lift_and_calibration.png"), width=900))
            """
        )
    )

    cells.append(
        md_cell(
            """
## 5. Error Costs, Live Day-1 Dilution & 4-Scenario Sensitivity (`-$2.31M` to `+$25.95M`)
At 07:00 AM, flagging 30% across all `99,880` adult admissions (`82.1` flags/day) includes `~2,029–2,084` stays whose final DRG falls outside KPI cells.
            """
        )
    )

    cells.append(
        code_cell(
            """
dil = metrics["live_day1_all_stays_check"]
for key in ("lower_bound", "upper_bound"):
    d = dil[key]
    print(
        f"{key}: All stays={d['all_adult_stays_2023']:,}, Flags={d['total_day1_flags_30pct']:,} "
        f"({d['daily_day1_flags']:.1f}/day), Non-KPI flags={d['flags_on_non_kpi_stays']:,}, "
        f"Realized KPI recall={d['kpi_recall_realized']*100:.1f}%, "
        f"Base Lift=+${d['lift_vs_random_base']/1e6:.2f}M (Total=+${d['net_base_paying_all_day1_flags']/1e6:.2f}M)"
    )

lb = metrics["lower_bound_admin"]
ub = metrics["models"]["HistGradientBoosting"]
scen_keys = [
    ("Cash-Only (0% refill)", "Cash-Only (1.0d, 0%)"),
    ("Conservative (0.5d, 25%)", "Conservative (0.5d, 25%)"),
    ("Base (1.0d, 50%)", "Base Case (1.0d, 50%)"),
    ("Optimistic (1.5d, 75%)", "Optimistic (1.5d, 75%)"),
]
scen_rows = []
for sk, label in scen_keys:
    scen_rows.append({
        "Scenario": label,
        "Random 30% Total": f"${r30['net'][sk]/1e6:+.2f}M",
        "LB Lift vs Rand": f"${lb[f'test_lift_net_{sk}']/1e6:+.2f}M",
        "LB Total Net": f"${lb[f'test_net_{sk}']/1e6:+.2f}M",
        "UB Lift vs Rand": f"${ub[f'test_lift_net_{sk}']/1e6:+.2f}M",
        "UB Total Net": f"${ub[f'test_net_{sk}']/1e6:+.2f}M",
    })
display(pd.DataFrame(scen_rows))
display(Image(filename=str(WP3_DIR / "figures" / "chart3_profit_and_error_costs.png"), width=900))
            """
        )
    )

    cells.append(
        md_cell(
            """
## 6. Explainability (Global Proxy Breakdown & Local Shapley Cases)
- **`Discharge-Coded DRG & Severity (Proxy)` drives `42.8%`** of Upper-Bound `ΔAUC`, showing why true Day-1 ED free-text integration is essential during the pilot.
- **Hospital Identity (`18.4%`)** is **consistent with WP1 H3**: both site-level discharge practices and unmeasured tertiary complexity at the regional hubs play a role.
            """
        )
    )

    cells.append(
        code_cell(
            """
exp = metrics["explainability"]
display(pd.DataFrame(exp["global_groups"]))
print("High-risk example:", exp["local_high_risk"])
print("Low-risk example:", exp["local_low_risk"])
display(Image(filename=str(WP3_DIR / "figures" / "chart4_explainability.png"), width=900))
            """
        )
    )

    cells.append(
        md_cell(
            """
## 7. Descriptive Subgroup Monitoring & Statewide Scalability
Descriptive race comparisons show higher prolonged burden (`28.0%`, `287.6`/100) receiving higher top-30% flag rates (`35.7%`, `47.2%` recall) for Black/African American stays, showing **no descriptive sign of racial under-flagging**. Medicaid stays show elevated excess days (`212.1`/100) alongside lower flag rates (`24.6%`, `38.7%` recall) because SPARCS lacks housing and Day-1 social indicators.
            """
        )
    )

    cells.append(
        code_cell(
            """
fair = metrics["fairness"]
print("Race breakdown:")
display(pd.DataFrame(fair["race"]))
print("Payer breakdown:")
display(pd.DataFrame(fair["payer"]))

sc = metrics["scalability"]
print(
    f"Finger Lakes refit ({sc['fl_refit_rows']:,} rows): {sc['fl_refit_sec']:.2f}s train | "
    f"{sc['fl_daily_rows']} stays/day -> {sc['fl_daily_e2e_ms']:.1f} ms E2E"
)
print(
    f"NY Statewide ({sc['ny_2023_adult_rows']:,} train rows): {sc['ny_train_sec']:.1f}s ({sc['ny_train_peak_mb']:.0f} MB RAM) | "
    f"{sc['ny_daily_rows']} stays/day -> {sc['ny_daily_e2e_ms']:.1f} ms E2E"
)
display(Image(filename=str(WP3_DIR / "figures" / "chart5_fairness_and_drift.png"), width=900))
            """
        )
    )

    cells.append(
        md_cell(
            """
## 8. Final Decision (`IMPROVE`) & 90-Day 4-Hub Pilot
WP1 H1 (`>=65%` recall @ 30%) is **not met** (`38.8%–42.8%`). Launch the focused **4-hospital Rochester hub pilot** (`76.2%` of stays, `89.3%` of excess days) ingesting live Day-1 ED text, `lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby`, while measuring empirical bed backfill (`%`) and LOS reduction (`FCT_COMPLETED_STAY`).
            """
        )
    )

    cells.append(
        code_cell(
            """
p4 = metrics["pilot_4_hospitals"]
print(
    f"4 Hubs: stays share={p4['stays_share']*100:.1f}%, excess share={p4['excess_share']*100:.1f}% | "
    f"Random Base=+${p4['random_30_net_base']/1e6:.2f}M | "
    f"LB Lift=+${p4['lift_base_lower']/1e6:.2f}M (Tot +${p4['net_base_lower']/1e6:.2f}M, Rec {p4['eval_lower_30']['recall_at_30']*100:.1f}%) | "
    f"UB Lift=+${p4['lift_base_upper']/1e6:.2f}M (Tot +${p4['net_base_upper']/1e6:.2f}M, Rec {p4['eval_upper_30']['recall_at_30']*100:.1f}%)"
)
display(Image(filename=str(WP3_DIR / "figures" / "chart6_uncertainty_and_roadmap.png"), width=900))
            """
        )
    )

    nb["cells"] = cells
    nbf.write(nb, NB_PATH)
    print(f"Wrote notebook template: {NB_PATH}")

    client = NotebookClient(
        nb,
        timeout=180,
        kernel_name="python3",
        resources={"metadata": {"path": str(WP3_DIR)}},
    )
    client.execute()
    nbf.write(nb, NB_PATH)
    print(f"Executed and saved notebook successfully: {NB_PATH}")


if __name__ == "__main__":
    build_notebook()
