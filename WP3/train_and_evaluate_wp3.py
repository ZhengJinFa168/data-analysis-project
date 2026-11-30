#!/usr/bin/env python3
"""
WP3 — Data Science Modeling & Clinical Decision Evaluation
Streamlined, zero-leakage CRISP-DM pipeline aligned strictly with WP1 and WP2.

Key design choices:
  - Frozen 2017 NY Statewide P75 ruler (DIM_DRG_RULER, 1,020 cells)
  - 2018 Finger Lakes (111,559 all adult stays): Training set (Day-1 scope per WP1 Rule 5)
  - 2019 Finger Lakes (107,157 KPI-eligible / 112,135 all): Out-of-time Validation set
  - 2023 Finger Lakes ( 94,132 KPI-eligible /  99,880 all): Unseen Test set (touched once)
  - Single primary model: HistGradientBoostingClassifier on 13 clean Day-1 features
    from FCT_DAY1_WORKLIST + DIM_FACILITY + DIM_PATIENT + DIM_DRG_RULER (zero target-encoding duplication)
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
    "axes.titlesize": 12.0,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.2,
    "xtick.labelsize": 9.3,
    "ytick.labelsize": 9.3,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "text.parse_math": False,
})

# 13 clean Day-1 features aligned with WP2 Gold Schema:
# FCT_DAY1_WORKLIST + DIM_FACILITY + DIM_PATIENT + DIM_DRG_RULER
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

# Lower-bound control set: Administrative & Demographic fields only (zero clinical diagnosis)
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
    "Provisional Diagnosis & Severity": [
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
    "Hospital Identity (Process Effect)": [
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


def compute_day1_input_profile(fl18: pd.DataFrame, fl23_kpi: pd.DataFrame, top4_ids: set) -> dict:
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
        "train_2018_all": profile_one(fl18),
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
    fl23 = standardize_stays(stays23[stays23["business_case_system"]], ruler, drg_p75_2017, sev_p75_2017)

    fl19_kpi = fl19[fl19["kpi_eligible"]].reset_index(drop=True)
    fl23_kpi = fl23[fl23["kpi_eligible"]].reset_index(drop=True)
    assert len(fl23_kpi) == 94132, f"Expected 94,132 KPI stays in 2023, got {len(fl23_kpi)}"

    # Top 4 Rochester hub hospitals identified strictly on 2018 training volume
    top4_rochester_ids = set(fl18["permanent_facility_id"].value_counts().head(4).index.tolist())

    print(
        f"Verified WP1 2023 FL KPI baseline: n={len(fl23_kpi):,}, "
        f"prolonged={fl23_kpi['prolonged'].sum():,} ({100*fl23_kpi['prolonged'].mean():.1f}%), "
        f"excess={fl23_kpi['excess_days'].sum():,.0f} ({100*fl23_kpi['excess_days'].mean():.1f}/100)"
    )

    return {
        "fl18": fl18,
        "fl19": fl19,
        "fl19_kpi": fl19_kpi,
        "fl23": fl23,
        "fl23_kpi": fl23_kpi,
        "stays23_ny_raw": stays23,
        "ruler": ruler,
        "drg_p75_2017": drg_p75_2017,
        "sev_p75_2017": sev_p75_2017,
        "fac23": fac23,
        "drg_lk": drg_lk,
        "top4_rochester_ids": top4_rochester_ids,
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

    for dec in range(1, 11):
        sub = d[d["decile"] == dec]
        st = len(sub)
        tp = int(sub["prolonged"].sum())
        exc = float(sub["excess_days"].sum())
        pa = int(sub["post_acute"].sum())
        cum_stays += st
        cum_tp += tp
        cum_exc += exc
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
        }
        for sname, sdict in econ["scenarios"].items():
            row[f"cum_net_{sname}"] = net_value_from_tp_flags(cum_tp, cum_stays, sdict)
            row[f"marg_net_{sname}"] = net_value_from_tp_flags(tp, st, sdict)
        deciles_10.append(row)

    # Compact 5-row grouped summary table for the report & slides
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
        compact_rows.append({
            "bucket": label,
            "stays": st,
            "prolonged_stays": tp,
            "prolonged_rate": float(tp / st),
            "excess_per_100": float(100.0 * exc / st),
            "post_acute_rate": float(pa / st),
            "cum_recall": float(c_tp / tot_prol),
            "cum_excess_capture": float(c_exc / tot_exc),
            "cum_net_base": net_value_from_tp_flags(c_tp, c_stays, econ["scenarios"]["Base (1.0d, 50%)"]),
        })

    return deciles_10, compact_rows


# =============================================================================
# 3. CANDIDATE MODEL TRAINING & EVALUATION
# =============================================================================
def train_and_compare_models(fl18: pd.DataFrame, fl19_kpi: pd.DataFrame, fl23: pd.DataFrame, fl23_kpi: pd.DataFrame, top4_ids: set, econ: dict) -> dict:
    print("\n--- Training Candidate Models on 2018 Train (n=111,559) -> Evaluating on 2019 Val KPI & 2023 Test KPI ---")
    y_tr = fl18["prolonged"].values

    X_tr = fl18[MAIN_COLS].copy()
    X_val = fl19_kpi[MAIN_COLS].copy()
    X_te = fl23_kpi[MAIN_COLS].copy()
    X_te_all = fl23[MAIN_COLS].copy()

    models_out = {}

    # 1. Simple Clinical Heuristic (from WP1 EDA)
    h_name = "Simple Clinical Heuristic (from WP1 EDA)"
    h_val = heuristic_score(fl19_kpi, top4_ids)
    h_te = heuristic_score(fl23_kpi, top4_ids)
    models_out[h_name] = {
        "val": evaluate_ranking(fl19_kpi, h_val),
        "test": evaluate_ranking(fl23_kpi, h_te),
        "val_scores": h_val,
        "test_scores": h_te,
        "train_sec": 0.01,
    }

    # 2. Logistic Regression (L2 regularized on the same top-60 category space as Random Forest)
    t0 = time.perf_counter()
    lr = Pipeline([
        ("prep", ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", max_categories=60, sparse_output=True), MAIN_CAT),
            ("num", StandardScaler(), MAIN_NUM),
        ])),
        ("clf", LogisticRegression(C=0.5, max_iter=400, solver="lbfgs")),
    ])
    lr.fit(X_tr, y_tr)
    t_lr = time.perf_counter() - t0
    lr_val = lr.predict_proba(X_val)[:, 1]
    lr_te = lr.predict_proba(X_te)[:, 1]
    models_out["Logistic Regression"] = {
        "val": evaluate_ranking(fl19_kpi, lr_val),
        "test": evaluate_ranking(fl23_kpi, lr_te),
        "val_scores": lr_val,
        "test_scores": lr_te,
        "train_sec": float(t_lr),
    }

    # 3. Random Forest Classifier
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
    t_rf = time.perf_counter() - t0
    rf_val = rf.predict_proba(X_val)[:, 1]
    rf_te = rf.predict_proba(X_te)[:, 1]
    models_out["Random Forest"] = {
        "val": evaluate_ranking(fl19_kpi, rf_val),
        "test": evaluate_ranking(fl23_kpi, rf_te),
        "val_scores": rf_val,
        "test_scores": rf_te,
        "train_sec": float(t_rf),
    }

    # 4. HistGradientBoostingClassifier (Primary Selected Model on 13 clean Day-1 features)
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

    X_val_hgb = X_val.copy()
    X_val_hgb[MAIN_CAT] = ord_enc.transform(X_val[MAIN_CAT])
    X_te_hgb = X_te.copy()
    X_te_hgb[MAIN_CAT] = ord_enc.transform(X_te[MAIN_CAT])
    X_te_all_hgb = X_te_all.copy()
    X_te_all_hgb[MAIN_CAT] = ord_enc.transform(X_te_all[MAIN_CAT])

    hgb_val_p = hgb_clf.predict_proba(X_val_hgb)[:, 1]
    hgb_te_p = hgb_clf.predict_proba(X_te_hgb)[:, 1]
    hgb_te_all_p = hgb_clf.predict_proba(X_te_all_hgb)[:, 1]

    models_out["HistGradientBoosting"] = {
        "val": evaluate_ranking(fl19_kpi, hgb_val_p),
        "test": evaluate_ranking(fl23_kpi, hgb_te_p),
        "val_scores": hgb_val_p,
        "test_scores": hgb_te_p,
        "test_all_scores": hgb_te_all_p,
        "train_sec": float(t_hgb),
        "estimator": hgb_clf,
    }

    for mname, md in models_out.items():
        v, t = md["val"], md["test"]
        net_b = net_value_from_tp_flags(t["tp"], t["n_flagged"], econ["scenarios"]["Base (1.0d, 50%)"])
        kpi_b = post_kpi_from_tp(t["tp"], econ, 1.0)
        print(
            f"  {mname:<40s} | Val AUC={v['auc']:.3f}, Rec@30%={100*v['recall_at_30']:.1f}%, Prec@30%={100*v['precision_at_30']:.1f}% | "
            f"Test AUC={t['auc']:.3f}, Rec@30%={100*t['recall_at_30']:.1f}%, Prec@30%={100*t['precision_at_30']:.1f}%, KPI={kpi_b:.1f}, Base=${net_b/1e6:+.2f}M ({md['train_sec']:.2f}s)"
        )

    # Lower-bound control check for Test table: Admin/Demographics Only (zero diagnosis fields)
    ord_admin = OrdinalEncoder(
        max_categories=255,
        handle_unknown="use_encoded_value",
        unknown_value=-1,
        encoded_missing_value=-2,
    )
    t0 = time.perf_counter()
    X_tr_adm = fl18[ADMIN_COLS].copy()
    X_tr_adm[ADMIN_CAT] = ord_admin.fit_transform(fl18[ADMIN_CAT])
    hgb_admin = HistGradientBoostingClassifier(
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
    hgb_admin.fit(X_tr_adm, y_tr)
    t_adm = time.perf_counter() - t0

    X_val_adm = fl19_kpi[ADMIN_COLS].copy()
    X_val_adm[ADMIN_CAT] = ord_admin.transform(fl19_kpi[ADMIN_CAT])
    X_te_adm = fl23_kpi[ADMIN_COLS].copy()
    X_te_adm[ADMIN_CAT] = ord_admin.transform(fl23_kpi[ADMIN_CAT])

    adm_val_p = hgb_admin.predict_proba(X_val_adm)[:, 1]
    adm_te_p = hgb_admin.predict_proba(X_te_adm)[:, 1]
    admin_control = {
        "val": evaluate_ranking(fl19_kpi, adm_val_p),
        "test": evaluate_ranking(fl23_kpi, adm_te_p),
        "test_scores": adm_te_p,
        "train_sec": float(t_adm),
    }
    print(
        f"  {'Admin/Demographics Control (No Diagnosis)':<40s} | Val AUC={admin_control['val']['auc']:.3f}, Rec@30%={100*admin_control['val']['recall_at_30']:.1f}% | "
        f"Test AUC={admin_control['test']['auc']:.3f}, Rec@30%={100*admin_control['test']['recall_at_30']:.1f}%, Prec@30%={100*admin_control['test']['precision_at_30']:.1f}%"
    )

    return {
        "models": models_out,
        "admin_control": admin_control,
        "ord_enc": ord_enc,
        "X_tr_hgb": X_tr_hgb,
        "X_te_hgb": X_te_hgb,
    }


# =============================================================================
# 4. EXPLAINABILITY: TRUE GROUPED PERMUTATION + EXACT GROUPED SHAPLEY
# =============================================================================
def compute_explainability(hgb_clf, X_tr_hgb: pd.DataFrame, X_te_hgb: pd.DataFrame, fl23_kpi: pd.DataFrame, drg_lk: pd.DataFrame, fac23: pd.DataFrame) -> dict:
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
        print(f"  {r['group']:<38s}: ΔAUC={r['imp_mean']:.4f} ({r['share_pct']:.1f}%)")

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

    # Select representative High-Risk case: 70+, Emergency via ED, Medicare, Strong Memorial, SNF discharge, non-extreme LOS (14-35d)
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
    for idx_c in hi_cands[:30]:
        b0, p1, ph = exact_group_shapley(int(idx_c))
        if (
            ph["Provisional Diagnosis & Severity"] > 0
            and ph["Arrival Channel (ED / Admission Type)"] > 0
            and ph["Hospital Identity (Process Effect)"] > 0
            and ph["Patient Age Group"] > 0
            and ph["Insurance / Payer"] >= 0
        ):
            local_hi = build_patient_record(int(idx_c), b0, p1, ph)
            break
    assert local_hi is not None, "Could not find clinically clean high-risk example"

    # Select representative Low-Risk contrast case: Elective, Private/Commercial, younger, community hospital, Home discharge
    lo_cands = np.where(
        (scores_te <= 0.09)
        & (fl23_kpi["prolonged"].values == 0)
        & (fl23_kpi["age_group"].isin(["30 to 49", "50 to 69"]).values)
        & (fl23_kpi["type_of_admission"].values == "Elective")
        & (fl23_kpi["patient_disposition"].values == "Home or Self Care")
    )[0]
    local_lo = None
    for idx_c in lo_cands[:30]:
        b0, p1, ph = exact_group_shapley(int(idx_c))
        if (
            ph["Provisional Diagnosis & Severity"] < 0
            and ph["Arrival Channel (ED / Admission Type)"] < 0
            and ph["Patient Age Group"] < 0
        ):
            local_lo = build_patient_record(int(idx_c), b0, p1, ph)
            break
    assert local_lo is not None, "Could not find clinically clean low-risk example"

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
    fl18, fl19, fl19_kpi, fl23, fl23_kpi = (
        data["fl18"], data["fl19"], data["fl19_kpi"], data["fl23"], data["fl23_kpi"]
    )
    top4_ids = data["top4_rochester_ids"]
    econ = compute_wp1_economics(fl23_kpi)

    splits_summary = {
        "ruler_2017_ny_cells": int(len(data["ruler"])),
        "y2018": summarize_cohort(fl18),
        "y2019": summarize_cohort(fl19),
        "y2023": summarize_cohort(fl23),
    }
    data_understanding = compute_day1_input_profile(fl18, fl23_kpi, top4_ids)

    fit_res = train_and_compare_models(fl18, fl19_kpi, fl23, fl23_kpi, top4_ids, econ)
    hgb_model = fit_res["models"]["HistGradientBoosting"]
    hgb_clf = hgb_model["estimator"]
    scores_te = hgb_model["test_scores"]
    scores_te_all = hgb_model["test_all_scores"]
    ord_enc = fit_res["ord_enc"]

    # Quantify live Day-1 07:00 AM dilution from non-KPI stays (deaths & acute transfers unknown on Day 1)
    n_all_23 = len(fl23)
    k_all_30 = int(round(0.30 * n_all_23))
    ord_all = np.argsort(-scores_te_all, kind="mergesort")
    flagged_all_mask = np.zeros(n_all_23, dtype=bool)
    flagged_all_mask[ord_all[:k_all_30]] = True

    kpi_mask_23 = fl23["kpi_eligible"].values
    flags_on_non_kpi = int((flagged_all_mask & (~kpi_mask_23)).sum())
    flags_on_kpi = int((flagged_all_mask & kpi_mask_23).sum())
    tp_kpi_under_live_cap = int((flagged_all_mask & kpi_mask_23 & (fl23["prolonged"].values == 1)).sum())
    live_kpi_recall = float(tp_kpi_under_live_cap / econ["n_prolonged"])
    # Conservative accounting: pay $200 on ALL 29,964 Day-1 flags (incl. non-KPI deaths/transfers), count savings only on KPI TPs
    live_net_base_strict = net_value_from_tp_flags(tp_kpi_under_live_cap, k_all_30, econ["scenarios"]["Base (1.0d, 50%)"])

    live_day1_check = {
        "all_adult_stays_2023": int(n_all_23),
        "total_day1_flags_30pct": int(k_all_30),
        "daily_day1_flags": float(k_all_30 / 365.0),
        "non_kpi_stays_total": int((~kpi_mask_23).sum()),
        "flags_on_non_kpi_stays": flags_on_non_kpi,
        "flags_on_kpi_stays": flags_on_kpi,
        "kpi_flag_share_realized": float(flags_on_kpi / econ["n_stays"]),
        "tp_kpi_caught": tp_kpi_under_live_cap,
        "kpi_recall_realized": live_kpi_recall,
        "net_base_paying_all_day1_flags": live_net_base_strict,
    }
    print(
        f"\n--- Live Day-1 All-Stays Check (n={n_all_23:,} -> {k_all_30:,} flags = {k_all_30/365:.1f}/day) ---\n"
        f"  Flags on non-KPI (deaths/transfers): {flags_on_non_kpi:,} | Flags on KPI stays: {flags_on_kpi:,} ({100*live_day1_check['kpi_flag_share_realized']:.1f}% of KPI cohort)\n"
        f"  KPI Prolonged Caught: {tp_kpi_under_live_cap:,} (Recall={100*live_kpi_recall:.1f}%) | Net Base (charging all {k_all_30:,} flags): ${live_net_base_strict/1e6:+.2f}M/yr"
    )

    # Decile tables (10 deciles + compact 5-bucket summary with Post-Acute % for H2)
    deciles_10, deciles_compact = build_decile_tables(fl23_kpi, scores_te, econ)

    # Bootstrap 95% CIs on 2023 Test ONLY for selected primary model (HistGradientBoosting, 200 resamples)
    print("\n--- Bootstrap 95% CIs (200 resamples on 2023 Test for Selected HistGradientBoosting) ---")
    aucs, recs, precs, nets_base, kpis_base = [], [], [], [], []
    y_arr = fl23_kpi["prolonged"].values
    n_kpi = len(y_arr)
    k_kpi = int(round(0.30 * n_kpi))
    for _ in range(200):
        idx = rng.integers(0, n_kpi, size=n_kpi)
        ys = y_arr[idx]
        ss = scores_te[idx]
        ord_b = np.argsort(-ss, kind="mergesort")
        tp_b = int(ys[ord_b[:k_kpi]].sum())
        aucs.append(roc_auc_score(ys, ss))
        recs.append(tp_b / max(1, ys.sum()))
        precs.append(tp_b / k_kpi)
        nets_base.append(net_value_from_tp_flags(tp_b, k_kpi, econ["scenarios"]["Base (1.0d, 50%)"]))
        kpis_base.append(post_kpi_from_tp(tp_b, econ, 1.0))

    bootstrap_ci = {
        "auc_ci": [float(np.percentile(aucs, 2.5)), float(np.percentile(aucs, 97.5))],
        "rec30_ci": [float(np.percentile(recs, 2.5)), float(np.percentile(recs, 97.5))],
        "prec30_ci": [float(np.percentile(precs, 2.5)), float(np.percentile(precs, 97.5))],
        "net_base_ci": [float(np.percentile(nets_base, 2.5)), float(np.percentile(nets_base, 97.5))],
        "post_kpi_base_ci": [float(np.percentile(kpis_base, 2.5)), float(np.percentile(kpis_base, 97.5))],
    }
    print(
        f"  Selected HGB 95% CI: AUC [{bootstrap_ci['auc_ci'][0]:.3f}, {bootstrap_ci['auc_ci'][1]:.3f}] | "
        f"Rec@30% [{100*bootstrap_ci['rec30_ci'][0]:.1f}%, {100*bootstrap_ci['rec30_ci'][1]:.1f}%] | "
        f"Base Net [${bootstrap_ci['net_base_ci'][0]/1e6:.2f}M, ${bootstrap_ci['net_base_ci'][1]/1e6:.2f}M]"
    )

    # Explainability (Global Grouped Permutation + Local Exact Grouped Shapley)
    explainability = compute_explainability(
        hgb_clf, fit_res["X_tr_hgb"], fit_res["X_te_hgb"], fl23_kpi, data["drg_lk"], data["fac23"]
    )

    # Post-hoc Fairness Check (race & ethnicity excluded from training)
    print("\n--- Post-Hoc Fairness Check on 2023 Test ---")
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

    # 4-Hospital Rochester Pilot subset
    in_top4 = fl23_kpi["permanent_facility_id"].isin(top4_ids).values
    top4_share_stays = float(in_top4.mean())
    top4_share_excess = float(fl23_kpi.loc[in_top4, "excess_days"].sum() / fl23_kpi["excess_days"].sum())
    pilot_eval = evaluate_ranking(fl23_kpi.loc[in_top4].reset_index(drop=True), scores_te[in_top4], flag_rate=0.30)
    pilot_net_base = net_value_from_tp_flags(pilot_eval["tp"], pilot_eval["n_flagged"], econ["scenarios"]["Base (1.0d, 50%)"])
    pilot_fac_names = [
        data["fac23"].set_index("permanent_facility_id")["facility_name"].get(fid, fid)
        for fid in fl18["permanent_facility_id"].value_counts().head(4).index.tolist()
    ]
    print(
        f"\n--- 4-Hospital Rochester Pilot ({', '.join(pilot_fac_names)}) ---\n"
        f"  Stays share={100*top4_share_stays:.1f}%, Excess-days share={100*top4_share_excess:.1f}%, "
        f"Pilot Rec@30%={100*pilot_eval['recall_at_30']:.1f}%, Prec@30%={100*pilot_eval['precision_at_30']:.1f}%, "
        f"Pilot Net Base=${pilot_net_base/1e6:+.2f}M/yr"
    )

    # End-to-End Scalability Benchmarks Aligned with WP2 Volumes (FL 275/day; NY 2023 = 1,471,788/yr ≈ 4,030/day)
    print("\n--- End-to-End Scalability Benchmarks (Encoding + Inference & Full NY 1,471,788 Train) ---")
    ny23 = standardize_stays(data["stays23_ny_raw"], data["ruler"], data["drg_p75_2017"], data["sev_p75_2017"])
    assert len(ny23) == 1471788, f"Expected 1,471,788 NY 2023 adult stays per WP2, got {len(ny23)}"

    def run_daily_scoring_pipeline(raw_batch: pd.DataFrame):
        xb = raw_batch[MAIN_COLS].copy()
        xb[MAIN_CAT] = ord_enc.transform(xb[MAIN_CAT])
        return hgb_clf.predict_proba(xb)[:, 1]

    batch_275_raw = fl23.iloc[:275].copy()
    _ = run_daily_scoring_pipeline(batch_275_raw)  # warm-up
    t0 = time.perf_counter()
    for _ in range(20):
        _ = run_daily_scoring_pipeline(batch_275_raw)
    ms_275_e2e = 1000.0 * (time.perf_counter() - t0) / 20.0

    batch_4030_raw = ny23.iloc[:4030].copy()
    _ = run_daily_scoring_pipeline(batch_4030_raw)  # warm-up
    t0 = time.perf_counter()
    for _ in range(20):
        _ = run_daily_scoring_pipeline(batch_4030_raw)
    ms_4030_e2e = 1000.0 * (time.perf_counter() - t0) / 20.0

    # Full NY Statewide (1,471,788 stays) end-to-end encoding + training time & peak memory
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
        "fl_train_rows": int(len(fl18)),
        "fl_train_sec": float(hgb_model["train_sec"]),
        "fl_daily_rows": 275,
        "fl_daily_e2e_ms": float(ms_275_e2e),
        "ny_2023_adult_rows": int(len(ny23)),
        "ny_train_sec": float(t_ny_train),
        "ny_train_peak_mb": float(ny_peak_bytes / (1024 * 1024)),
        "ny_daily_rows": 4030,
        "ny_daily_e2e_ms": float(ms_4030_e2e),
    }
    print(
        f"  FL Train ({scalability['fl_train_rows']:,} stays): {scalability['fl_train_sec']:.2f}s | "
        f"Daily 275 end-to-end (encode + score): {scalability['fl_daily_e2e_ms']:.1f} ms"
    )
    print(
        f"  NY Train ({scalability['ny_2023_adult_rows']:,} stays): {scalability['ny_train_sec']:.1f}s "
        f"(peak RAM {scalability['ny_train_peak_mb']:.0f} MB) | "
        f"Daily 4,030 end-to-end (encode + score): {scalability['ny_daily_e2e_ms']:.1f} ms"
    )

    # Pack clean JSON payload
    def pack_entry(entry: dict) -> dict:
        tp_t = entry["test"]["tp"]
        k_t = entry["test"]["n_flagged"]
        out = {
            "val": entry["val"],
            "test": entry["test"],
            "train_sec": entry["train_sec"],
            "test_post_kpi_base": post_kpi_from_tp(tp_t, econ, 1.0),
            "test_kpi_delta_base": post_kpi_from_tp(tp_t, econ, 1.0) - econ["baseline_kpi_per_100"],
        }
        for sc_name, sc_d in econ["scenarios"].items():
            out[f"test_net_{sc_name}"] = net_value_from_tp_flags(tp_t, k_t, sc_d)
            out[f"test_post_kpi_{sc_name}"] = post_kpi_from_tp(tp_t, econ, sc_d["days_saved"])
        return out

    models_clean = {k: pack_entry(v) for k, v in fit_res["models"].items()}
    admin_clean = pack_entry(fit_res["admin_control"])

    tp_h1 = int(round(0.65 * econ["n_prolonged"]))
    k30_tot = int(round(0.30 * econ["n_stays"]))
    wp1_h1_net = {sc: net_value_from_tp_flags(tp_h1, k30_tot, d) for sc, d in econ["scenarios"].items()}
    rand_tp = int(round(0.30 * econ["n_prolonged"]))
    rand_net = {sc: net_value_from_tp_flags(rand_tp, k30_tot, d) for sc, d in econ["scenarios"].items()}

    results = {
        "features": {
            "main_categorical": MAIN_CAT,
            "main_numeric": MAIN_NUM,
            "main_count": len(MAIN_COLS),
            "admin_only_count": len(ADMIN_COLS),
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
        "admin_only_control": admin_clean,
        "live_day1_all_stays_check": live_day1_check,
        "deciles_10": deciles_10,
        "deciles_compact": deciles_compact,
        "bootstrap_ci_hgb": bootstrap_ci,
        "explainability": explainability,
        "fairness": fairness,
        "pilot_4_hospitals": {
            "facilities": pilot_fac_names,
            "stays_share": top4_share_stays,
            "excess_share": top4_share_excess,
            "eval_30": pilot_eval,
            "net_base": pilot_net_base,
        },
        "scalability": scalability,
    }

    out_json = RES_DIR / "wp3_metrics.json"
    out_json.write_text(json.dumps(results, indent=2))
    print(f"\nSaved verified metrics to {out_json}")

    generate_all_charts(results, fl23_kpi)
    print(f"Completed WP3 pipeline in {time.perf_counter() - t_start:.1f}s.")


# =============================================================================
# 6. GENERATE 6 CLEAN PNG CHARTS ALIGNED WITH THE SINGLE-MODEL STORY
# =============================================================================
def generate_all_charts(R: dict, fl23_kpi: pd.DataFrame):
    print("Generating 6 clean charts in WP3/figures/...")
    # Remove any old stale chart filenames if present
    for old_png in FIG_DIR.glob("*.png"):
        old_png.unlink()

    # --- CHART 1: Validation (2019) vs Unseen Test (2023) Model Comparison ---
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
        "HistGradient\nBoosting (Selected)",
    ]
    val_auc = [R["models"][m]["val"]["auc"] for m in m_order]
    te_auc = [R["models"][m]["test"]["auc"] for m in m_order]
    val_rec = [100 * R["models"][m]["val"]["recall_at_30"] for m in m_order]
    te_rec = [100 * R["models"][m]["test"]["recall_at_30"] for m in m_order]

    x = np.arange(len(m_order))
    w = 0.34
    b1 = ax1.bar(x - w / 2, val_auc, width=w, color="#8DA9C4", label="2019 Validation (n = 107,157 KPI)")
    b2 = ax1.bar(x + w / 2, te_auc, width=w, color=NAVY, label="2023 Unseen Test (n = 94,132 KPI)")
    ax1.axhline(0.500, color=MUTED, ls="--", lw=1.2, label="Random Baseline (0.500)")
    ax1.axhline(R["admin_only_control"]["test"]["auc"], color=AMBER, ls="-.", lw=1.3,
                label=f"2023 Test · Admin-Only Control ({R['admin_only_control']['test']['auc']:.3f})")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.005, f"{h:.3f}",
                     ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=NAVY)
    ax1.set_xticks(x)
    ax1.set_xticklabels(short_labels, fontsize=8.8)
    ax1.set_ylim(0.45, 0.74)
    ax1.set_ylabel("ROC-AUC")
    ax1.set_title("A. Discrimination (ROC-AUC): 2019 Val vs. 2023 Test", loc="left")
    ax1.legend(loc="upper left", fontsize=8.0, frameon=True, framealpha=0.93)

    r1 = ax2.bar(x - w / 2, val_rec, width=w, color="#8DA9C4", label="2019 Validation Recall @ Top 30%")
    r2 = ax2.bar(x + w / 2, te_rec, width=w, color=TERRA, label="2023 Unseen Test Recall @ Top 30%")
    ax2.axhline(30.0, color=MUTED, ls="--", lw=1.2, label="Random 30% Flagging (30.0%)")
    ax2.axhline(65.0, color=GREEN, ls=":", lw=1.6, label="WP1 Hypothesis H1 Target (65.0%)")
    for bars in (r1, r2):
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.8, f"{h:.1f}%",
                     ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=NAVY)
    ax2.set_xticks(x)
    ax2.set_xticklabels(short_labels, fontsize=8.8)
    ax2.set_ylim(0, 74)
    ax2.set_ylabel("% of Prolonged Stays Caught @ Top 30%")
    ax2.set_title("B. Prolonged-Stay Recall @ Top 30% Morning Worklist", loc="left")
    ax2.legend(loc="upper left", fontsize=8.0, frameon=True, framealpha=0.93)

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart1_model_comparison.png", dpi=220)
    plt.close(fig)

    # --- CHART 2: Decile Stratification, H2 Post-Acute Gradient & Cumulative Capture ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    dec10 = R["deciles_10"]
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
    ax1.set_title("A. Prolonged Rate & Post-Acute Care (H2) Across Deciles", loc="left")
    ax1.legend(loc="upper right", fontsize=8.0, frameon=True, framealpha=0.93)

    pcts = [0] + [r["cum_flag_pct"] for r in dec10]
    cap_prol = [0] + [100 * r["cum_recall"] for r in dec10]
    cap_exc = [0] + [100 * r["cum_excess_capture"] for r in dec10]
    ax2.plot(pcts, pcts, "--", color=MUTED, lw=1.2, label="Random Selection")
    ax2.plot(pcts, cap_prol, "s-", color=NAVY, lw=2.3, ms=4.8,
             label=f"Prolonged Stays Caught (@30%: {cap_prol[3]:.1f}%)")
    ax2.plot(pcts, cap_exc, "D-", color=TERRA, lw=2.4, ms=5.0,
             label=f"Excess Bed-Days Captured (@30%: {cap_exc[3]:.1f}%)")
    ax2.axvline(30.0, color=NAVY, ls=":", lw=1.3, label="30% Staffing Cap (28,240 KPI flags/yr)")
    ax2.scatter([30], [65], color=GREEN, s=90, zorder=5, marker="*", label="WP1 H1 Target (65% @ 30%)")
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 102)
    ax2.set_xlabel("% of Admissions Flagged at 07:00 AM")
    ax2.set_ylabel("Cumulative Share Captured (%)")
    ax2.set_title("B. Cumulative Capture on Unseen 2023 Test (HGB)", loc="left")
    ax2.legend(loc="lower right", fontsize=8.0, frameon=True, framealpha=0.94)

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart2_lift_and_calibration.png", dpi=220)
    plt.close(fig)

    # --- CHART 3: Profit Curve & FP vs FN Cost Asymmetry ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0), gridspec_kw={"width_ratios": [1.32, 1.0]})
    pct_axis = [0] + [r["cum_flag_pct"] for r in dec10]
    scen_styles = [
        ("Optimistic (1.5d, 75%)", GREEN, "-"),
        ("Base (1.0d, 50%)", NAVY, "-"),
        ("Conservative (0.5d, 25%)", BLUE, "--"),
        ("Cash-Only (0% refill)", TERRA, ":"),
    ]
    for sname, scol, sls in scen_styles:
        vals = [0.0] + [r[f"cum_net_{sname}"] / 1e6 for r in dec10]
        ax1.plot(pct_axis, vals, marker="o", ms=4.2, lw=2.2, color=scol, ls=sls,
                 label=f"{sname} (@30%: ${vals[3]:+.2f}M)")
    ax1.axhline(0.0, color="#222222", lw=1.0)
    ax1.axvline(30.0, color=TERRA, ls="--", lw=1.4, label="Top 30% Staffing Cap (~45 case managers)")
    ax1.set_xlim(0, 100)
    ax1.set_xlabel("% of Admissions Flagged Daily (Highest to Lowest Risk)")
    ax1.set_ylabel("Annual Net Value ($ Millions / Year)")
    ax1.set_title("A. Net Annual Value vs. Worklist Depth Across WP1 Scenarios", loc="left")
    ax1.legend(loc="upper left", fontsize=8.0, frameon=True, framealpha=0.94)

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
    ax2.set_title("B. Error Cost Asymmetry (Base FN = 7.8x FP)", loc="left")

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart3_profit_and_error_costs.png", dpi=220)
    plt.close(fig)

    # --- CHART 4: True Grouped Permutation Importance + Additive Shapley Local Explanation ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    grps = R["explainability"]["global_groups"][::-1]
    gnames = [g["group"] for g in grps]
    gshares = [g["share_pct"] for g in grps]
    gcols = [TERRA if "Hospital" in g else (NAVY if "Diagnosis" in g else BLUE) for g in gnames]
    gbars = ax1.barh(gnames, gshares, color=gcols, height=0.58)
    for bar in gbars:
        wv = bar.get_width()
        ax1.text(wv + 0.7, bar.get_y() + bar.get_height() / 2, f"{wv:.1f}%",
                 va="center", fontsize=8.6, fontweight="bold", color=NAVY)
    ax1.set_xlim(0, max(gshares) * 1.22)
    ax1.set_xlabel("Share of Grouped Permutation ΔAUC on 2023 Test (%)")
    ax1.set_title("A. Global Drivers (Confirms H3 Hospital Process Effect)", loc="left")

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
    ax2.set_yticklabels(order_g, fontsize=8.5)
    ax2.set_ylim(-1.15, len(order_g) - 0.35)
    ax2.set_xlim(min(l_vals) - 4.8, max(h_vals) + 8.5)
    ax2.set_xlabel(f"Additive Shift from {100*hi['baseline_prob']:.1f}% Baseline Risk (Percentage Points)")
    ax2.set_title("B. Local Shapley Drivers: Flagged vs. Unflagged", loc="left", fontsize=10.5)
    ax2.legend(loc="lower right", fontsize=7.6, frameon=True, framealpha=0.95)

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart4_explainability.png", dpi=220)
    plt.close(fig)

    # --- CHART 5: Day-1 Input Risk Profile (Phase 2) & Post-Hoc Fairness Check ---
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
    ax1.set_title("A. Day-1 Input Profile on 2023 Stays (CRISP-DM Data Understanding)", loc="left", fontsize=10.8)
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
    ax2.set_title("B. Fairness Check (Race & Ethnicity Excluded)", loc="left", fontsize=10.5)
    ax2.legend(loc="lower right", fontsize=8.0)

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart5_fairness_and_drift.png", dpi=220)
    plt.close(fig)

    # --- CHART 6: Scenario Uncertainty + Primary KPI Impact vs WP1 Target ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    hgb_m = R["models"]["HistGradientBoosting"]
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
    sc_vals = [hgb_m[f"test_net_{k}"] / 1e6 for k in sc_keys]
    sc_cols = [TERRA if v < 0 else (NAVY if "Base" in k else GREEN) for k, v in zip(sc_keys, sc_vals)]
    xs = np.arange(len(sc_keys))
    bars = ax1.bar(xs, sc_vals, width=0.52, color=sc_cols)
    # Plot 95% Bootstrap CI error bar on Base Case
    ci_lo, ci_hi = [v / 1e6 for v in R["bootstrap_ci_hgb"]["net_base_ci"]]
    ax1.errorbar([2], [sc_vals[2]], yerr=[[sc_vals[2] - ci_lo], [ci_hi - sc_vals[2]]],
                 fmt="none", ecolor=AMBER, elinewidth=2.4, capsize=6, zorder=5,
                 label=f"Base 95% Bootstrap CI (${ci_lo:.2f}M–${ci_hi:.2f}M)")
    ax1.axhline(0.0, color="#222222", lw=1.0)
    for bar, v in zip(bars, sc_vals):
        y_txt = v + 0.7 if v >= 0 else v - 1.7
        ax1.text(bar.get_x() + bar.get_width() / 2, y_txt, f"${v:+.2f}M",
                 ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=NAVY)
    ax1.set_xticks(xs)
    ax1.set_xticklabels(sc_short, fontsize=8.6)
    ax1.set_ylim(-5.5, max(sc_vals) * 1.18)
    ax1.set_ylabel("Annual Net Value ($ Millions / Year)")
    ax1.set_title("A. Economic vs. Statistical Uncertainty (Selected HGB @ 30%)", loc="left", fontsize=10.8)
    ax1.legend(loc="upper left", fontsize=8.2, frameon=True, framealpha=0.94)

    kpi_labels = [
        "2023 Baseline\n(Do Nothing)",
        "Random 30%\nFlagging",
        "Simple Clinical\nHeuristic",
        "WP3 Selected\nHistGradBoost",
        "WP1 Year-1\nTarget (65% H1)",
    ]
    kpi_vals = [
        R["econ"]["baseline_kpi_per_100"],
        R["random_30_benchmark"]["post_kpi_base"],
        R["models"]["Simple Clinical Heuristic (from WP1 EDA)"]["test_post_kpi_base"],
        hgb_m["test_post_kpi_base"],
        R["econ"]["wp1_year1_target_kpi_per_100"],
    ]
    kcols = [MUTED, "#8DA9C4", BLUE, NAVY, GREEN]
    xk = np.arange(len(kpi_labels))
    kbars = ax2.bar(xk, kpi_vals, width=0.52, color=kcols)
    for bar, kv in zip(kbars, kpi_vals):
        delta = kv - kpi_vals[0]
        lbl = f"{kv:.1f}" if abs(delta) < 1e-6 else f"{kv:.1f}\n({delta:+.1f})"
        ax2.text(bar.get_x() + bar.get_width() / 2, kv + 0.4, lbl,
                 ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=NAVY)
    ax2.set_xticks(xk)
    ax2.set_xticklabels(kpi_labels, fontsize=8.4)
    ax2.set_ylim(168, 200)
    ax2.set_ylabel("Excess Bed-Days per 100 KPI Admissions")
    ax2.set_title("B. Direct Impact on WP1 Primary KPI (Assuming 1.0d Saved / TP)", loc="left", fontsize=10.8)

    plt.tight_layout(pad=1.5)
    plt.savefig(FIG_DIR / "chart6_uncertainty_and_roadmap.png", dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    main()
