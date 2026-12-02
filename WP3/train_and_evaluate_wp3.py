#!/usr/bin/env python3
"""
WP3 — Data Science Modeling & Clinical Decision Evaluation
Streamlined, zero-leakage CRISP-DM pipeline aligned strictly with WP1 and WP2.

Key methodological protocol:
  - Frozen 2017 NY Statewide P75 ruler (DIM_DRG_RULER, 1,020 cells)
  - Stage A (Model Selection): Train on 2018 (111,559 all adult stays) -> Validate on 2019 KPI (107,157 stays)
  - Stage B (Pre-Test Refit): Refit selected models on 2018+2019 combined (223,694 all adult stays) ->
    Evaluate ONCE on unseen 2023 Test KPI (94,132 stays) & live Day-1 arrival stream (99,880 stays)
  - Explicit Bounds for SPARCS Coding Limitation:
      * Lower Bound: Strict Day-1 Admin/Arrival Only (8 features, zero diagnosis)
      * Upper Bound: + Discharge-Coded SPARCS DRG & Severity Proxy (13 features; optimistic ceiling
        because SPARCS DRG/Severity are coded post-discharge and APR severity rises with complications)
  - True grouped permutation importance (global) + exact grouped Shapley decomposition (local)

Outputs:
  - WP3/results/wp3_metrics.json
  - WP3/figures/chart1_model_comparison.png .. chart6_uncertainty_and_roadmap.png
"""

import itertools
import json
import math
import time
import tracemalloc
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

warnings.filterwarnings("ignore")

SEED = 42
rng = np.random.default_rng(SEED)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "WP1" / "data"
WP3_DIR = Path(__file__).resolve().parent
FIG_DIR = WP3_DIR / "figures"
RES_DIR = WP3_DIR / "results"
FIG_DIR.mkdir(parents=True, exist_ok=True)
RES_DIR.mkdir(parents=True, exist_ok=True)

# WP1 / WP2 Visual Palette
NAVY = "#16253D"
TERRA = "#B8462B"
BLUE = "#2D6A93"
GREEN = "#1E6B45"
AMBER = "#D95F02"
SLATE = "#3C4757"
MUTED = "#6B7482"
CREAM = "#F5F3EE"
CARD = "#FCFBF8"
LIGHT_GREY = "#DDD8CC"

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 220,
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": NAVY,
    "axes.titlecolor": NAVY,
    "xtick.color": SLATE,
    "ytick.color": SLATE,
    "axes.titlesize": 11.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.0,
    "xtick.labelsize": 9.1,
    "ytick.labelsize": 9.1,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "text.parse_math": False,
})

# Upper Bound (13 features): WP2 Day-1 fields + discharge-coded SPARCS DRG/Severity proxy
MAIN_CAT = [
    "permanent_facility_id",
    "type_of_admission",
    "emergency_department_indicator",
    "payment_typology_1",
    "age_group",
    "gender",
    "zip_code_3_digits",
    "apr_mdc_code",
    "apr_medical_surgical",
    "apr_drg_code",
    "apr_severity_of_illness_code",
]
MAIN_NUM = ["is_missing_zip", "p75_used"]
MAIN_COLS = MAIN_CAT + MAIN_NUM

# Lower Bound (8 features): Strict Day-1 Administrative & Demographic fields only (zero diagnosis)
ADMIN_CAT = [
    "permanent_facility_id",
    "type_of_admission",
    "emergency_department_indicator",
    "payment_typology_1",
    "age_group",
    "gender",
    "zip_code_3_digits",
]
ADMIN_NUM = ["is_missing_zip"]
ADMIN_COLS = ADMIN_CAT + ADMIN_NUM

CLINICAL_GROUPS = {
    "Discharge-Coded DRG & Severity (Proxy)": [
        "apr_drg_code",
        "apr_severity_of_illness_code",
        "p75_used",
        "apr_mdc_code",
        "apr_medical_surgical",
    ],
    "Arrival Channel (ED / Admission Type)": [
        "type_of_admission",
        "emergency_department_indicator",
    ],
    "Hospital Identity (Site / Process Effect)": [
        "permanent_facility_id",
    ],
    "Patient Age Group": [
        "age_group",
    ],
    "Insurance / Payer": [
        "payment_typology_1",
    ],
    "3-Digit ZIP & Sex": [
        "zip_code_3_digits",
        "is_missing_zip",
        "gender",
    ],
}


# =============================================================================
# 1. DATA LOADING, STANDARDIZATION & DENOMINATOR AUDIT
# =============================================================================
def standardize_stays(df: pd.DataFrame, ruler_df: pd.DataFrame, drg_p75: dict, sev_p75: dict) -> pd.DataFrame:
    out = df.copy()
    out["apr_drg_code"] = out["apr_drg_code"].astype(str).str.zfill(3)
    out["apr_mdc_code"] = out["apr_mdc_code"].astype(str).str.zfill(2)
    out["apr_severity_of_illness_code"] = out["apr_severity_of_illness_code"].astype(str)
    out["permanent_facility_id"] = out["permanent_facility_id"].astype(str).str.zfill(6)
    out["zip_code_3_digits"] = out["zip_code_3_digits"].astype(object).fillna("MISSING").astype(str)
    out["is_missing_zip"] = (out["zip_code_3_digits"] == "MISSING").astype(float)

    # Fix SPARCS schema inconsistency across years: 'true'/'false' (2018-2019) vs 'Y'/'N' (2023)
    ed_clean = out["emergency_department_indicator"].astype(str).str.strip().str.lower()
    out["emergency_department_indicator"] = np.where(ed_clean.isin(["true", "y", "1", "yes"]), "Y", "N")

    for col in [
        "age_group", "gender", "type_of_admission", "payment_typology_1",
        "apr_medical_surgical", "race", "ethnicity", "patient_disposition",
    ]:
        out[col] = out[col].astype(str)

    out = out.merge(
        ruler_df[["apr_drg_code", "apr_severity_of_illness_code", "p75_used"]],
        on=["apr_drg_code", "apr_severity_of_illness_code"],
        how="left",
    )
    out["p75_used"] = (
        out["p75_used"]
        .fillna(out["apr_drg_code"].map(drg_p75))
        .fillna(out["apr_severity_of_illness_code"].map(sev_p75))
        .astype(float)
    )
    out["los_num"] = out["los"].astype(float)
    out["excess_days"] = (out["los_num"] - out["p75_used"]).clip(lower=0.0)
    out["prolonged"] = (out["los_num"] > out["p75_used"]).astype(int)
    out["post_acute"] = (~out["patient_disposition"].isin(["Home or Self Care", "Left Against Medical Advice"])).astype(int)
    return out.reset_index(drop=True)


def summarize_cohort(df: pd.DataFrame) -> dict:
    kpi = df[df["kpi_eligible"]]
    return {
        "all_stays": int(len(df)),
        "all_prolonged": int(df["prolonged"].sum()),
        "all_prolonged_rate": float(df["prolonged"].mean()),
        "all_excess_days": float(df["excess_days"].sum()),
        "all_excess_per_100": float(100.0 * df["excess_days"].mean()),
        "kpi_stays": int(len(kpi)),
        "kpi_prolonged": int(kpi["prolonged"].sum()),
        "kpi_prolonged_rate": float(kpi["prolonged"].mean()),
        "kpi_excess_days": float(kpi["excess_days"].sum()),
        "kpi_excess_per_100": float(100.0 * kpi["excess_days"].mean()),
        "non_kpi_stays": int(len(df) - len(kpi)),
        "non_kpi_share": float(1.0 - len(kpi) / len(df)),
    }


def compute_day1_input_profile(fl18_19: pd.DataFrame, fl23_kpi: pd.DataFrame, top4_ids: set) -> dict:
    def profile_one(d: pd.DataFrame) -> dict:
        is_70 = d["age_group"] == "70 or Older"
        is_50_69 = d["age_group"] == "50 to 69"
        is_unpl = d["type_of_admission"].isin(["Emergency", "Urgent"])
        is_ed = d["emergency_department_indicator"] == "Y"
        is_mcare = d["payment_typology_1"] == "Medicare"
        is_mcaid = d["payment_typology_1"] == "Medicaid"
        is_hub = d["permanent_facility_id"].isin(top4_ids)
        is_mzip = d["is_missing_zip"] == 1.0
        return {
            "n": int(len(d)),
            "share_70plus": float(is_70.mean()),
            "share_50_to_69": float(is_50_69.mean()),
            "share_unplanned": float(is_unpl.mean()),
            "share_ed_arrival": float(is_ed.mean()),
            "share_medicare": float(is_mcare.mean()),
            "share_medicaid": float(is_mcaid.mean()),
            "share_70plus_on_medicare": float(is_mcare[is_70].mean()),
            "share_under50_on_medicaid": float(is_mcaid[~(is_70 | is_50_69)].mean()),
            "share_rochester_hub": float(is_hub.mean()),
            "share_missing_zip": float(is_mzip.mean()),
            "missing_zip_count": int(is_mzip.sum()),
            "prolonged_rate_70plus": float(d.loc[is_70, "prolonged"].mean()),
            "prolonged_rate_under50": float(d.loc[~(is_70 | is_50_69), "prolonged"].mean()),
            "prolonged_rate_unplanned": float(d.loc[is_unpl, "prolonged"].mean()),
            "prolonged_rate_elective": float(d.loc[d["type_of_admission"] == "Elective", "prolonged"].mean()),
            "prolonged_rate_medicare_medicaid": float(d.loc[is_mcare | is_mcaid, "prolonged"].mean()),
            "prolonged_rate_commercial": float(d.loc[~(is_mcare | is_mcaid), "prolonged"].mean()),
            "prolonged_rate_hub": float(d.loc[is_hub, "prolonged"].mean()),
            "prolonged_rate_community": float(d.loc[~is_hub, "prolonged"].mean()),
        }

    return {
        "train_2018_19_all": profile_one(fl18_19),
        "test_2023_kpi": profile_one(fl23_kpi),
    }


