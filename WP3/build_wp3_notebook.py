#!/usr/bin/env python3
"""
Builds and executes WP3/WP3_Data_Science_Modeling.ipynb using nbformat + nbclient,
synchronized 100% with the streamlined WP3 pipeline, WP3_Master_Technical_Document.md,
and WP1/WP2 schema conventions.
"""

from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

WP3_DIR = Path(__file__).resolve().parent
NB_PATH = WP3_DIR / "WP3_Data_Science_Modeling.ipynb"

nb = nbf.v4.new_notebook()
cells = []


def md(text: str):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))


def code(src: str):
    cells.append(nbf.v4.new_code_cell(src.strip()))


md("""
# Work Package 3 (WP3): Data Science Modeling & Clinical Decision Evaluation
## Predicting Prolonged Inpatient Stays for the 07:00 AM Discharge Worklist

**Course:** Data Analysis (UPM)  
**Team:** Andrea Brugnera, Jin fa Zheng  
**Decision Owners:** Director of Patient Flow & Head of Case Management, Finger Lakes Health System (17 hospitals, Rochester, NY)  
**Methodology:** **CRISP-DM** end-to-end, built on WP1 (`WP1/data/*.parquet`) and WP2 (`FCT_DAY1_WORKLIST`, `FCT_COMPLETED_STAY`, `DIM_DRG_RULER`).

---

### Executive Summary & Recommendation: `IMPROVE` (Controlled 90-Day Pilot in 4 Rochester Hubs)
- **Single Primary Model (`HistGradientBoosting` on 13 Day-1 Features):** Selected on 2019 Validation (`0.680` AUC, `48.9%` recall @ 30%), our model achieves **`0.634` AUC**, **`42.1%` prolonged-stay recall** (`9,664 / 22,944`), and **`53.7%` excess bed-day capture** on **94,132 unseen 2023 KPI-eligible stays** (vs. `30.0%` random and `39.2%` for `Simple Clinical Heuristic (from WP1 EDA)`).
- **Direct KPI & Financial Impact:** Under WP1's Base Case (`1.0` day saved per caught stay, `50%` bed refill), the model lowers the regional KPI from **`192.8` to `182.5` excess bed-days per 100 admissions** (`-10.3`, vs. WP1's Year-1 target of `176.9`) and delivers **+$9.37M/year net** (`95% CI: $9.13M–$9.62M`; `+$4.32M/year` lift over random). Under `Cash-Only` (`0%` refill), `34.2%` precision sits below the `53.3%` break-even bar (`-$2.02M/year`).
- **Why `IMPROVE`:** Launch a **90-day pilot in the 4 Rochester hub hospitals** (`76.2%` of stays, `89.3%` of excess bed-days, **+$7.51M/year** Base value) to connect WP2's missing Day-1 features (`lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby`) before scaling across all 17 hospitals.
""")

code("""
import json
from pathlib import Path
import pandas as pd
from IPython.display import Image, display

R = json.loads(Path("results/wp3_metrics.json").read_text())
sp = R["splits"]

split_rows = []
for label, key in [("2018 Train", "y2018"), ("2019 Validation", "y2019"), ("2023 Unseen Test", "y2023")]:
    s = sp[key]
    split_rows.append({
        "Split": label,
        "All Adult Stays (Day-1)": f"{s['all_stays']:,}",
        "All Prolonged %": f"{100*s['all_prolonged_rate']:.1f}%",
        "All Excess/100": f"{s['all_excess_per_100']:.1f}",
        "KPI-Eligible Stays": f"{s['kpi_stays']:,}",
        "KPI Prolonged %": f"{100*s['kpi_prolonged_rate']:.1f}%",
        "KPI Excess/100": f"{s['kpi_excess_per_100']:.1f}",
    })
print(f"Frozen 2017 NY Benchmark (DIM_DRG_RULER): {sp['ruler_2017_ny_cells']:,} DRG x Severity cells")
display(pd.DataFrame(split_rows))

lc = R["live_day1_all_stays_check"]
print(
    f"Live Day-1 Dilution Check (2023 all {lc['all_adult_stays_2023']:,} stays -> {lc['total_day1_flags_30pct']:,} flags = {lc['daily_day1_flags']:.1f}/day): "
    f"{lc['flags_on_non_kpi_stays']:,} flags on deaths/transfers, {lc['tp_kpi_caught']:,} KPI prolonged caught ({100*lc['kpi_recall_realized']:.1f}% recall), "
    f"Base Net = ${lc['net_base_paying_all_day1_flags']/1e6:+.2f}M/yr"
)
""")

