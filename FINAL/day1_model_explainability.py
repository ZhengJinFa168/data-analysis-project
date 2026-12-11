#!/usr/bin/env python3
"""
Explanations for the model that goes live on pilot day 1: the Day-1-only
HistGradientBoosting (8 admission fields, no diagnosis = the WP3 "lower bound").

Same method as WP3 (train_and_evaluate_wp3.py), applied to this model:
  - grouped permutation importance on 20,000 unseen 2023 KPI stays (5 repeats)
  - exact grouped Shapley values (5 groups -> 32 coalitions) for single patients

Writes FINAL/results/day1_model_explainability.json. The WP3 metrics file is not touched.
"""
import importlib.util
import itertools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import OrdinalEncoder

FINAL_DIR = Path(__file__).resolve().parent
ROOT = FINAL_DIR.parent
spec = importlib.util.spec_from_file_location("wp3train", ROOT / "WP3" / "train_and_evaluate_wp3.py")
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)

rng = np.random.default_rng(W.SEED)
GROUPS = {
    "Arrival (emergency vs planned)": ["type_of_admission", "emergency_department_indicator"],
    "Hospital": ["permanent_facility_id"],
    "Age": ["age_group"],
    "Insurance": ["payment_typology_1"],
    "Home area & sex": ["zip_code_3_digits", "is_missing_zip", "gender"],
}

data = W.load_and_prepare_data()
fl18_19, fl23_kpi = data["fl18_19"], data["fl23_kpi"]

# --- Same fit as WP3 lower bound -------------------------------------------------
enc = OrdinalEncoder(max_categories=255, handle_unknown="use_encoded_value", unknown_value=-1, encoded_missing_value=-2)
X_tr = fl18_19[W.ADMIN_COLS].copy()
X_tr[W.ADMIN_CAT] = enc.fit_transform(fl18_19[W.ADMIN_CAT])
clf = HistGradientBoostingClassifier(
    max_iter=250, learning_rate=0.05, max_leaf_nodes=63, min_samples_leaf=80, l2_regularization=2.0,
    categorical_features=[c in W.ADMIN_CAT for c in W.ADMIN_COLS], early_stopping=True,
    validation_fraction=0.1, n_iter_no_change=15, random_state=W.SEED,
)
clf.fit(X_tr, fl18_19["prolonged"].values)
X_te = fl23_kpi[W.ADMIN_COLS].copy()
X_te[W.ADMIN_CAT] = enc.transform(fl23_kpi[W.ADMIN_CAT])
y_te = fl23_kpi["prolonged"].values
scores = clf.predict_proba(X_te)[:, 1]
test_auc = float(roc_auc_score(y_te, scores))
# Exactly 30% flagged, same ranking rule as WP3 evaluate_ranking (stable sort, ties by row order)
k30 = int(round(0.30 * len(scores)))
FLAG = np.zeros(len(scores), dtype=bool)
FLAG[np.argsort(-scores, kind="mergesort")[:k30]] = True
cutoff = float(scores[FLAG].min())
print(f"Day-1 model test AUC {test_auc:.3f} (WP3 lower bound: 0.601); top-30% cut-off risk {cutoff:.3f}")

# --- Global: grouped permutation importance --------------------------------------
idx = rng.choice(len(X_te), size=20000, replace=False)
Xs, ys = X_te.iloc[idx].reset_index(drop=True), y_te[idx]
base_auc = float(roc_auc_score(ys, clf.predict_proba(Xs)[:, 1]))
rows = []
for g, cols in GROUPS.items():
    drops = []
    for _ in range(5):
        Xp = Xs.copy()
        Xp[cols] = Xp[cols].iloc[rng.permutation(len(Xp))].values
        drops.append(base_auc - float(roc_auc_score(ys, clf.predict_proba(Xp)[:, 1])))
    rows.append({"group": g, "imp_mean": float(np.mean(drops)), "imp_std": float(np.std(drops))})
tot = sum(max(0.0, r["imp_mean"]) for r in rows)
for r in rows:
    r["share_pct"] = 100 * max(0.0, r["imp_mean"]) / tot
rows.sort(key=lambda r: -r["imp_mean"])
for r in rows:
    print(f"  {r['group']:<32s} ΔAUC={r['imp_mean']:.4f}  {r['share_pct']:.1f}%")

