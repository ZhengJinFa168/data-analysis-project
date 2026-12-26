#!/usr/bin/env python3
"""
Can a 45-day live test in the 4 Rochester hubs detect the days saved? (quoted in FINAL/TEAM-MEMO.pdf)

Uses 2023 hub stays that were really prolonged. Two equal groups of wards, 5% two-sided test, 80% power,
no clustering by ward (so the real pilot is slightly weaker than this). Also stores how the prolonged-stay
rate of each hub moved from 2018-19 (training years) to 2023. Writes FINAL/results/pilot_power.json.
"""
import importlib.util
import json
from pathlib import Path

import numpy as np

FINAL_DIR = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("wp3train", FINAL_DIR.parent / "WP3" / "train_and_evaluate_wp3.py")
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
data = W.load_and_prepare_data()
te, tr, hubs = data["fl23_kpi"], data["fl18_19"], data["top4_rochester_ids"]
hub = te[te["permanent_facility_id"].isin(hubs)]
checks = json.loads((FINAL_DIR / "results" / "memo_checks.json").read_text())["test_2023"]

Z = 1.959964 + 0.841621
LIVE_DAYS = 45
long_stays = hub[hub["prolonged"] == 1]["los_num"].clip(upper=60)   # cap at 60 days: a few 100-day stays dominate the noise
sd = float(long_stays.std())
out = {"live_days": LIVE_DAYS, "sd_los_long_stays_cap60": sd, "hub_admissions_per_day": len(hub) / 365}
for m in ["day1_model", "with_diagnosis"]:
    caught_per_day = checks[m]["per_hospital_hubs_only"]["tp"] / 365
    n_arm = caught_per_day * LIVE_DAYS / 2
    out[m] = {"caught_per_arm_45_days": n_arm, "smallest_detectable_days": Z * sd * np.sqrt(2 / n_arm),
              "live_days_needed_for_1.0_day": 2 * 2 * (Z * sd / 1.0) ** 2 / caught_per_day,
              "live_days_needed_for_0.5_day": 2 * 2 * (Z * sd / 0.5) ** 2 / caught_per_day}
tk = tr[tr["kpi_eligible"]]
names = data["fac23"].assign(i=lambda d: d["permanent_facility_id"].astype(str).str.zfill(6)).set_index("i")["facility_name"]
out["hub_prolonged_rate"] = {str(names[h]): {"2018_19": float(tk.loc[tk["permanent_facility_id"] == h, "prolonged"].mean()),
                                             "2023": float(te.loc[te["permanent_facility_id"] == h, "prolonged"].mean()),
                                             "one_list_flag_rate": checks["by_hospital"][h]["day1_one_list_flag_rate"]} for h in sorted(hubs)}
(FINAL_DIR / "results" / "pilot_power.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=1))