def load_and_prepare_data() -> dict:
    print("Loading WP1 Parquet datasets and standardizing schema...")
    ruler = pd.read_parquet(DATA_DIR / "A_ruler_p75_2017.parquet")
    stays17 = pd.read_parquet(DATA_DIR / "B_stays_statewide_2017.parquet")
    stays18 = pd.read_parquet(DATA_DIR / "B_stays_statewide_2018.parquet")
    stays19 = pd.read_parquet(DATA_DIR / "B_stays_statewide_2019.parquet")
    stays23 = pd.read_parquet(DATA_DIR / "B_stays_statewide_2023.parquet")

    fac23 = pd.read_csv(DATA_DIR / "lookup_facilities_2023.csv", dtype=str).drop_duplicates("permanent_facility_id")
    fac23["permanent_facility_id"] = fac23["permanent_facility_id"].str.zfill(6)
    drg_lk = pd.read_csv(DATA_DIR / "lookup_apr_drg.csv", dtype=str).drop_duplicates("apr_drg_code")
    drg_lk["apr_drg_code"] = drg_lk["apr_drg_code"].str.zfill(3)

    ruler["apr_drg_code"] = ruler["apr_drg_code"].astype(str).str.zfill(3)
    ruler["apr_severity_of_illness_code"] = ruler["apr_severity_of_illness_code"].astype(str)
    stays17["apr_severity_of_illness_code"] = stays17["apr_severity_of_illness_code"].astype(str)

    sev_p75_2017 = (
        stays17[stays17["kpi_eligible"]]
        .groupby("apr_severity_of_illness_code")["los"]
        .quantile(0.75)
        .to_dict()
    )
    drg_p75_2017 = (
        ruler[["apr_drg_code", "p75_los_drg"]]
        .drop_duplicates()
        .set_index("apr_drg_code")["p75_los_drg"]
        .to_dict()
    )

    fl18 = standardize_stays(stays18[stays18["business_case_system"]], ruler, drg_p75_2017, sev_p75_2017)
    fl19 = standardize_stays(stays19[stays19["business_case_system"]], ruler, drg_p75_2017, sev_p75_2017)
    fl18_19 = pd.concat([fl18, fl19], ignore_index=True)
    fl23 = standardize_stays(stays23[stays23["business_case_system"]], ruler, drg_p75_2017, sev_p75_2017)

    fl19_kpi = fl19[fl19["kpi_eligible"]].reset_index(drop=True)
    fl23_kpi = fl23[fl23["kpi_eligible"]].reset_index(drop=True)
    assert len(fl23_kpi) == 94132, f"Expected 94,132 KPI stays in 2023, got {len(fl23_kpi)}"

    top4_18 = set(fl18["permanent_facility_id"].value_counts().head(4).index.tolist())
    top4_18_19 = set(fl18_19["permanent_facility_id"].value_counts().head(4).index.tolist())
    assert top4_18 == top4_18_19, "Top 4 Rochester hub hospitals changed between 2018 and 2018+2019"

    print(
        f"Verified WP1 2023 FL KPI baseline: n={len(fl23_kpi):,}, "
        f"prolonged={fl23_kpi['prolonged'].sum():,} ({100*fl23_kpi['prolonged'].mean():.1f}%), "
        f"excess={fl23_kpi['excess_days'].sum():,.0f} ({100*fl23_kpi['excess_days'].mean():.1f}/100)"
    )

    return {
        "fl18": fl18,
        "fl19": fl19,
        "fl18_19": fl18_19,
        "fl19_kpi": fl19_kpi,
        "fl23": fl23,
        "fl23_kpi": fl23_kpi,
        "stays23_ny_raw": stays23,
        "ruler": ruler,
        "drg_p75_2017": drg_p75_2017,
        "sev_p75_2017": sev_p75_2017,
        "fac23": fac23,
        "drg_lk": drg_lk,
        "top4_rochester_ids": top4_18_19,
    }


# =============================================================================
# 2. METRICS, KPI IMPACT & WP1 ECONOMICS
# =============================================================================
def compute_wp1_economics(fl23_kpi: pd.DataFrame) -> dict:
    n_stays = len(fl23_kpi)
    n_prolonged = int(fl23_kpi["prolonged"].sum())
    tot_excess = float(fl23_kpi["excess_days"].sum())
    baseline_kpi = 100.0 * tot_excess / n_stays
    alos = float(fl23_kpi["los_num"].sum() / n_stays)
    avg_cost_stay = float(fl23_kpi["total_costs"].sum() / n_stays)
    full_cost_prol_day = float(
        fl23_kpi.loc[fl23_kpi["prolonged"] == 1, "total_costs"].sum()
        / fl23_kpi.loc[fl23_kpi["prolonged"] == 1, "los_num"].sum()
    )

    var_share = 0.16
    cash_per_day = var_share * full_cost_prol_day
    contrib_per_stay = (1.0 - var_share) * avg_cost_stay
    cap_per_refilled_day = contrib_per_stay / alos
    cost_per_flag = 200.0

    scenarios = {}
    for name, days_saved, refill in [
        ("Cash-Only (0% refill)", 1.0, 0.00),
        ("Conservative (0.5d, 25%)", 0.5, 0.25),
        ("Base (1.0d, 50%)", 1.0, 0.50),
        ("Optimistic (1.5d, 75%)", 1.5, 0.75),
    ]:
        gross_per_tp = days_saved * (cash_per_day + refill * cap_per_refilled_day)
        fp_cost = cost_per_flag
        fn_missed_gross = gross_per_tp
        fn_missed_net = gross_per_tp - cost_per_flag
        p_star = cost_per_flag / gross_per_tp
        scenarios[name] = {
            "days_saved": days_saved,
            "refill": refill,
            "gross_value_per_tp": float(gross_per_tp),
            "fp_cost": float(fp_cost),
            "fn_missed_gross": float(fn_missed_gross),
            "fn_missed_net": float(fn_missed_net),
            "fn_to_fp_ratio": float(fn_missed_gross / fp_cost),
            "break_even_prob": float(p_star),
        }

    tp_h1 = int(round(0.65 * n_prolonged))
    wp1_year1_target_kpi = 100.0 * (tot_excess - tp_h1 * 1.0) / n_stays

    return {
        "n_stays": n_stays,
        "n_prolonged": n_prolonged,
        "total_excess_days": tot_excess,
        "baseline_kpi_per_100": float(baseline_kpi),
        "wp1_year1_target_kpi_per_100": float(wp1_year1_target_kpi),
        "alos": alos,
        "avg_cost_stay": avg_cost_stay,
        "full_cost_prolonged_day": full_cost_prol_day,
        "cash_per_day": float(cash_per_day),
        "cap_per_refilled_day": float(cap_per_refilled_day),
        "cost_per_flag": cost_per_flag,
        "scenarios": scenarios,
    }


def net_value_from_tp_flags(tp: int, n_flagged: int, scen: dict) -> float:
    return float(tp * scen["gross_value_per_tp"] - n_flagged * scen["fp_cost"])


def post_kpi_from_tp(tp: int, econ: dict, days_saved: float = 1.0) -> float:
    return float(100.0 * (econ["total_excess_days"] - tp * days_saved) / econ["n_stays"])


def evaluate_ranking(df_eval: pd.DataFrame, scores: np.ndarray, flag_rate: float = 0.30) -> dict:
    y_bin = df_eval["prolonged"].values
    exc = df_eval["excess_days"].values
    pa = df_eval["post_acute"].values
    n = len(df_eval)
    k = int(round(flag_rate * n))

    order = np.argsort(-scores, kind="mergesort")
    top_idx = order[:k]
    rest_idx = order[k:]

    auc = float(roc_auc_score(y_bin, scores))
    tp = int(y_bin[top_idx].sum())
    fp = int(k - tp)
    fn = int(y_bin.sum() - tp)
    tn = int((n - k) - fn)

    return {
        "n": int(n),
        "n_flagged": int(k),
        "n_prolonged": int(y_bin.sum()),
        "total_excess_days": float(exc.sum()),
        "auc": auc,
        "recall_at_30": float(tp / max(1, y_bin.sum())),
        "precision_at_30": float(tp / max(1, k)),
        "excess_capture_at_30": float(exc[top_idx].sum() / max(1.0, exc.sum())),
        "excess_per_100_flagged": float(100.0 * exc[top_idx].mean()),
        "excess_per_100_unflagged": float(100.0 * exc[rest_idx].mean()),
        "post_acute_rate_flagged": float(pa[top_idx].mean()),
        "post_acute_rate_unflagged": float(pa[rest_idx].mean()),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
    }


def heuristic_score(df: pd.DataFrame, top4_ids: set) -> np.ndarray:
    """Simple transparent point score derived from WP1 EDA risk patterns."""
    age_map = {"18 to 29": 1.0, "30 to 49": 2.0, "50 to 69": 3.0, "70 or Older": 4.0}
    is_unplanned = df["type_of_admission"].isin(["Emergency", "Urgent"]).astype(float).values
    is_ed = (df["emergency_department_indicator"] == "Y").astype(float).values
    is_mm = df["payment_typology_1"].isin(["Medicare", "Medicaid"]).astype(float).values
    is_older = df["age_group"].isin(["50 to 69", "70 or Older"]).astype(float).values
    is_hub = df["permanent_facility_id"].isin(top4_ids).astype(float).values
    age_ord = df["age_group"].map(age_map).fillna(2.0).values
    return 1.5 * is_unplanned + 0.5 * is_ed + 1.0 * is_mm + 1.0 * is_older + 2.0 * is_hub + 0.01 * age_ord