# --- Local: exact grouped Shapley ------------------------------------------------
Xbg = X_tr.iloc[rng.choice(len(X_tr), size=800, replace=False)].reset_index(drop=True)
names = list(GROUPS)
masks = list(itertools.product([0, 1], repeat=len(names)))


def shapley(p):
    x = X_te.iloc[[p]]
    frames = []
    for m in masks:
        Xm = Xbg.copy()
        for j, bit in enumerate(m):
            if bit:
                for col in GROUPS[names[j]]:
                    Xm[col] = x[col].values[0]
        frames.append(Xm)
    pr = clf.predict_proba(pd.concat(frames, ignore_index=True))[:, 1].reshape(len(masks), len(Xbg)).mean(axis=1)
    v = dict(zip(masks, pr))
    n = len(names)
    phi = {}
    for i in range(n):
        tot_i = 0.0
        for m in masks:
            if m[i] == 0:
                s = sum(m)
                w = math.factorial(s) * math.factorial(n - s - 1) / math.factorial(n)
                mw = list(m)
                mw[i] = 1
                tot_i += w * (v[tuple(mw)] - v[m])
        phi[names[i]] = float(tot_i)
    base, full = float(v[(0,) * n]), float(v[(1,) * n])
    assert abs(base + sum(phi.values()) - full) < 1e-6
    return base, full, phi


fac = data["fac23"].set_index("permanent_facility_id")["facility_name"].to_dict()


def record(p):
    base, full, phi = shapley(p)
    meta = fl23_kpi.iloc[p]
    return {
        "row_idx": int(p),
        "baseline_prob": base,
        "pred_prob": full,
        "in_top_30pct": bool(FLAG[p]),
        "rank_pct": float((scores > scores[p]).mean()),
        "actual_los": int(meta["los_num"]),
        "p75_ruler": float(meta["p75_used"]),
        "age_group": str(meta["age_group"]),
        "admission": str(meta["type_of_admission"]),
        "ed_indicator": str(meta["emergency_department_indicator"]),
        "payer": str(meta["payment_typology_1"]),
        "facility": str(fac.get(str(meta["permanent_facility_id"]), meta["permanent_facility_id"])),
        "disposition": str(meta["patient_disposition"]),
        "contributions": [{"group": g, "delta_pp": 100 * d} for g, d in sorted(phi.items(), key=lambda z: -abs(z[1]))],
    }


wp3 = json.loads((ROOT / "WP3" / "results" / "wp3_metrics.json").read_text())
same_patient = record(wp3["explainability"]["local_high_risk"]["row_idx"])
print(f"  WP3 example patient: Day-1 risk {100 * same_patient['pred_prob']:.1f}% (top 30%: {same_patient['in_top_30pct']})")

# --- Fairness by insurance (same cut-off: top 30% of all KPI stays) ---------------
flag = FLAG
print(f"  flagged share {flag.mean():.4f}, recall {(flag & (y_te == 1)).sum() / (y_te == 1).sum():.4f}")
payer_rows = []
for g in ["Medicare", "Medicaid", "Blue Cross/Blue Shield", "Private Health Insurance"]:
    m = fl23_kpi["payment_typology_1"].values == g
    payer_rows.append({
        "group": g,
        "stays": int(m.sum()),
        "flag_rate": float(flag[m].mean()),
        "recall_at_cutoff": float((flag & m & (y_te == 1)).sum() / max(1, (m & (y_te == 1)).sum())),
        "precision_at_cutoff": float((flag & m & (y_te == 1)).sum() / max(1, (flag & m).sum())),
    })
    print(f"  {g:<26s} flagged {100 * payer_rows[-1]['flag_rate']:.1f}%  caught {100 * payer_rows[-1]['recall_at_cutoff']:.1f}%")

out = {
    "fairness_payer": payer_rows,
    "model":"HistGradientBoosting, Day-1 only (8 admission fields, no diagnosis)",
    "test_auc_check": test_auc,
    "top30_cutoff_prob": cutoff,
    "global_groups": rows,
    "wp3_example_patient": same_patient,
}
(FINAL_DIR / "results").mkdir(exist_ok=True)
(FINAL_DIR / "results" / "day1_model_explainability.json").write_text(json.dumps(out, indent=2))
print("Saved FINAL/results/day1_model_explainability.json")