md("""
---
## CRISP-DM Phases 1–3: Day-1 Data Understanding, 13-Feature Set & Anti-Leakage Rules

- **Target (`FCT_COMPLETED_STAY` joined to `DIM_DRG_RULER`):** `prolonged = 1` if `los > p75_used`, else `0`.
- **Schema Standardization & Missingness:** `emergency_department_indicator` is standardized across years (`'true'`/`'false'` in 2018–2019 vs. `'Y'`/`'N'` in 2023 → `'Y'`/`'N'`). Missing 3-digit ZIPs (`1,020` KPI stays in 2023) keep `"MISSING"` plus `is_missing_zip = 1`.
- **13 Clean Day-1 Features (`FCT_DAY1_WORKLIST` + `DIM_FACILITY` + `DIM_PATIENT` + `DIM_DRG_RULER`):**
  - *Administrative, Arrival & Demographic (8):* `permanent_facility_id`, `type_of_admission`, `emergency_department_indicator`, `payment_typology_1`, `age_group`, `gender`, `zip_code_3_digits`, `is_missing_zip`.
  - *Provisional Clinical Proxy (5):* `apr_mdc_code`, `apr_medical_surgical`, `apr_drg_code`, `apr_severity_of_illness_code`, `p75_used`.
- **Strictly Excluded:** `los`, `los_capped`, `patient_disposition`, `total_costs`, `kpi_eligible`, `excess_bed_days` (post-discharge leakage) and `race`, `ethnicity` (held out strictly for post-hoc fairness audit).
""")

code("""
du18 = R["data_understanding"]["train_2018_all"]
du23 = R["data_understanding"]["test_2023_kpi"]
prof_df = pd.DataFrame([
    {"Day-1 Input": "Age 70 or Older", "2018 Train": f"{100*du18['share_70plus']:.1f}%", "2023 Test": f"{100*du23['share_70plus']:.1f}%", "2023 Prolonged (Group vs Ref)": f"{100*du23['prolonged_rate_70plus']:.1f}% vs {100*du23['prolonged_rate_under50']:.1f}% (<50)"},
    {"Day-1 Input": "Unplanned (Emergency/Urgent)", "2018 Train": f"{100*du18['share_unplanned']:.1f}%", "2023 Test": f"{100*du23['share_unplanned']:.1f}%", "2023 Prolonged (Group vs Ref)": f"{100*du23['prolonged_rate_unplanned']:.1f}% vs {100*du23['prolonged_rate_elective']:.1f}% (Elective)"},
    {"Day-1 Input": "Medicare / Medicaid", "2018 Train": f"{100*du18['share_medicare']:.1f}% / {100*du18['share_medicaid']:.1f}%", "2023 Test": f"{100*du23['share_medicare']:.1f}% / {100*du23['share_medicaid']:.1f}%", "2023 Prolonged (Group vs Ref)": f"{100*du23['prolonged_rate_medicare_medicaid']:.1f}% vs {100*du23['prolonged_rate_commercial']:.1f}% (Commercial)"},
    {"Day-1 Input": "4 Rochester Hub Hospitals", "2018 Train": f"{100*du18['share_rochester_hub']:.1f}%", "2023 Test": f"{100*du23['share_rochester_hub']:.1f}%", "2023 Prolonged (Group vs Ref)": f"{100*du23['prolonged_rate_hub']:.1f}% vs {100*du23['prolonged_rate_community']:.1f}% (Community)"},
    {"Day-1 Input": "Missing 3-Digit ZIP", "2018 Train": f"{100*du18['share_missing_zip']:.1f}% ({du18['missing_zip_count']})", "2023 Test": f"{100*du23['share_missing_zip']:.1f}% ({du23['missing_zip_count']})", "2023 Prolonged (Group vs Ref)": "Retained via is_missing_zip = 1"},
])
display(prof_df)
""")

md("""
---
## CRISP-DM Phase 4 & 5: Candidate Models (2019 Val) & Unseen 2023 Test vs. WP1 Baseline
""")