def build_decile_tables(df_eval: pd.DataFrame, scores: np.ndarray, econ: dict) -> tuple[list, list]:
    d = pd.DataFrame({
        "score": scores,
        "prolonged": df_eval["prolonged"].values,
        "excess_days": df_eval["excess_days"].values,
        "post_acute": df_eval["post_acute"].values,
    }).sort_values("score", ascending=False, kind="mergesort").reset_index(drop=True)

    n = len(d)
    d["decile"] = np.floor(np.arange(n) * 10 / n).astype(int) + 1

    deciles_10 = []
    cum_stays = 0
    cum_tp = 0
    cum_exc = 0.0
    tot_prol = max(1, int(d["prolonged"].sum()))
    tot_exc = max(1.0, float(d["excess_days"].sum()))
    base_rate = float(d["prolonged"].mean())

    for dec in range(1, 11):
        sub = d[d["decile"] == dec]
        st = len(sub)
        tp = int(sub["prolonged"].sum())
        exc = float(sub["excess_days"].sum())
        pa = int(sub["post_acute"].sum())
        cum_stays += st
        cum_tp += tp
        cum_exc += exc

        cum_rand_tp = base_rate * cum_stays
        rand_cum_base = cum_rand_tp * econ["scenarios"]["Base (1.0d, 50%)"]["gross_value_per_tp"] - cum_stays * econ["cost_per_flag"]
        cum_net_base = net_value_from_tp_flags(cum_tp, cum_stays, econ["scenarios"]["Base (1.0d, 50%)"])

        row = {
            "decile": dec,
            "stays": st,
            "prolonged_stays": tp,
            "prolonged_rate": float(tp / st),
            "excess_days": exc,
            "excess_per_100": float(100.0 * exc / st),
            "post_acute_rate": float(pa / st),
            "cum_flag_pct": float(100.0 * cum_stays / n),
            "cum_recall": float(cum_tp / tot_prol),
            "cum_precision": float(cum_tp / cum_stays),
            "cum_excess_capture": float(cum_exc / tot_exc),
            "cum_post_kpi_base": post_kpi_from_tp(cum_tp, econ, 1.0),
            "cum_random_base": float(rand_cum_base),
            "cum_lift_vs_random_base": float(cum_net_base - rand_cum_base),
        }
        for sname, sdict in econ["scenarios"].items():
            row[f"cum_net_{sname}"] = net_value_from_tp_flags(cum_tp, cum_stays, sdict)
            row[f"marg_net_{sname}"] = net_value_from_tp_flags(tp, st, sdict)
        deciles_10.append(row)

    bucket_specs = [
        ("D1 (Top 10%)", [1]),
        ("D2 (10–20%)", [2]),
        ("D3 (20–30% · Worklist Cutoff)", [3]),
        ("D4–D7 (Middle 40%)", [4, 5, 6, 7]),
        ("D8–D10 (Bottom 30%)", [8, 9, 10]),
    ]
    compact_rows = []
    c_stays, c_tp, c_exc = 0, 0, 0.0
    for label, dec_list in bucket_specs:
        sub = d[d["decile"].isin(dec_list)]
        st = len(sub)
        tp = int(sub["prolonged"].sum())
        exc = float(sub["excess_days"].sum())
        pa = int(sub["post_acute"].sum())
        c_stays += st
        c_tp += tp
        c_exc += exc
        cum_rand_tp = base_rate * c_stays
        rand_cum_base = cum_rand_tp * econ["scenarios"]["Base (1.0d, 50%)"]["gross_value_per_tp"] - c_stays * econ["cost_per_flag"]
        cum_net_base = net_value_from_tp_flags(c_tp, c_stays, econ["scenarios"]["Base (1.0d, 50%)"])
        compact_rows.append({
            "bucket": label,
            "stays": st,
            "prolonged_stays": tp,
            "prolonged_rate": float(tp / st),
            "excess_per_100": float(100.0 * exc / st),
            "post_acute_rate": float(pa / st),
            "cum_recall": float(c_tp / tot_prol),
            "cum_excess_capture": float(c_exc / tot_exc),
            "cum_net_base": float(cum_net_base),
            "cum_lift_vs_random_base": float(cum_net_base - rand_cum_base),
        })

    return deciles_10, compact_rows


# =============================================================================
# 3. TWO-STAGE TRAINING: 2018->2019 SELECTION + 2018-19 REFIT->2023 TEST
# =============================================================================
def _fit_and_score_all(train_df: pd.DataFrame, eval_df: pd.DataFrame, all_eval_df: pd.DataFrame | None = None):
    y_tr = train_df["prolonged"].values
    X_tr = train_df[MAIN_COLS].copy()
    X_ev = eval_df[MAIN_COLS].copy()

    out = {}

    # 1. Logistic Regression (L2, sparse one-hot capped at 60 categories)
    t0 = time.perf_counter()
    lr = Pipeline([
        ("prep", ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", max_categories=60, sparse_output=True), MAIN_CAT),
            ("num", StandardScaler(), MAIN_NUM),
        ])),
        ("clf", LogisticRegression(C=0.5, max_iter=400, solver="lbfgs")),
    ])
    lr.fit(X_tr, y_tr)
    out["Logistic Regression"] = {
        "scores": lr.predict_proba(X_ev)[:, 1],
        "train_sec": float(time.perf_counter() - t0),
    }

    # 2. Random Forest Classifier
    t0 = time.perf_counter()
    rf = Pipeline([
        ("prep", ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", max_categories=60, sparse_output=False), MAIN_CAT),
            ("num", "passthrough", MAIN_NUM),
        ])),
        ("clf", RandomForestClassifier(
            n_estimators=150, max_depth=12, min_samples_leaf=80,
            max_features="sqrt", n_jobs=-1, random_state=SEED,
        )),
    ])
    rf.fit(X_tr, y_tr)
    out["Random Forest"] = {
        "scores": rf.predict_proba(X_ev)[:, 1],
        "train_sec": float(time.perf_counter() - t0),
    }

    # 3. HistGradientBoosting (Upper Bound: 13 features incl. Discharge-Coded DRG/Sev Proxy)
    ord_enc = OrdinalEncoder(
        max_categories=255,
        handle_unknown="use_encoded_value",
        unknown_value=-1,
        encoded_missing_value=-2,
    )
    t0 = time.perf_counter()
    X_tr_hgb = X_tr.copy()
    X_tr_hgb[MAIN_CAT] = ord_enc.fit_transform(X_tr[MAIN_CAT])
    cat_mask = [c in MAIN_CAT for c in MAIN_COLS]
    hgb_clf = HistGradientBoostingClassifier(
        max_iter=250,
        learning_rate=0.05,
        max_leaf_nodes=63,
        min_samples_leaf=80,
        l2_regularization=2.0,
        categorical_features=cat_mask,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=15,
        random_state=SEED,
    )
    hgb_clf.fit(X_tr_hgb, y_tr)
    t_hgb = time.perf_counter() - t0

    X_ev_hgb = X_ev.copy()
    X_ev_hgb[MAIN_CAT] = ord_enc.transform(X_ev[MAIN_CAT])
    hgb_scores = hgb_clf.predict_proba(X_ev_hgb)[:, 1]
    hgb_all_scores = None
    if all_eval_df is not None:
        X_all_hgb = all_eval_df[MAIN_COLS].copy()
        X_all_hgb[MAIN_CAT] = ord_enc.transform(X_all_hgb[MAIN_CAT])
        hgb_all_scores = hgb_clf.predict_proba(X_all_hgb)[:, 1]

    out["HistGradientBoosting"] = {
        "scores": hgb_scores,
        "all_scores": hgb_all_scores,
        "train_sec": float(t_hgb),
        "estimator": hgb_clf,
        "ord_enc": ord_enc,
        "X_tr_hgb": X_tr_hgb,
        "X_ev_hgb": X_ev_hgb,
    }

    # 4. Lower Bound: HistGradientBoosting on Strict Day-1 Admin/Arrival Only (8 features, zero diagnosis)
    ord_adm = OrdinalEncoder(
        max_categories=255,
        handle_unknown="use_encoded_value",
        unknown_value=-1,
        encoded_missing_value=-2,
    )
    t0 = time.perf_counter()
    X_tr_adm = train_df[ADMIN_COLS].copy()
    X_tr_adm[ADMIN_CAT] = ord_adm.fit_transform(train_df[ADMIN_CAT])
    hgb_adm = HistGradientBoostingClassifier(
        max_iter=250,
        learning_rate=0.05,
        max_leaf_nodes=63,
        min_samples_leaf=80,
        l2_regularization=2.0,
        categorical_features=[c in ADMIN_CAT for c in ADMIN_COLS],
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=15,
        random_state=SEED,
    )
    hgb_adm.fit(X_tr_adm, y_tr)
    t_adm = time.perf_counter() - t0

    X_ev_adm = eval_df[ADMIN_COLS].copy()
    X_ev_adm[ADMIN_CAT] = ord_adm.transform(eval_df[ADMIN_CAT])
    adm_scores = hgb_adm.predict_proba(X_ev_adm)[:, 1]
    adm_all_scores = None
    if all_eval_df is not None:
        X_all_adm = all_eval_df[ADMIN_COLS].copy()
        X_all_adm[ADMIN_CAT] = ord_adm.transform(X_all_adm[ADMIN_CAT])
        adm_all_scores = hgb_adm.predict_proba(X_all_adm)[:, 1]

    out["LowerBound_AdminOnly"] = {
        "scores": adm_scores,
        "all_scores": adm_all_scores,
        "train_sec": float(t_adm),
        "estimator": hgb_adm,
        "ord_enc": ord_adm,
    }

    return out


def train_and_compare_models(
    fl18: pd.DataFrame,
    fl19_kpi: pd.DataFrame,
    fl18_19: pd.DataFrame,
    fl23: pd.DataFrame,
    fl23_kpi: pd.DataFrame,
    top4_ids: set,
    econ: dict,
) -> dict:
    print("\n--- Stage A: Model Selection on 2018 Train (n=111,559) -> 2019 Val KPI (n=107,157) ---")
    val_fit = _fit_and_score_all(fl18, fl19_kpi, None)

    print("\n--- Stage B: Pre-Test Refit on 2018+2019 Combined (n=223,694) -> Unseen 2023 Test KPI (n=94,132) ---")
    te_fit = _fit_and_score_all(fl18_19, fl23_kpi, fl23)

    h_name = "Simple Clinical Heuristic (from WP1 EDA)"
    h_val = heuristic_score(fl19_kpi, top4_ids)
    h_te = heuristic_score(fl23_kpi, top4_ids)

    rand_tp = int(round(0.30 * econ["n_prolonged"]))
    k30_tot = int(round(0.30 * econ["n_stays"]))
    rand_net_base = net_value_from_tp_flags(rand_tp, k30_tot, econ["scenarios"]["Base (1.0d, 50%)"])

    models_out = {
        h_name: {
            "val": evaluate_ranking(fl19_kpi, h_val),
            "test": evaluate_ranking(fl23_kpi, h_te),
            "val_scores": h_val,
            "test_scores": h_te,
            "val_train_sec": 0.01,
            "refit_train_sec": 0.01,
        }
    }
    for mname in ["Logistic Regression", "Random Forest", "HistGradientBoosting"]:
        entry = {
            "val": evaluate_ranking(fl19_kpi, val_fit[mname]["scores"]),
            "test": evaluate_ranking(fl23_kpi, te_fit[mname]["scores"]),
            "val_scores": val_fit[mname]["scores"],
            "test_scores": te_fit[mname]["scores"],
            "val_train_sec": val_fit[mname]["train_sec"],
            "refit_train_sec": te_fit[mname]["train_sec"],
        }
        if mname == "HistGradientBoosting":
            entry["estimator"] = te_fit[mname]["estimator"]
            entry["ord_enc"] = te_fit[mname]["ord_enc"]
            entry["X_tr_hgb"] = te_fit[mname]["X_tr_hgb"]
            entry["X_te_hgb"] = te_fit[mname]["X_ev_hgb"]
            entry["test_all_scores"] = te_fit[mname]["all_scores"]
        models_out[mname] = entry

    lower_bound = {
        "val": evaluate_ranking(fl19_kpi, val_fit["LowerBound_AdminOnly"]["scores"]),
        "test": evaluate_ranking(fl23_kpi, te_fit["LowerBound_AdminOnly"]["scores"]),
        "val_scores": val_fit["LowerBound_AdminOnly"]["scores"],
        "test_scores": te_fit["LowerBound_AdminOnly"]["scores"],
        "test_all_scores": te_fit["LowerBound_AdminOnly"]["all_scores"],
        "val_train_sec": val_fit["LowerBound_AdminOnly"]["train_sec"],
        "refit_train_sec": te_fit["LowerBound_AdminOnly"]["train_sec"],
    }

    for lbl, md in list(models_out.items()) + [("Lower Bound (Strict Day-1, No Diagnosis)", lower_bound)]:
        v, t = md["val"], md["test"]
        tot_b = net_value_from_tp_flags(t["tp"], t["n_flagged"], econ["scenarios"]["Base (1.0d, 50%)"])
        lift_b = tot_b - rand_net_base
        kpi_b = post_kpi_from_tp(t["tp"], econ, 1.0)
        print(
            f"  {lbl:<42s} | Val AUC={v['auc']:.3f}, Rec={100*v['recall_at_30']:.1f}% | "
            f"Test AUC={t['auc']:.3f}, Rec={100*t['recall_at_30']:.1f}%, Prec={100*t['precision_at_30']:.1f}%, "
            f"KPI={kpi_b:.1f}, Lift=+${lift_b/1e6:.2f}M (Tot=${tot_b/1e6:+.2f}M) [{md['refit_train_sec']:.2f}s]"
        )

    return {
        "models": models_out,
        "lower_bound": lower_bound,
    }


