#!/usr/bin/env python3
"""
Robustness checks quoted in the executive memo (FINAL/TEAM-MEMO.pdf):
  1. Day-1 model vs the simple WP1 rule on the unseen 2023 KPI stays: stays caught, excess days covered, value,
     catch rate by insurance and race (paired bootstrap for the difference; random tie-breaking for the rule)
  2. One top-30% list for the 17 hospitals together vs one list per hospital (2019 validation and 2023 test)

Same data, model settings and value formulas as WP3 (train_and_evaluate_wp3.py is imported, not copied).
Writes FINAL/results/memo_checks.json. The WP3 metrics file is not touched.
"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import OrdinalEncoder

FINAL_DIR = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("wp3train", FINAL_DIR.parent / "WP3" / "train_and_evaluate_wp3.py")
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)

PAYERS = ["Medicare", "Medicaid", "Blue Cross/Blue Shield", "Private Health Insurance"]


def fit_score(train, evaluate, cols, cat):
    """WP3 HistGradientBoosting settings, on the given columns."""
    enc = OrdinalEncoder(max_categories=255, handle_unknown="use_encoded_value", unknown_value=-1, encoded_missing_value=-2)
    a, b = train[cols].copy(), evaluate[cols].copy()
    a[cat] = enc.fit_transform(train[cat])
    b[cat] = enc.transform(evaluate[cat])
    clf = HistGradientBoostingClassifier(
        max_iter=250, learning_rate=0.05, max_leaf_nodes=63, min_samples_leaf=80, l2_regularization=2.0,
        categorical_features=[c in cat for c in cols], early_stopping=True,
        validation_fraction=0.1, n_iter_no_change=15, random_state=W.SEED,
    ).fit(a, train["prolonged"].values)
    return clf.predict_proba(b)[:, 1]


def top30(s, tie=None):
    order = np.argsort(-s, kind="mergesort") if tie is None else np.lexsort((tie, -s))
    f = np.zeros(len(s), bool)
    f[order[: int(round(0.30 * len(s)))]] = True
    return f


def top30_by_hospital(s, fac):
    f = np.zeros(len(s), bool)
    for h in np.unique(fac):
        i = np.where(fac == h)[0]
        f[i[top30(s[i])]] = True
    return f


data = W.load_and_prepare_data()
hubs = data["top4_rochester_ids"]


def study(train, ev):
    econ = W.compute_wp1_economics(ev)
    y, exc = ev["prolonged"].values, ev["excess_days"].values
    fac, pay = ev["permanent_facility_id"].values, ev["payment_typology_1"].values
    is_hub, race = np.isin(fac, list(hubs)), ev["race"].astype(str).values
    S = {
        "day1_model": fit_score(train, ev, W.ADMIN_COLS, W.ADMIN_CAT),
        "with_diagnosis": fit_score(train, ev, W.MAIN_COLS, W.MAIN_CAT),
        "simple_rule": W.heuristic_score(ev, hubs),
    }

    def describe(f, inside=None):
        inside = np.ones(len(y), bool) if inside is None else inside
        tp, n = int(y[f & inside].sum()), int((f & inside).sum())
        prev = y[inside].mean()
        d = {
            "flagged": n, "tp": tp, "recall": tp / y[inside].sum(), "precision": tp / n,
            "excess_capture": float(exc[f & inside].sum() / exc[inside].sum()),
            "hub_share_of_flags": float(is_hub[f & inside].mean()),
            "recall_by_payer": {p: float(y[f & inside & (pay == p)].sum() / y[inside & (pay == p)].sum()) for p in PAYERS},
            "recall_by_race": {g: float(y[f & inside & (race == g)].sum() / y[inside & (race == g)].sum())
                               for g in ["White", "Black/African American"]},
        }
        for k, sc in econ["scenarios"].items():
            d[f"net_{k}"] = W.net_value_from_tp_flags(tp, n, sc)
            d[f"lift_{k}"] = d[f"net_{k}"] - n * (prev * sc["gross_value_per_tp"] - sc["fp_cost"])
        if inside.all():
            d["kpi_after"] = W.post_kpi_from_tp(tp, econ)
        return d

    res = {"auc": {k: float(roc_auc_score(y, s)) for k, s in S.items()}}
    F = {}
    for k, s in S.items():
        F[k] = {"one_list": top30(s), "per_hospital": top30_by_hospital(s, fac)}
        res[k] = {m: describe(f) for m, f in F[k].items()}
        res[k]["per_hospital_hubs_only"] = describe(F[k]["per_hospital"], is_hub)
    res["by_hospital"] = {
        str(h): {"stays": int((fac == h).sum()), "prolonged_rate": float(y[fac == h].mean()),
                 "day1_one_list_flag_rate": float(F["day1_model"]["one_list"][fac == h].mean())}
        for h in np.unique(fac)
    }
    return res, S, F, y, exc


val, *_ = study(data["fl18"], data["fl19_kpi"])
test, S, F, y, exc = study(data["fl18_19"], data["fl23_kpi"])
out = {"validation_2019": {k: v for k, v in val.items() if k != "by_hospital"}, "test_2023": test}

rng = np.random.default_rng(W.SEED)
# The rule has few distinct scores: how much do its results depend on how ties are broken?
rec, cap = [], []
for _ in range(200):
    f = top30(S["simple_rule"], rng.random(len(y)))
    rec.append(y[f].sum() / y.sum())
    cap.append(exc[f].sum() / exc.sum())
out["rule_ties_2023"] = {"distinct_scores": int(len(np.unique(S["simple_rule"].round(4)))),
                         "recall_range": [float(min(rec)), float(max(rec))],
                         "excess_capture_range": [float(min(cap)), float(max(cap))]}

# Paired bootstrap of (Day-1 model - rule), lists held fixed
out["model_minus_rule_95ci_2023"] = {}
for m in ["one_list", "per_hospital"]:
    a, b, r, e = F["day1_model"][m], F["simple_rule"][m], [], []
    for _ in range(500):
        i = rng.integers(0, len(y), len(y))
        r.append((y[i] * (a[i].astype(int) - b[i])).sum() / y[i].sum())
        e.append((exc[i] * (a[i].astype(int) - b[i])).sum() / exc[i].sum())
    out["model_minus_rule_95ci_2023"][m] = {"recall": np.percentile(r, [2.5, 97.5]).tolist(),
                                            "excess_capture": np.percentile(e, [2.5, 97.5]).tolist()}

(FINAL_DIR / "results" / "memo_checks.json").write_text(json.dumps(out, indent=2))
for name, r in [("2019", val), ("2023", test)]:
    print(f"\n{name}  AUC", {k: round(v, 3) for k, v in r["auc"].items()})
    for k in ["day1_model", "with_diagnosis", "simple_rule"]:
        for m in ["one_list", "per_hospital", "per_hospital_hubs_only"]:
            d = r[k][m]
            print(f"  {k:15s}{m:24s} flagged {d['flagged']:6d} tp {d['tp']:5d} recall {d['recall']:.3f} prec {d['precision']:.3f} "
                  f"excess {d['excess_capture']:.3f} KPI {d.get('kpi_after', 0):.2f} net {d['net_Base (1.0d, 50%)']/1e6:.2f}M "
                  f"lift {d['lift_Base (1.0d, 50%)']/1e6:.2f}M cash {d['net_Cash-Only (0% refill)']/1e6:.2f} cons {d['net_Conservative (0.5d, 25%)']/1e6:.2f} opt {d['net_Optimistic (1.5d, 75%)']/1e6:.2f} hub {d['hub_share_of_flags']:.3f} "
                  f"Mcare {d['recall_by_payer']['Medicare']:.3f} Mcaid {d['recall_by_payer']['Medicaid']:.3f}")
print(json.dumps(out["rule_ties_2023"]), json.dumps(out["model_minus_rule_95ci_2023"]))