code("""
rows = [
    {
        "Model / Benchmark": "Random 30% Flagging",
        "Val AUC": 0.500, "Val Rec@30%": "30.0%", "Val Prec@30%": "18.3%",
        "Test AUC": 0.500, "Test Rec@30%": "30.0%", "Test Prec@30%": "24.4%",
        "Post-KPI (Base)": f"{R['random_30_benchmark']['post_kpi_base']:.1f}",
        "Base Net ($/yr)": f"${R['random_30_benchmark']['net']['Base (1.0d, 50%)']/1e6:+.2f}M",
    },
    {
        "Model / Benchmark": "Admin/Demographics Control (No Diagnosis)",
        "Val AUC": round(R["admin_only_control"]["val"]["auc"], 3),
        "Val Rec@30%": f"{100*R['admin_only_control']['val']['recall_at_30']:.1f}%",
        "Val Prec@30%": f"{100*R['admin_only_control']['val']['precision_at_30']:.1f}%",
        "Test AUC": round(R["admin_only_control"]["test"]["auc"], 3),
        "Test Rec@30%": f"{100*R['admin_only_control']['test']['recall_at_30']:.1f}%",
        "Test Prec@30%": f"{100*R['admin_only_control']['test']['precision_at_30']:.1f}%",
        "Post-KPI (Base)": f"{R['admin_only_control']['test_post_kpi_base']:.1f}",
        "Base Net ($/yr)": f"${R['admin_only_control']['test_net_Base (1.0d, 50%)']/1e6:+.2f}M",
    },
]
for mname in ["Simple Clinical Heuristic (from WP1 EDA)", "Logistic Regression", "Random Forest", "HistGradientBoosting"]:
    m = R["models"][mname]
    rows.append({
        "Model / Benchmark": mname + (" [Selected]" if mname == "HistGradientBoosting" else ""),
        "Val AUC": round(m["val"]["auc"], 3),
        "Val Rec@30%": f"{100*m['val']['recall_at_30']:.1f}%",
        "Val Prec@30%": f"{100*m['val']['precision_at_30']:.1f}%",
        "Test AUC": round(m["test"]["auc"], 3),
        "Test Rec@30%": f"{100*m['test']['recall_at_30']:.1f}%",
        "Test Prec@30%": f"{100*m['test']['precision_at_30']:.1f}%",
        "Post-KPI (Base)": f"{m['test_post_kpi_base']:.1f}",
        "Base Net ($/yr)": f"${m['test_net_Base (1.0d, 50%)']/1e6:+.2f}M",
    })
display(pd.DataFrame(rows))

dec_c = pd.DataFrame(R["deciles_compact"]).copy()
dec_c["prolonged_rate"] = (100 * dec_c["prolonged_rate"]).map("{:.1f}%".format)
dec_c["excess_per_100"] = dec_c["excess_per_100"].map("{:.1f}".format)
dec_c["post_acute_rate"] = (100 * dec_c["post_acute_rate"]).map("{:.1f}%".format)
dec_c["cum_recall"] = (100 * dec_c["cum_recall"]).map("{:.1f}%".format)
dec_c["cum_excess_capture"] = (100 * dec_c["cum_excess_capture"]).map("{:.1f}%".format)
dec_c["cum_net_base"] = (dec_c["cum_net_base"] / 1e6).map("${:+.2f}M".format)
dec_c.columns = ["Risk Bucket", "Stays", "Prolonged Stays", "Prolonged %", "Excess/100", "Post-Acute % (H2)", "Cum Recall", "Cum Excess %", "Cum Base Net"]
display(dec_c)

display(Image(filename="figures/chart1_model_comparison.png", width=920))
display(Image(filename="figures/chart2_lift_and_calibration.png", width=920))
""")

md("""
---
## Business Translation, Explainability (H3 + Exact Grouped Shapley) & Fairness
""")