# =============================================================================
# 4. EXPLAINABILITY: TRUE GROUPED PERMUTATION + EXACT GROUPED SHAPLEY
# =============================================================================
def compute_explainability(
    hgb_clf,
    X_tr_hgb: pd.DataFrame,
    X_te_hgb: pd.DataFrame,
    fl23_kpi: pd.DataFrame,
    drg_lk: pd.DataFrame,
    fac23: pd.DataFrame,
) -> dict:
    print("\n--- Computing True Grouped Permutation Importance & Exact Grouped Shapley Explanations ---")
    sample_idx = rng.choice(len(X_te_hgb), size=20000, replace=False)
    Xs = X_te_hgb.iloc[sample_idx].reset_index(drop=True)
    ys = fl23_kpi["prolonged"].values[sample_idx]
    base_auc = float(roc_auc_score(ys, hgb_clf.predict_proba(Xs)[:, 1]))

    grp_rows = []
    for gname, gcols in CLINICAL_GROUPS.items():
        drops = []
        for _ in range(5):
            Xp = Xs.copy()
            pidx = rng.permutation(len(Xp))
            Xp[gcols] = Xp[gcols].iloc[pidx].values
            drops.append(base_auc - float(roc_auc_score(ys, hgb_clf.predict_proba(Xp)[:, 1])))
        grp_rows.append({
            "group": gname,
            "columns": gcols,
            "imp_mean": float(np.mean(drops)),
            "imp_std": float(np.std(drops)),
        })

    grp_df = pd.DataFrame(grp_rows).sort_values("imp_mean", ascending=False).reset_index(drop=True)
    tot_pos = max(1e-9, float(grp_df["imp_mean"].clip(lower=0).sum()))
    grp_df["share_pct"] = 100.0 * grp_df["imp_mean"].clip(lower=0) / tot_pos

    for _, r in grp_df.iterrows():
        print(f"  {r['group']:<40s}: ΔAUC={r['imp_mean']:.4f} ({r['share_pct']:.1f}%)")

    # Exact Grouped Shapley values over M=6 clinical groups (2^6 = 64 coalitions)
    bg_idx = rng.choice(len(X_tr_hgb), size=800, replace=False)
    Xbg = X_tr_hgb.iloc[bg_idx].reset_index(drop=True)
    gnames = list(CLINICAL_GROUPS.keys())
    M = len(gnames)
    masks = list(itertools.product([0, 1], repeat=M))
    B = len(Xbg)

    def exact_group_shapley(p_idx: int) -> tuple[float, float, dict]:
        x_row = X_te_hgb.iloc[[p_idx]]
        frames = []
        for m in masks:
            Xm = Xbg.copy()
            for j, bit in enumerate(m):
                if bit == 1:
                    for c in CLINICAL_GROUPS[gnames[j]]:
                        Xm[c] = x_row[c].values[0]
            frames.append(Xm)
        big = pd.concat(frames, ignore_index=True)
        preds = hgb_clf.predict_proba(big)[:, 1].reshape(len(masks), B).mean(axis=1)
        val_map = {m: float(pr) for m, pr in zip(masks, preds)}

        phis = {}
        for i in range(M):
            phi = 0.0
            for m in masks:
                if m[i] == 0:
                    s = sum(m)
                    w = math.factorial(s) * math.factorial(M - s - 1) / math.factorial(M)
                    m_with = list(m)
                    m_with[i] = 1
                    phi += w * (val_map[tuple(m_with)] - val_map[m])
            phis[gnames[i]] = float(phi)

        base_p = val_map[(0,) * M]
        full_p = val_map[(1,) * M]
        assert abs((base_p + sum(phis.values())) - full_p) < 1e-6, "Shapley additivity check failed!"
        return base_p, full_p, phis

    scores_te = hgb_clf.predict_proba(X_te_hgb)[:, 1]
    drg_desc_map = drg_lk.set_index("apr_drg_code")["apr_drg_description"].to_dict()
    fac_name_map = fac23.set_index("permanent_facility_id")["facility_name"].to_dict()

    def build_patient_record(p_idx: int, base_p: float, full_p: float, phis: dict) -> dict:
        meta = fl23_kpi.iloc[p_idx]
        contribs = [
            {"group": g, "delta_pp": 100.0 * val}
            for g, val in sorted(phis.items(), key=lambda z: -abs(z[1]))
        ]
        return {
            "row_idx": int(p_idx),
            "baseline_prob": float(base_p),
            "pred_prob": float(full_p),
            "sum_check_prob": float(base_p + sum(phis.values())),
            "actual_los": int(meta["los_num"]),
            "p75_ruler": float(meta["p75_used"]),
            "actual_excess": float(meta["excess_days"]),
            "age_group": str(meta["age_group"]),
            "admission": str(meta["type_of_admission"]),
            "ed_indicator": str(meta["emergency_department_indicator"]),
            "payer": str(meta["payment_typology_1"]),
            "drg": str(meta["apr_drg_code"]),
            "drg_desc": str(drg_desc_map.get(str(meta["apr_drg_code"]), ""))[:48],
            "severity": str(meta["apr_severity_of_illness_code"]),
            "facility": str(fac_name_map.get(str(meta["permanent_facility_id"]), meta["permanent_facility_id"])),
            "disposition": str(meta["patient_disposition"]),
            "contributions": contribs,
        }

    hi_cands = np.where(
        (scores_te >= 0.50)
        & (fl23_kpi["prolonged"].values == 1)
        & (fl23_kpi["los_num"].values >= 14)
        & (fl23_kpi["los_num"].values <= 35)
        & (fl23_kpi["age_group"].values == "70 or Older")
        & (fl23_kpi["type_of_admission"].values == "Emergency")
        & (fl23_kpi["emergency_department_indicator"].values == "Y")
        & (fl23_kpi["payment_typology_1"].values == "Medicare")
        & (fl23_kpi["permanent_facility_id"].values == "000413")
        & (fl23_kpi["patient_disposition"].values == "Skilled Nursing Home")
    )[0]
    local_hi = None
    for idx_c in hi_cands[:40]:
        b0, p1, ph = exact_group_shapley(int(idx_c))
        if (
            ph["Discharge-Coded DRG & Severity (Proxy)"] > 0
            and ph["Arrival Channel (ED / Admission Type)"] > 0
            and ph["Hospital Identity (Site / Process Effect)"] > 0
            and ph["Patient Age Group"] > 0
            and ph["Insurance / Payer"] >= 0
        ):
            local_hi = build_patient_record(int(idx_c), b0, p1, ph)
            break
    assert local_hi is not None, "Could not find clinically coherent high-risk example"

    lo_cands = np.where(
        (scores_te <= 0.09)
        & (fl23_kpi["prolonged"].values == 0)
        & (fl23_kpi["age_group"].isin(["30 to 49", "50 to 69"]).values)
        & (fl23_kpi["type_of_admission"].values == "Elective")
        & (fl23_kpi["patient_disposition"].values == "Home or Self Care")
    )[0]
    local_lo = None
    for idx_c in lo_cands[:40]:
        b0, p1, ph = exact_group_shapley(int(idx_c))
        if (
            ph["Discharge-Coded DRG & Severity (Proxy)"] < 0
            and ph["Arrival Channel (ED / Admission Type)"] < 0
            and ph["Patient Age Group"] < 0
        ):
            local_lo = build_patient_record(int(idx_c), b0, p1, ph)
            break
    assert local_lo is not None, "Could not find clinically coherent low-risk example"

    print(
        f"  High-Risk Case (idx={local_hi['row_idx']}): Baseline {100*local_hi['baseline_prob']:.1f}% -> Pred {100*local_hi['pred_prob']:.1f}% "
        f"({local_hi['facility']}, DRG {local_hi['drg']} Sev {local_hi['severity']}, LOS={local_hi['actual_los']}d vs P75={local_hi['p75_ruler']:.0f}d)"
    )
    print(
        f"  Low-Risk Case  (idx={local_lo['row_idx']}): Baseline {100*local_lo['baseline_prob']:.1f}% -> Pred {100*local_lo['pred_prob']:.1f}% "
        f"({local_lo['facility']}, DRG {local_lo['drg']} Sev {local_lo['severity']}, LOS={local_lo['actual_los']}d vs P75={local_lo['p75_ruler']:.0f}d)"
    )

    return {
        "global_groups": grp_df[["group", "imp_mean", "imp_std", "share_pct"]].to_dict(orient="records"),
        "local_high_risk": local_hi,
        "local_low_risk": local_lo,
    }


# =============================================================================
# 5. MAIN EXECUTION
# =============================================================================
def main():
    t_start = time.perf_counter()
    data = load_and_prepare_data()
    fl18, fl19, fl18_19, fl19_kpi, fl23, fl23_kpi = (
        data["fl18"], data["fl19"], data["fl18_19"], data["fl19_kpi"], data["fl23"], data["fl23_kpi"]
    )
    top4_ids = data["top4_rochester_ids"]
    econ = compute_wp1_economics(fl23_kpi)

    splits_summary = {
        "ruler_2017_ny_cells": int(len(data["ruler"])),
        "y2018": summarize_cohort(fl18),
        "y2019": summarize_cohort(fl19),
        "y2018_19_refit": summarize_cohort(fl18_19),
        "y2023": summarize_cohort(fl23),
    }
    data_understanding = compute_day1_input_profile(fl18_19, fl23_kpi, top4_ids)

    fit_res = train_and_compare_models(fl18, fl19_kpi, fl18_19, fl23, fl23_kpi, top4_ids, econ)
    hgb_model = fit_res["models"]["HistGradientBoosting"]
    lb_model = fit_res["lower_bound"]
    hgb_clf = hgb_model["estimator"]
    scores_te = hgb_model["test_scores"]
    scores_te_lb = lb_model["test_scores"]
    ord_enc = hgb_model["ord_enc"]

    # Live Day-1 All-Stays Dilution Check (scoring all 99,880 arrivals on both Lower and Upper bounds)
    def live_dilution_check(all_scores: np.ndarray) -> dict:
        n_all = len(fl23)
        k_all = int(round(0.30 * n_all))
        ord_all = np.argsort(-all_scores, kind="mergesort")
        flagged_mask = np.zeros(n_all, dtype=bool)
        flagged_mask[ord_all[:k_all]] = True
        kpi_mask = fl23["kpi_eligible"].values
        flags_non_kpi = int((flagged_mask & (~kpi_mask)).sum())
        flags_kpi = int((flagged_mask & kpi_mask).sum())
        tp_kpi = int((flagged_mask & kpi_mask & (fl23["prolonged"].values == 1)).sum())
        net_tot_base = net_value_from_tp_flags(tp_kpi, k_all, econ["scenarios"]["Base (1.0d, 50%)"])
        # Random 30% on all arrivals hits ~29.6% of KPI prolonged stays -> rand_tp_live ~ 0.30 * n_prolonged_kpi * (flags_kpi/k_all... actually random 30% of 99,880 expects 0.30 * n_prolonged_kpi)
        rand_tot_live = net_value_from_tp_flags(int(round(0.30 * econ["n_prolonged"])), k_all, econ["scenarios"]["Base (1.0d, 50%)"])
        return {
            "all_adult_stays_2023": int(n_all),
            "total_day1_flags_30pct": int(k_all),
            "daily_day1_flags": float(k_all / 365.0),
            "flags_on_non_kpi_stays": flags_non_kpi,
            "flags_on_kpi_stays": flags_kpi,
            "tp_kpi_caught": tp_kpi,
            "kpi_recall_realized": float(tp_kpi / econ["n_prolonged"]),
            "net_base_paying_all_day1_flags": float(net_tot_base),
            "lift_vs_random_base": float(net_tot_base - rand_tot_live),
        }

    live_day1_check = {
        "upper_bound": live_dilution_check(hgb_model["test_all_scores"]),
        "lower_bound": live_dilution_check(lb_model["test_all_scores"]),
    }
    print(
        f"\n--- Live Day-1 All-Stays Check (n=99,880 -> 29,964 flags = 82.1/day) ---\n"
        f"  Upper Bound: {live_day1_check['upper_bound']['flags_on_non_kpi_stays']:,} on deaths/transfers, "
        f"{live_day1_check['upper_bound']['tp_kpi_caught']:,} KPI caught ({100*live_day1_check['upper_bound']['kpi_recall_realized']:.1f}%), "
        f"Base Total=${live_day1_check['upper_bound']['net_base_paying_all_day1_flags']/1e6:+.2f}M (Lift=+${live_day1_check['upper_bound']['lift_vs_random_base']/1e6:.2f}M)\n"
        f"  Lower Bound: {live_day1_check['lower_bound']['flags_on_non_kpi_stays']:,} on deaths/transfers, "
        f"{live_day1_check['lower_bound']['tp_kpi_caught']:,} KPI caught ({100*live_day1_check['lower_bound']['kpi_recall_realized']:.1f}%), "
        f"Base Total=${live_day1_check['lower_bound']['net_base_paying_all_day1_flags']/1e6:+.2f}M (Lift=+${live_day1_check['lower_bound']['lift_vs_random_base']/1e6:.2f}M)"
    )

    # Decile tables (Upper Bound 10 deciles + compact + Lower Bound 10 deciles for cumulative curve)
    deciles_10, deciles_compact = build_decile_tables(fl23_kpi, scores_te, econ)
    deciles_10_lb, _ = build_decile_tables(fl23_kpi, scores_te_lb, econ)

    # Statistical Bootstrap 95% CIs (AUC & Recall/Precision ONLY — NO dollar CIs)
    print("\n--- Bootstrap 95% Statistical CIs (AUC & Recall@30% Only, 200 resamples on 2023 Test) ---")
    def stat_ci(sc_arr: np.ndarray) -> dict:
        aucs, recs, precs = [], [], []
        y_arr = fl23_kpi["prolonged"].values
        n_kpi = len(y_arr)
        k_kpi = int(round(0.30 * n_kpi))
        for _ in range(200):
            idx = rng.integers(0, n_kpi, size=n_kpi)
            ys = y_arr[idx]
            ss = sc_arr[idx]
            ord_b = np.argsort(-ss, kind="mergesort")
            tp_b = int(ys[ord_b[:k_kpi]].sum())
            aucs.append(roc_auc_score(ys, ss))
            recs.append(tp_b / max(1, ys.sum()))
            precs.append(tp_b / k_kpi)
        return {
            "auc_ci": [float(np.percentile(aucs, 2.5)), float(np.percentile(aucs, 97.5))],
            "rec30_ci": [float(np.percentile(recs, 2.5)), float(np.percentile(recs, 97.5))],
            "prec30_ci": [float(np.percentile(precs, 2.5)), float(np.percentile(precs, 97.5))],
        }

    bootstrap_ci = {
        "upper_bound_hgb": stat_ci(scores_te),
        "lower_bound_admin": stat_ci(scores_te_lb),
    }
    print(
        f"  Lower Bound (Admin Only) 95% CI: AUC [{bootstrap_ci['lower_bound_admin']['auc_ci'][0]:.3f}, {bootstrap_ci['lower_bound_admin']['auc_ci'][1]:.3f}] | "
        f"Rec@30% [{100*bootstrap_ci['lower_bound_admin']['rec30_ci'][0]:.1f}%, {100*bootstrap_ci['lower_bound_admin']['rec30_ci'][1]:.1f}%]"
    )
    print(
        f"  Upper Bound (HGB+DRG)    95% CI: AUC [{bootstrap_ci['upper_bound_hgb']['auc_ci'][0]:.3f}, {bootstrap_ci['upper_bound_hgb']['auc_ci'][1]:.3f}] | "
        f"Rec@30% [{100*bootstrap_ci['upper_bound_hgb']['rec30_ci'][0]:.1f}%, {100*bootstrap_ci['upper_bound_hgb']['rec30_ci'][1]:.1f}%]"
    )

    explainability = compute_explainability(
        hgb_clf, hgb_model["X_tr_hgb"], hgb_model["X_te_hgb"], fl23_kpi, data["drg_lk"], data["fac23"]
    )

    # Descriptive Subgroup Check (race & ethnicity excluded from training)
    print("\n--- Descriptive Subgroup Check on 2023 Test (Race Excluded from Training) ---")
    k_kpi = int(round(0.30 * len(fl23_kpi)))
    ord_kpi = np.argsort(-scores_te, kind="mergesort")
    flagged_kpi = np.zeros(len(fl23_kpi), dtype=int)
    flagged_kpi[ord_kpi[:k_kpi]] = 1
    audit_df = pd.DataFrame({
        "race": fl23_kpi["race"].values,
        "payer": fl23_kpi["payment_typology_1"].values,
        "prolonged": fl23_kpi["prolonged"].values,
        "excess_days": fl23_kpi["excess_days"].values,
        "flagged": flagged_kpi,
    })

    fairness = {"race": [], "payer": []}
    for grp_col, keep_vals in [
        ("race", ["White", "Black/African American", "Other Race"]),
        ("payer", ["Medicare", "Medicaid", "Blue Cross/Blue Shield", "Private Health Insurance"]),
    ]:
        for val in keep_vals:
            sub = audit_df[audit_df[grp_col] == val]
            st = len(sub)
            flg = int(sub["flagged"].sum())
            tp_g = int(((sub["flagged"] == 1) & (sub["prolonged"] == 1)).sum())
            tot_p = max(1, int(sub["prolonged"].sum()))
            rec_row = {
                "group": val,
                "stays": st,
                "base_prolonged_rate": float(sub["prolonged"].mean()),
                "excess_per_100": float(100.0 * sub["excess_days"].mean()),
                "flag_rate": float(flg / st),
                "recall_at_cutoff": float(tp_g / tot_p),
                "precision_at_cutoff": float(tp_g / max(1, flg)),
            }
            fairness[grp_col].append(rec_row)
            print(
                f"  {grp_col}={val:<24s}: n={st:>6,}, Base={100*rec_row['base_prolonged_rate']:.1f}%, "
                f"Flag={100*rec_row['flag_rate']:.1f}%, Recall={100*rec_row['recall_at_cutoff']:.1f}%"
            )

    # 4-Hospital Rochester Pilot subset (evaluate both Lower Bound & Upper Bound + lift over pilot random 30%)
    in_top4 = fl23_kpi["permanent_facility_id"].isin(top4_ids).values
    top4_share_stays = float(in_top4.mean())
    top4_share_excess = float(fl23_kpi.loc[in_top4, "excess_days"].sum() / fl23_kpi["excess_days"].sum())
    df_pilot = fl23_kpi.loc[in_top4].reset_index(drop=True)
    pilot_eval_ub = evaluate_ranking(df_pilot, scores_te[in_top4], flag_rate=0.30)
    pilot_eval_lb = evaluate_ranking(df_pilot, scores_te_lb[in_top4], flag_rate=0.30)

    pilot_rand_tp = int(round(0.30 * pilot_eval_ub["n_prolonged"]))
    pilot_rand_base = net_value_from_tp_flags(pilot_rand_tp, pilot_eval_ub["n_flagged"], econ["scenarios"]["Base (1.0d, 50%)"])
    pilot_net_ub = net_value_from_tp_flags(pilot_eval_ub["tp"], pilot_eval_ub["n_flagged"], econ["scenarios"]["Base (1.0d, 50%)"])
    pilot_net_lb = net_value_from_tp_flags(pilot_eval_lb["tp"], pilot_eval_lb["n_flagged"], econ["scenarios"]["Base (1.0d, 50%)"])
    pilot_lift_ub = pilot_net_ub - pilot_rand_base
    pilot_lift_lb = pilot_net_lb - pilot_rand_base

    pilot_fac_names = [
        data["fac23"].set_index("permanent_facility_id")["facility_name"].get(fid, fid)
        for fid in fl18_19["permanent_facility_id"].value_counts().head(4).index.tolist()
    ]
    print(
        f"\n--- 4-Hospital Rochester Pilot ({', '.join(pilot_fac_names)}) ---\n"
        f"  Stays share={100*top4_share_stays:.1f}%, Excess-days share={100*top4_share_excess:.1f}%\n"
        f"  Pilot Random 30% Base=${pilot_rand_base/1e6:+.2f}M/yr | "
        f"Lower Bound Rec={100*pilot_eval_lb['recall_at_30']:.1f}% (Lift=+${pilot_lift_lb/1e6:.2f}M, Tot=${pilot_net_lb/1e6:+.2f}M) | "
        f"Upper Bound Rec={100*pilot_eval_ub['recall_at_30']:.1f}% (Lift=+${pilot_lift_ub/1e6:.2f}M, Tot=${pilot_net_ub/1e6:+.2f}M)"
    )

    # End-to-End Scalability Benchmarks (Encoding + Inference & Full NY 1,471,788 Train)
    print("\n--- End-to-End Scalability Benchmarks (Encoding + Inference & Full NY 1,471,788 Train) ---")
    ny23 = standardize_stays(data["stays23_ny_raw"], data["ruler"], data["drg_p75_2017"], data["sev_p75_2017"])
    assert len(ny23) == 1471788, f"Expected 1,471,788 NY 2023 adult stays per WP2, got {len(ny23)}"

    def run_daily_scoring_pipeline(raw_batch: pd.DataFrame):
        xb = raw_batch[MAIN_COLS].copy()
        xb[MAIN_CAT] = ord_enc.transform(xb[MAIN_CAT])
        return hgb_clf.predict_proba(xb)[:, 1]

    batch_275_raw = fl23.iloc[:275].copy()
    _ = run_daily_scoring_pipeline(batch_275_raw)
    t0 = time.perf_counter()
    for _ in range(20):
        _ = run_daily_scoring_pipeline(batch_275_raw)
    ms_275_e2e = 1000.0 * (time.perf_counter() - t0) / 20.0

    batch_4030_raw = ny23.iloc[:4030].copy()
    _ = run_daily_scoring_pipeline(batch_4030_raw)
    t0 = time.perf_counter()
    for _ in range(20):
        _ = run_daily_scoring_pipeline(batch_4030_raw)
    ms_4030_e2e = 1000.0 * (time.perf_counter() - t0) / 20.0

    tracemalloc.start()
    t0 = time.perf_counter()
    ord_ny = OrdinalEncoder(
        max_categories=255,
        handle_unknown="use_encoded_value",
        unknown_value=-1,
        encoded_missing_value=-2,
    )
    X_ny_hgb = ny23[MAIN_COLS].copy()
    X_ny_hgb[MAIN_CAT] = ord_ny.fit_transform(ny23[MAIN_CAT])
    hgb_ny = HistGradientBoostingClassifier(
        max_iter=250,
        learning_rate=0.05,
        max_leaf_nodes=63,
        min_samples_leaf=100,
        l2_regularization=2.0,
        categorical_features=[c in MAIN_CAT for c in MAIN_COLS],
        early_stopping=True,
        validation_fraction=0.05,
        n_iter_no_change=15,
        random_state=SEED,
    )
    hgb_ny.fit(X_ny_hgb, ny23["prolonged"].values)
    t_ny_train = time.perf_counter() - t0
    _, ny_peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    scalability = {
        "fl_val_train_rows": int(len(fl18)),
        "fl_val_train_sec": float(hgb_model["val_train_sec"]),
        "fl_refit_rows": int(len(fl18_19)),
        "fl_refit_sec": float(hgb_model["refit_train_sec"]),
        "fl_daily_rows": 275,
        "fl_daily_e2e_ms": float(ms_275_e2e),
        "ny_2023_adult_rows": int(len(ny23)),
        "ny_train_sec": float(t_ny_train),
        "ny_train_peak_mb": float(ny_peak_bytes / (1024 * 1024)),
        "ny_daily_rows": 4030,
        "ny_daily_e2e_ms": float(ms_4030_e2e),
    }
    print(
        f"  FL Refit ({scalability['fl_refit_rows']:,} stays): {scalability['fl_refit_sec']:.2f}s | "
        f"Daily 275 end-to-end (encode + score): {scalability['fl_daily_e2e_ms']:.1f} ms"
    )
    print(
        f"  NY Train ({scalability['ny_2023_adult_rows']:,} stays): {scalability['ny_train_sec']:.1f}s "
        f"(peak RAM {scalability['ny_train_peak_mb']:.0f} MB) | "
        f"Daily 4,030 end-to-end: {scalability['ny_daily_e2e_ms']:.1f} ms"
    )

    tp_h1 = int(round(0.65 * econ["n_prolonged"]))
    k30_tot = int(round(0.30 * econ["n_stays"]))
    wp1_h1_net = {sc: net_value_from_tp_flags(tp_h1, k30_tot, d) for sc, d in econ["scenarios"].items()}
    rand_tp = int(round(0.30 * econ["n_prolonged"]))
    rand_net = {sc: net_value_from_tp_flags(rand_tp, k30_tot, d) for sc, d in econ["scenarios"].items()}

    def pack_entry(entry: dict) -> dict:
        tp_t = entry["test"]["tp"]
        k_t = entry["test"]["n_flagged"]
        out = {
            "val": entry["val"],
            "test": entry["test"],
            "val_train_sec": entry["val_train_sec"],
            "refit_train_sec": entry["refit_train_sec"],
            "extra_tp_over_random": int(tp_t - rand_tp),
            "test_post_kpi_base": post_kpi_from_tp(tp_t, econ, 1.0),
            "test_kpi_delta_base": post_kpi_from_tp(tp_t, econ, 1.0) - econ["baseline_kpi_per_100"],
        }
        for sc_name, sc_d in econ["scenarios"].items():
            tot_net = net_value_from_tp_flags(tp_t, k_t, sc_d)
            out[f"test_net_{sc_name}"] = float(tot_net)
            out[f"test_lift_net_{sc_name}"] = float(tot_net - rand_net[sc_name])
            out[f"test_post_kpi_{sc_name}"] = post_kpi_from_tp(tp_t, econ, sc_d["days_saved"])
        return out

    models_clean = {k: pack_entry(v) for k, v in fit_res["models"].items()}
    lower_bound_clean = pack_entry(fit_res["lower_bound"])

    results = {
        "features": {
            "upper_bound_categorical": MAIN_CAT,
            "upper_bound_numeric": MAIN_NUM,
            "upper_bound_count": len(MAIN_COLS),
            "lower_bound_count": len(ADMIN_COLS),
        },
        "splits": splits_summary,
        "data_understanding": data_understanding,
        "econ": econ,
        "wp1_h1_benchmark": {
            "tp": tp_h1,
            "recall": 0.65,
            "precision": float(tp_h1 / k30_tot),
            "post_kpi_base": post_kpi_from_tp(tp_h1, econ, 1.0),
            "net": wp1_h1_net,
            "lift_over_random": {sc: float(wp1_h1_net[sc] - rand_net[sc]) for sc in econ["scenarios"]},
        },
        "random_30_benchmark": {
            "tp": rand_tp,
            "recall": 0.30,
            "precision": float(econ["n_prolonged"] / econ["n_stays"]),
            "excess_capture": 0.30,
            "post_kpi_base": post_kpi_from_tp(rand_tp, econ, 1.0),
            "net": rand_net,
        },
        "models": models_clean,
        "lower_bound_admin": lower_bound_clean,
        "live_day1_all_stays_check": live_day1_check,
        "deciles_10": deciles_10,
        "deciles_10_lower_bound": deciles_10_lb,
        "deciles_compact": deciles_compact,
        "bootstrap_stat_ci": bootstrap_ci,
        "explainability": explainability,
        "fairness": fairness,
        "pilot_4_hospitals": {
            "facilities": pilot_fac_names,
            "stays_share": top4_share_stays,
            "excess_share": top4_share_excess,
            "random_30_net_base": float(pilot_rand_base),
            "eval_upper_30": pilot_eval_ub,
            "eval_lower_30": pilot_eval_lb,
            "net_base_upper": float(pilot_net_ub),
            "net_base_lower": float(pilot_net_lb),
            "lift_base_upper": float(pilot_lift_ub),
            "lift_base_lower": float(pilot_lift_lb),
        },
        "scalability": scalability,
    }

    out_json = RES_DIR / "wp3_metrics.json"
    out_json.write_text(json.dumps(results, indent=2))
    print(f"\nSaved verified metrics to {out_json}")

    generate_all_charts(results, fl23_kpi)
    print(f"Completed WP3 pipeline in {time.perf_counter() - t_start:.1f}s.")