code("""
e = R["econ"]
hgb = R["models"]["HistGradientBoosting"]
sc_rows = []
for sname, sc in e["scenarios"].items():
    sc_rows.append({
        "WP1 Scenario": sname,
        "Days Saved / TP": sc["days_saved"],
        "Bed Refill": f"{100*sc['refill']:.0f}%",
        "FP Cost": f"${sc['fp_cost']:,.0f}",
        "FN Gross Cost": f"${sc['fn_missed_gross']:,.0f}",
        "FN / FP Ratio": f"{sc['fn_to_fp_ratio']:.1f}x",
        "Break-Even p*": f"{100*sc['break_even_prob']:.1f}%",
        "Selected HGB Net": f"${hgb[f'test_net_{sname}']/1e6:+.2f}M",
    })
display(pd.DataFrame(sc_rows))
display(Image(filename="figures/chart3_profit_and_error_costs.png", width=920))

print("Global True Grouped Permutation Importance (20,000 unseen 2023 KPI stays):")
gdf = pd.DataFrame(R["explainability"]["global_groups"]).copy()
gdf["imp_mean"] = gdf["imp_mean"].map("{:.4f}".format)
gdf["share_pct"] = gdf["share_pct"].map("{:.1f}%".format)
display(gdf[["group", "imp_mean", "share_pct"]])

fdf = pd.DataFrame(R["fairness"]["race"] + R["fairness"]["payer"][:2]).copy()
for c in ["base_prolonged_rate", "flag_rate", "recall_at_cutoff", "precision_at_cutoff"]:
    fdf[c] = (100 * fdf[c]).map("{:.1f}%".format)
fdf["excess_per_100"] = fdf["excess_per_100"].map("{:.1f}".format)
print("\\nPost-Hoc Fairness Check (race & ethnicity excluded from training):")
display(fdf)

for tag, key in [("Flagged High-Risk Patient", "local_high_risk"), ("Unflagged Low-Risk Patient", "local_low_risk")]:
    pt = R["explainability"][key]
    print(f"\\n{tag}: Baseline {100*pt['baseline_prob']:.1f}% -> Predicted {100*pt['pred_prob']:.1f}% (Sum check: {100*pt['sum_check_prob']:.1f}%)")
    print(f"  Profile: {pt['age_group']}, {pt['admission']} (ED={pt['ed_indicator']}), {pt['payer']}, {pt['facility']}, DRG {pt['drg']} ({pt['drg_desc']}) Sev {pt['severity']}")
    print(f"  Actual Outcome: LOS = {pt['actual_los']}d (P75 = {pt['p75_ruler']:.0f}d -> {pt['actual_excess']:.0f} excess days) -> {pt['disposition']}")
    display(pd.DataFrame(pt["contributions"]).round(2))

display(Image(filename="figures/chart4_explainability.png", width=920))
display(Image(filename="figures/chart5_fairness_and_drift.png", width=920))
""")

md("""
---
## Scalability, Uncertainty & Final Recommendation (`IMPROVE`)
""")

code("""
sc = R["scalability"]
print(f"Finger Lakes Retrain ({sc['fl_train_rows']:,} stays): {sc['fl_train_sec']:.2f} s | Daily 275 end-to-end (encode + score): {sc['fl_daily_e2e_ms']:.1f} ms")
print(f"NY Statewide Retrain ({sc['ny_2023_adult_rows']:,} stays): {sc['ny_train_sec']:.1f} s ({sc['ny_train_peak_mb']:.0f} MB peak RAM) | Daily 4,030 end-to-end: {sc['ny_daily_e2e_ms']:.1f} ms")

ci = R["bootstrap_ci_hgb"]
print(
    f"\\nSelected HistGradientBoosting 95% Bootstrap CI (200 resamples): "
    f"AUC [{ci['auc_ci'][0]:.3f}, {ci['auc_ci'][1]:.3f}] | "
    f"Rec@30% [{100*ci['rec30_ci'][0]:.1f}%, {100*ci['rec30_ci'][1]:.1f}%] | "
    f"Post-KPI [{ci['post_kpi_base_ci'][0]:.1f}, {ci['post_kpi_base_ci'][1]:.1f}] | "
    f"Base Net [${ci['net_base_ci'][0]/1e6:.2f}M, ${ci['net_base_ci'][1]/1e6:.2f}M]"
)
p4 = R["pilot_4_hospitals"]
print(f"4-Hospital Rochester Pilot ({', '.join(p4['facilities'])}): {100*p4['stays_share']:.1f}% stays, {100*p4['excess_share']:.1f}% excess days, Base Net = ${p4['net_base']/1e6:+.2f}M/yr")

display(Image(filename="figures/chart6_uncertainty_and_roadmap.png", width=920))
""")

nb["cells"] = cells
nbf.write(nb, NB_PATH)
print(f"Wrote {NB_PATH}, executing...")

client = NotebookClient(nb, timeout=180, kernel_name="python3", resources={"metadata": {"path": str(WP3_DIR)}})
client.execute()
nbf.write(nb, NB_PATH)
print(f"Executed and saved {NB_PATH} cleanly.")