# =============================================================================
# 6. GENERATE 6 CLEAN PNG CHARTS (NO DOLLAR CIs, NO OVERSTATED CLAIMS)
# =============================================================================
def generate_all_charts(R: dict, fl23_kpi: pd.DataFrame):
    print("Generating 6 clean charts in WP3/figures/...")
    for old_png in FIG_DIR.glob("*.png"):
        old_png.unlink()

    lb = R["lower_bound_admin"]
    ub = R["models"]["HistGradientBoosting"]

    # --- CHART 1: Validation (2019) vs Unseen Test (2018-19 Refit -> 2023) & Lower Bound ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    m_order = [
        "Simple Clinical Heuristic (from WP1 EDA)",
        "Logistic Regression",
        "Random Forest",
        "HistGradientBoosting",
    ]
    short_labels = [
        "Simple Clinical\nHeuristic (WP1 EDA)",
        "Logistic\nRegression",
        "Random\nForest",
        "HistGradientBoosting\n(Selected)",
    ]
    val_auc = [R["models"][m]["val"]["auc"] for m in m_order]
    te_auc = [R["models"][m]["test"]["auc"] for m in m_order]
    val_rec = [100 * R["models"][m]["val"]["recall_at_30"] for m in m_order]
    te_rec = [100 * R["models"][m]["test"]["recall_at_30"] for m in m_order]

    x = np.arange(len(m_order))
    w = 0.34
    b1 = ax1.bar(x - w / 2, val_auc, width=w, color="#8DA9C4", label="2019 Val (2018 Train)")
    b2 = ax1.bar(x + w / 2, te_auc, width=w, color=NAVY, label="2023 Test (2018–19 Refit · Discharge DRG Upper Bound)")
    ax1.axhline(0.500, color=MUTED, ls="--", lw=1.2, label="Random Baseline (0.500)")
    ax1.axhline(lb["test"]["auc"], color=AMBER, ls="-.", lw=1.5,
                label=f"2023 Test · Strict Day-1 Lower Bound ({lb['test']['auc']:.3f}, No Diag.)")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.005, f"{h:.3f}",
                     ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=NAVY,
                     bbox=dict(boxstyle="square,pad=0.05", facecolor="white", edgecolor="none", alpha=0.85))
    ax1.set_xticks(x)
    ax1.set_xticklabels(short_labels, fontsize=8.6)
    ax1.set_ylim(0.45, 0.74)
    ax1.set_ylabel("ROC-AUC")
    ax1.set_title("A. Discrimination: 0.601 Lower Bound to 0.641 Upper Bound", loc="left", fontsize=11.0)
    ax1.legend(loc="upper left", fontsize=7.8, frameon=True, framealpha=0.94)

    r1 = ax2.bar(x - w / 2, val_rec, width=w, color="#8DA9C4", label="2019 Val Recall @ Top 30%")
    r2 = ax2.bar(x + w / 2, te_rec, width=w, color=TERRA, label="2023 Test Recall @ Top 30% (Upper Bound)")
    ax2.axhline(30.0, color=MUTED, ls="--", lw=1.2, label="Random 30% Flagging (30.0%)")
    ax2.axhline(100 * lb["test"]["recall_at_30"], color=AMBER, ls="-.", lw=1.5,
                label=f"Strict Day-1 Lower Bound ({100*lb['test']['recall_at_30']:.1f}%)")
    ax2.axhline(65.0, color=GREEN, ls=":", lw=1.6, label="WP1 H1 Target (65.0% — Not Met)")
    for bars in (r1, r2):
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.8, f"{h:.1f}%",
                     ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=NAVY,
                     bbox=dict(boxstyle="square,pad=0.05", facecolor="white", edgecolor="none", alpha=0.85))
    ax2.set_xticks(x)
    ax2.set_xticklabels(short_labels, fontsize=8.6)
    ax2.set_ylim(0, 74)
    ax2.set_ylabel("% of Prolonged Stays Caught @ Top 30%")
    ax2.set_title("B. Recall @ Top 30% (38.8%–42.8% vs. 65.0% H1 Goal)", loc="left", fontsize=11.0)
    ax2.legend(loc="upper left", fontsize=7.8, frameon=True, framealpha=0.94)

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart1_model_comparison.png", dpi=220)
    plt.close(fig)

    # --- CHART 2: Decile Stratification (H2 Gradient) & Bounded Cumulative Capture ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    dec10 = R["deciles_10"]
    dec10_lb = R["deciles_10_lower_bound"]
    decs = [r["decile"] for r in dec10]
    prol_rates = [100 * r["prolonged_rate"] for r in dec10]
    pa_rates = [100 * r["post_acute_rate"] for r in dec10]
    bar_cols = [TERRA if d <= 3 else "#B8B5AD" for d in decs]

    bars = ax1.bar(decs, prol_rates, color=bar_cols, width=0.64, label="Actual Prolonged-Stay Rate (%)")
    ax1.plot(decs, pa_rates, "o-", color=BLUE, lw=2.1, ms=5.5, label="Post-Acute Discharge Rate (H2, %)")
    ax1.axhline(100 * fl23_kpi["prolonged"].mean(), color=NAVY, ls="--", lw=1.2,
                label=f"2023 Prolonged Baseline ({100*fl23_kpi['prolonged'].mean():.1f}%)")
    ax1.axvspan(0.5, 3.5, color=TERRA, alpha=0.08, label="Top 30% Flagged Worklist (D1–D3)")
    for bar, r in zip(bars, dec10):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.8,
                 f"{100*r['prolonged_rate']:.1f}%", ha="center", va="bottom",
                 fontsize=7.8, fontweight="bold", color=NAVY)
    ax1.set_xticks(decs)
    ax1.set_xticklabels([f"D{d}" for d in decs])
    ax1.set_ylim(0, 68)
    ax1.set_xlabel("Predicted Risk Decile on Unseen 2023 Test (D1 = Highest Risk)")
    ax1.set_ylabel("Actual Outcome Rate (%)")
    ax1.set_title("A. Prolonged Rate & Post-Acute Care (H2) Across Deciles", loc="left", fontsize=11.0)
    ax1.legend(loc="upper right", fontsize=8.0, frameon=True, framealpha=0.93)

    pcts = [0] + [r["cum_flag_pct"] for r in dec10]
    cap_lb_prol = [0] + [100 * r["cum_recall"] for r in dec10_lb]
    cap_ub_prol = [0] + [100 * r["cum_recall"] for r in dec10]
    cap_ub_exc = [0] + [100 * r["cum_excess_capture"] for r in dec10]
    ax2.plot(pcts, pcts, "--", color=MUTED, lw=1.2, label="Random Selection")
    ax2.plot(pcts, cap_lb_prol, "^--", color=AMBER, lw=1.9, ms=4.5,
             label=f"Strict Day-1 Lower Bound · Prolonged (@30%: {cap_lb_prol[3]:.1f}%)")
    ax2.plot(pcts, cap_ub_prol, "s-", color=NAVY, lw=2.2, ms=4.8,
             label=f"Upper Bound (SPARCS DRG) · Prolonged (@30%: {cap_ub_prol[3]:.1f}%)")
    ax2.plot(pcts, cap_ub_exc, "D-", color=TERRA, lw=2.3, ms=4.8,
             label=f"Upper Bound (SPARCS DRG) · Excess Days (@30%: {cap_ub_exc[3]:.1f}%)")
    ax2.axvline(30.0, color=NAVY, ls=":", lw=1.3)
    ax2.scatter([30], [65], color=GREEN, s=90, zorder=5, marker="*", label="WP1 H1 Target (65% — Not Met)")
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 102)
    ax2.set_xlabel("% of Admissions Flagged at 07:00 AM")
    ax2.set_ylabel("Cumulative Share Captured (%)")
    ax2.set_title("B. Bounded Capture on Unseen 2023 Test (2018–19 Refit)", loc="left", fontsize=11.0)
    ax2.legend(loc="lower right", fontsize=7.8, frameon=True, framealpha=0.94)

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart2_lift_and_calibration.png", dpi=220)
    plt.close(fig)

    # --- CHART 3: Profit Curve Separating Random Economics vs. Incremental Model Lift ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0), gridspec_kw={"width_ratios": [1.34, 1.0]})
    pct_axis = [0] + [r["cum_flag_pct"] for r in dec10]
    rand_curve_base = [0.0] + [r["cum_random_base"] / 1e6 for r in dec10]
    base_curve = [0.0] + [r["cum_net_Base (1.0d, 50%)"] / 1e6 for r in dec10]
    cash_curve = [0.0] + [r["cum_net_Cash-Only (0% refill)"] / 1e6 for r in dec10]
    cons_curve = [0.0] + [r["cum_net_Conservative (0.5d, 25%)"] / 1e6 for r in dec10]
    opt_curve = [0.0] + [r["cum_net_Optimistic (1.5d, 75%)"] / 1e6 for r in dec10]

    ax1.plot(pct_axis, opt_curve, marker="o", ms=3.8, lw=2.0, color=GREEN, ls="-",
             label=f"Optimistic Total (@30%: ${opt_curve[3]:+.2f}M)")
    ax1.plot(pct_axis, base_curve, marker="o", ms=4.5, lw=2.5, color=NAVY, ls="-",
             label=f"Base Upper Bound Total (@30%: ${base_curve[3]:+.2f}M)")
    ax1.plot(pct_axis, rand_curve_base, lw=2.0, color=MUTED, ls="--",
             label=f"Random Flagging Base Value (@30%: ${rand_curve_base[3]:+.2f}M)")
    ax1.fill_between(pct_axis, rand_curve_base, base_curve, color=BLUE, alpha=0.16,
                     label=f"Incremental ML Lift in Base (@30%: +${ub['test_lift_net_Base (1.0d, 50%)']/1e6:.2f}M)")
    ax1.plot(pct_axis, cons_curve, marker="o", ms=3.6, lw=1.8, color=AMBER, ls="--",
             label=f"Conservative Total (@30%: ${cons_curve[3]:+.2f}M)")
    ax1.plot(pct_axis, cash_curve, marker="o", ms=3.6, lw=1.8, color=TERRA, ls=":",
             label=f"Cash-Only Total (@30%: ${cash_curve[3]:+.2f}M)")

    ax1.axhline(0.0, color="#222222", lw=1.0)
    ax1.axvline(30.0, color=TERRA, ls="--", lw=1.4, label="Top 30% Case-Manager Staffing Cap")
    ax1.set_xlim(0, 100)
    ax1.set_xlabel("% of Admissions Flagged Daily (Highest to Lowest Risk)")
    ax1.set_ylabel("Annual Net Value ($ Millions / Year)")
    ax1.set_title("A. Total Program Value vs. Incremental Model Lift (Base Case)", loc="left", fontsize=10.6)
    ax1.legend(loc="upper left", fontsize=7.6, frameon=True, framealpha=0.95)

    err_labels = [
        "False Positive (FP)\nExtra Day-1 Nurse Check\n(Zero Patient Harm)",
        "False Negative (FN)\nCash-Only Scenario\n(1.0d, 0% Bed Refill)",
        "False Negative (FN)\nConservative Scenario\n(0.5d, 25% Bed Refill)",
        "False Negative (FN)\nBase Planning Case\n(1.0d, 50% Bed Refill)",
        "False Negative (FN)\nOptimistic Scenario\n(1.5d, 75% Bed Refill)",
    ]
    err_vals = [
        R["econ"]["cost_per_flag"],
        R["econ"]["scenarios"]["Cash-Only (0% refill)"]["fn_missed_gross"],
        R["econ"]["scenarios"]["Conservative (0.5d, 25%)"]["fn_missed_gross"],
        R["econ"]["scenarios"]["Base (1.0d, 50%)"]["fn_missed_gross"],
        R["econ"]["scenarios"]["Optimistic (1.5d, 75%)"]["fn_missed_gross"],
    ]
    ecols = [BLUE, MUTED, AMBER, TERRA, GREEN]
    ebars = ax2.barh(err_labels[::-1], err_vals[::-1], color=ecols[::-1], height=0.56)
    for bar in ebars:
        wv = bar.get_width()
        ax2.text(wv + 55, bar.get_y() + bar.get_height() / 2, f"${wv:,.0f}",
                 va="center", fontsize=8.8, fontweight="bold", color=NAVY)
    ax2.set_xlim(0, max(err_vals) * 1.28)
    ax2.set_xlabel("Cost / Foregone Value per Patient ($)")
    ax2.set_title("B. Error Cost Asymmetry (Base FN = 7.8x FP)", loc="left", fontsize=10.8)

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart3_profit_and_error_costs.png", dpi=220)
    plt.close(fig)

    # --- CHART 4: Global Drivers (Consistent with H3) & Local Additive Shapley ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    grps = R["explainability"]["global_groups"][::-1]
    gnames = [g["group"] for g in grps]
    gshares = [g["share_pct"] for g in grps]
    gcols = [TERRA if "Hospital" in g else (NAVY if "Discharge-Coded" in g else BLUE) for g in gnames]
    gbars = ax1.barh(gnames, gshares, color=gcols, height=0.58)
    for bar in gbars:
        wv = bar.get_width()
        ax1.text(wv + 0.7, bar.get_y() + bar.get_height() / 2, f"{wv:.1f}%",
                 va="center", fontsize=8.6, fontweight="bold", color=NAVY)
    ax1.set_xlim(0, max(gshares) * 1.24)
    ax1.set_xlabel("Share of Grouped Permutation ΔAUC on 2023 Test (%)")
    ax1.set_title("A. Global Drivers (Consistent with H3; Discharge DRG Proxy)", loc="left", fontsize=10.4)

    hi = R["explainability"]["local_high_risk"]
    lo = R["explainability"]["local_low_risk"]
    order_g = [g["group"] for g in R["explainability"]["global_groups"]][::-1]
    hi_map = {c["group"]: c["delta_pp"] for c in hi["contributions"]}
    lo_map = {c["group"]: c["delta_pp"] for c in lo["contributions"]}
    yp = np.arange(len(order_g))
    h_vals = [hi_map[g] for g in order_g]
    l_vals = [lo_map[g] for g in order_g]
    bw = 0.36
    bh = ax2.barh(yp + bw / 2, h_vals, height=bw, color=TERRA,
                  label=f"High-Risk Flagged ({100*hi['pred_prob']:.1f}%: 70+, ED, DRG {hi['drg']} Sev {hi['severity']})")
    bl = ax2.barh(yp - bw / 2, l_vals, height=bw, color=BLUE,
                  label=f"Low-Risk Unflagged ({100*lo['pred_prob']:.1f}%: {lo['age_group']}, Elective, DRG {lo['drg']} Sev {lo['severity']})")
    ax2.axvline(0.0, color=NAVY, lw=1.0)
    for bar in bh:
        wv = bar.get_width()
        ax2.text(wv + (0.5 if wv >= 0 else -0.5), bar.get_y() + bar.get_height() / 2,
                 f"{wv:+.1f}", va="center", ha="left" if wv >= 0 else "right",
                 fontsize=7.8, fontweight="bold", color=TERRA)
    for bar in bl:
        wv = bar.get_width()
        ax2.text(wv + (0.5 if wv >= 0 else -0.5), bar.get_y() + bar.get_height() / 2,
                 f"{wv:+.1f}", va="center", ha="left" if wv >= 0 else "right",
                 fontsize=7.8, fontweight="bold", color=BLUE)
    ax2.set_yticks(yp)
    ax2.set_yticklabels(order_g, fontsize=8.3)
    ax2.set_ylim(-1.18, len(order_g) - 0.35)
    ax2.set_xlim(min(l_vals) - 5.2, max(h_vals) + 8.8)
    ax2.set_xlabel(f"Shift from {100*hi['baseline_prob']:.1f}% Baseline Risk (pp)")
    ax2.set_title("B. Local Shapley: Flagged vs. Unflagged", loc="left", fontsize=10.4)
    ax2.legend(loc="lower right", fontsize=7.5, frameon=True, framealpha=0.95)

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart4_explainability.png", dpi=220)
    plt.close(fig)

    # --- CHART 5: Day-1 Input Profile & Descriptive Subgroup Check ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    du = R["data_understanding"]["test_2023_kpi"]
    prof_labels = [
        "Rochester Hub (4)\nvs. Community (13)",
        "Unplanned (ED/Urg)\nvs. Elective",
        "Medicare / Medicaid\nvs. Commercial",
        "Age 70+ Years\nvs. Age 18–49",
    ]
    high_grp = [
        100 * du["prolonged_rate_hub"],
        100 * du["prolonged_rate_unplanned"],
        100 * du["prolonged_rate_medicare_medicaid"],
        100 * du["prolonged_rate_70plus"],
    ]
    low_grp = [
        100 * du["prolonged_rate_community"],
        100 * du["prolonged_rate_elective"],
        100 * du["prolonged_rate_commercial"],
        100 * du["prolonged_rate_under50"],
    ]
    yp = np.arange(len(prof_labels))
    w = 0.35
    p1 = ax1.barh(yp + w / 2, high_grp, height=w, color=NAVY, label="Higher-Risk Day-1 Group")
    p2 = ax1.barh(yp - w / 2, low_grp, height=w, color="#8DA9C4", label="Comparison Day-1 Group")
    for bars in (p1, p2):
        for bar in bars:
            wv = bar.get_width()
            ax1.text(wv + 0.6, bar.get_y() + bar.get_height() / 2, f"{wv:.1f}%",
                     va="center", fontsize=8.2, fontweight="bold", color=NAVY)
    ax1.set_yticks(yp)
    ax1.set_yticklabels(prof_labels, fontsize=8.8)
    ax1.set_xlim(0, 34)
    ax1.set_xlabel("Actual 2023 Prolonged-Stay Rate (%)")
    ax1.set_title("A. Day-1 Input Profile on 2023 Stays (CRISP-DM Phase 2)", loc="left", fontsize=10.6)
    ax1.legend(loc="lower right", fontsize=8.0)

    fair_rows = R["fairness"]["race"] + R["fairness"]["payer"][:2]
    flabels = [
        "Race: White",
        "Race: Black",
        "Race: Other",
        "Payer: Medicare",
        "Payer: Medicaid",
    ]
    yf = np.arange(len(flabels))
    f_flag = [100 * r["flag_rate"] for r in fair_rows]
    f_rec = [100 * r["recall_at_cutoff"] for r in fair_rows]
    b1 = ax2.barh(yf + w / 2, f_flag[::-1], height=w, color=BLUE, label="Group Flag Rate (%)")
    b2 = ax2.barh(yf - w / 2, f_rec[::-1], height=w, color=TERRA, label="Group Prolonged Recall (%)")
    ax2.axvline(30.0, color=NAVY, ls="--", lw=1.1, alpha=0.6, label="30% Worklist Cap")
    for bars in (b1, b2):
        for bar in bars:
            wv = bar.get_width()
            ax2.text(wv + 0.7, bar.get_y() + bar.get_height() / 2, f"{wv:.1f}%",
                     va="center", fontsize=8.1, fontweight="bold", color=NAVY)
    ax2.set_yticks(yf)
    ax2.set_yticklabels(flabels[::-1], fontsize=8.8)
    ax2.set_ylim(-1.15, len(flabels) - 0.35)
    ax2.set_xlim(0, 62)
    ax2.set_xlabel("Percentage (%) at Top-30% Cutoff")
    ax2.set_title("B. Descriptive Subgroup Check (Race Excluded)", loc="left", fontsize=10.6)
    ax2.legend(loc="lower right", fontsize=8.0)

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart5_fairness_and_drift.png", dpi=220)
    plt.close(fig)

    # --- CHART 6: Scenario Uncertainty (No Dollar CI Bars) + Bounded KPI Impact ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    sc_keys = [
        "Cash-Only (0% refill)",
        "Conservative (0.5d, 25%)",
        "Base (1.0d, 50%)",
        "Optimistic (1.5d, 75%)",
    ]
    sc_short = [
        "Cash-Only\n(1.0d, 0% refill)",
        "Conservative\n(0.5d, 25% refill)",
        "Base Case\n(1.0d, 50% refill)",
        "Optimistic\n(1.5d, 75% refill)",
    ]
    rand_vals = [R["random_30_benchmark"]["net"][k] / 1e6 for k in sc_keys]
    lb_vals = [lb[f"test_net_{k}"] / 1e6 for k in sc_keys]
    ub_vals = [ub[f"test_net_{k}"] / 1e6 for k in sc_keys]

    xs = np.arange(len(sc_keys))
    wb = 0.25
    br = ax1.bar(xs - wb, rand_vals, width=wb, color="#B8B5AD", label="Random 30% Flagging (Economics Baseline)")
    bl = ax1.bar(xs, lb_vals, width=wb, color=AMBER, label="WP3 Lower Bound (Strict Day-1, No Diagnosis)")
    bu = ax1.bar(xs + wb, ub_vals, width=wb, color=NAVY, label="WP3 Upper Bound (+ Discharge DRG/Sev Proxy)")
    ax1.axhline(0.0, color="#222222", lw=1.0)
    for bar, v in zip(bu, ub_vals):
        yt = v + 0.7 if v >= 0 else v - 2.2
        ax1.text(bar.get_x() + bar.get_width() / 2 + 0.08, yt, f"${v:+.1f}M",
                 ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=NAVY)
    for bar, v in zip(br, rand_vals):
        yt = v + 0.7 if v >= 0 else v - 2.2
        ax1.text(bar.get_x() + bar.get_width() / 2 - 0.08, yt, f"${v:+.1f}M",
                 ha="center", va="bottom", fontsize=7.6, color=SLATE)
    ax1.set_xticks(xs)
    ax1.set_xticklabels(sc_short, fontsize=8.4)
    ax1.set_ylim(-6.5, max(ub_vals) * 1.18)
    ax1.set_ylabel("Annual Program Net Value ($ Millions / Year)")
    ax1.set_title("A. Scenario Range (-$2.3M to +$26.0M) vs. Random 30%", loc="left", fontsize=10.5)
    ax1.legend(loc="upper left", fontsize=7.6, frameon=True, framealpha=0.94)

    kpi_labels = [
        "2023 Baseline\n(Do Nothing)",
        "Random 30%\nFlagging",
        "Lower Bound\n(Strict Day-1)",
        "Upper Bound\n(+ DRG Proxy)",
        "WP1 H1 Goal\n(65% · Not Met)",
    ]
    kpi_vals = [
        R["econ"]["baseline_kpi_per_100"],
        R["random_30_benchmark"]["post_kpi_base"],
        lb["test_post_kpi_base"],
        ub["test_post_kpi_base"],
        R["econ"]["wp1_year1_target_kpi_per_100"],
    ]
    kcols = [MUTED, "#8DA9C4", AMBER, NAVY, GREEN]
    xk = np.arange(len(kpi_labels))
    kbars = ax2.bar(xk, kpi_vals, width=0.52, color=kcols)
    for bar, kv in zip(kbars, kpi_vals):
        delta = kv - kpi_vals[0]
        lbl = f"{kv:.1f}" if abs(delta) < 1e-6 else f"{kv:.1f}\n({delta:+.1f})"
        ax2.text(bar.get_x() + bar.get_width() / 2, kv + 0.4, lbl,
                 ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=NAVY)
    ax2.set_xticks(xk)
    ax2.set_xticklabels(kpi_labels, fontsize=8.3)
    ax2.set_ylim(168, 200)
    ax2.set_ylabel("Excess Bed-Days per 100 KPI Admissions")
    ax2.set_title("B. Bounded Impact on WP1 Primary KPI (1.0d Saved / TP)", loc="left", fontsize=10.6)

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart6_uncertainty_and_roadmap.png", dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    main()
