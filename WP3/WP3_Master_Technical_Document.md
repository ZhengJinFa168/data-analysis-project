# WP3 — Data Science Modeling: Predicting Prolonged Stays for the 07:00 AM Worklist

**System & Decision Owners:** Finger Lakes Health System (17 hospitals, Rochester, NY) · Director of Patient Flow & Head of Case Management  
**Pipeline & Reproducibility:** Built along **CRISP-DM** from WP1 (`WP1/data/*.parquet`) and WP2 (`FCT_DAY1_WORKLIST`, `FCT_COMPLETED_STAY`, `DIM_DRG_RULER`). All results come directly from `WP3/train_and_evaluate_wp3.py` and `WP3/results/wp3_metrics.json`.

---

## Executive Summary

In **WP1**, we showed that Finger Lakes lost **181,460 excess bed-days** in 2023 (**192.8 per 100 KPI-eligible admissions**) and set **Hypothesis H1 (`>=65%` of prolonged stays caught inside the top 30% morning worklist)**. In **WP2**, we designed a hybrid hospital data platform that scores new adult admissions at **06:30 AM** and flags the **top 30% (~77–82 patients/day across 45 case managers)** on the **07:00 AM** EHR worklist.

Testing on **94,132 unseen 2023 KPI stays** shows clear signal above baselines, **but WP1 Hypothesis H1 (`65%`) is not met**:

- **Bounded Test Performance (`0.601–0.641` AUC · `38.8%–42.8%` Recall @ Top 30%):** Because public SPARCS diagnosis (`apr_drg_code`) and illness severity (`apr_severity_of_illness_code`) are **coded after discharge** (and APR severity grows with in-hospital complications), they are optimistic proxies for Day-1 ED diagnoses. After selecting `HistGradientBoosting` on 2019 validation (`0.680` AUC) and refitting on `2018+2019` (`223,694` stays), unseen 2023 performance sits between a **Strict Day-1 Lower Bound** (8 admin/arrival features, zero diagnosis: **`0.601` AUC, `38.8%` recall**) and a **Discharge-DRG Upper Bound** (13 features: **`0.641` AUC, `42.8%` recall**), both below WP1's `65%` target.
- **Incremental Model Lift vs. WP1 Economic Baseline (`+$3.12M to +$4.57M/yr` Base):** In WP1's Base scenario (`1.0` day saved, `50%` bed refill), flagging 30% of patients *at random* already returns **`+$5.05M/yr`** (because base prolonged risk `24.4%` exceeds the `12.9%` Base break-even rate). Our model adds **`+$3.12M to +$4.57M/yr` in pure targeting lift** on top of random selection (bringing total Base program value to `+$8.17M–$9.62M/yr` and cutting the KPI from `192.8` to `183.3–182.3` vs. `176.9` target). Across economic assumptions, total program value spans **`-$2.31M` (Cash-Only, `0%` refill)** to **`+$25.95M` (Optimistic)** — proving financial upside is driven far more by bed-refill assumptions than by statistical noise.
- **Recommendation — `IMPROVE`:** Because **H1 (`65%`) is not met** and public SPARCS lacks true 06:00 AM ED working diagnoses, nursing-note flags, and live nursing-home beds, we recommend **`IMPROVE`**: run a gated **90-day pilot in the 4 Rochester hub hospitals** (`76.2%` of stays, `89.3%` of excess bed-days) to wire WP2's real Day-1 feeds before system-wide rollout.

---

## 1. Business Problem, Target & Temporal Protocol (CRISP-DM Phases 1–3)

### 1.1 Target Variable and WP1 Hypotheses
Joining `FCT_COMPLETED_STAY` to the frozen 2017 NY statewide 75th-percentile benchmark in `DIM_DRG_RULER` (`1,020` DRG × severity cells, with 2017 DRG/severity fallback for the `7.8%` of stays in post-2017 split codes), we predict a single binary target:
- **`prolonged = 1`** if `los > p75_used`, else `0` (`24.4%` of 2023 KPI stays, averaging `7.91` excess days each).
- We test **H1** (`>=65%` recall @ 30%), **H2** (post-acute care concentration across top risk deciles), and **H3** (whether hospital identity retains predictive signal after patient-mix controls); **H4** (realized days saved per caught stay) requires prospective pilot measurement.

### 1.2 Three-Step Chronological Split & Denominator Alignment
To prevent future leakage across the post-COVID delay surge while maximizing pre-test training data:
1. **Selection Split:** Train on `2018` (`111,559` all adult stays) and compare candidate models on `2019` KPI-eligible stays (`107,157`).
2. **Pre-Test Refit:** Once `HistGradientBoosting` is selected on `2019` validation, refit models on **`2018 + 2019` combined (`223,694` adult stays)** before evaluating **once** on unseen `2023` stays.

**Why Chronological Holdout Instead of k-Fold Cross-Validation:** Standard k-fold cross-validation shuffles stays randomly across years, leaking `2019` outcomes into `2018` training and overstating live forward-looking performance. Multi-year rolling CV is also constrained because `2017` is locked inside `DIM_DRG_RULER` and `2020–2022` are excluded due to COVID-19 disruption, leaving `2018` and `2019` as the only clean pre-test years. With `107,157` KPI stays in `2019` validation alone, statistical sampling variance is already minimal (`±0.005` AUC on 2023 bootstrap).

| Split Role | Year(s) | All Adult Stays (Day-1 Scope) | All Prolonged % (Excess / 100) | KPI-Eligible Stays (Excl. Deaths/Transfers) | KPI Prolonged % (Excess / 100) | Role in Pipeline |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Frozen Ruler** | 2017 | 1,020 NY cells | — | — | — | Static `p75_used` in `DIM_DRG_RULER`. |
| **Val Train** | 2018 | 111,559 | 19.3% (120.8) | 106,605 | 19.5% (117.0) | Fits candidate models for 2019 selection. |
| **Validation** | 2019 | 112,135 | 18.2% (119.7) | **107,157** | 18.3% (116.2) | Selects primary model under KPI rules. |
| **Pre-Test Refit** | 2018+2019 | **223,694** | 18.7% (120.2) | 213,762 | 18.9% (116.6) | Refits locked models on 2× training volume. |
| **Unseen Test** | 2023 | 99,880 | 24.3% (201.1) | **94,132** | 24.4% (**192.8**) | Evaluated once vs. WP1 baseline. |

**Live Day-1 Dilution Check:** On Day 1 at 07:00 AM, clinicians do not yet know which `5.8%` (`5,748 / 99,880`) of arrivals will end in death or acute transfer. Flagging top `30%` of all `99,880` arriving 2023 adults (`29,964` flags = **82.1/day**) places `2,029–2,084` flags on non-KPI stays, catches `8,798–9,714` KPI prolonged stays (`38.3%–42.3%` recall), and still adds **`+$2.98M to +$4.40M/yr` Base lift over random** even after paying `$200` on every arriving flag.

### 1.3 Day-1 Data Understanding & Explicit Bounds on SPARCS Diagnosis Coding
Profiling inputs across the `2018+2019` refit cohort (`223,694` stays) and unseen `2023` KPI test (`94,132` stays):

| Day-1 Input Dimension | 2018–19 Train | 2023 Test | 2023 Prolonged (Group vs. Ref) | Data Prep & Clinical Note |
| :--- | :---: | :---: | :---: | :--- |
| **Older Adults (`70 or Older`)** | 44.5% | 46.7% | **27.4%** vs. 18.5% *(age 18–49)* | Primary demographic driver of functional/SNF needs. |
| **Unplanned (`Emergency`/`Urgent`)** | 81.4% | 86.1% | **25.8%** vs. 15.4% *(`Elective`)* | `80.4%` via ED (`'true'`/`'false'` standardized to `'Y'`/`'N'`). |
| **Public Payers (`Medicare`/`Medicaid`)** | 61.3% / 13.9% | 63.5% / 16.4% | **25.7%** vs. 19.2% *(Commercial)* | **92.3%** of `70+` use Medicare; **50.0%** of `<50` use Medicaid. |
| **4 Rochester Hub Hospitals** | 74.2% | 76.2% | **26.3%** vs. 18.2% *(13 community)* | Hub concentration of tertiary referrals and SNF bottlenecks. |
| **Missing 3-Digit ZIP (`is_missing_zip`)** | 0.9% (`1,955`) | 1.1% (`1,020`) | Kept as `"MISSING"` + binary flag | Preserves unhoused/redacted admissions in the 07:00 list. |

**Critical Coding Limitation (Why We Report a Bounded Interval):** In public SPARCS, `apr_drg_code` and especially `apr_severity_of_illness_code` (`1–4`) are **coded after discharge**, not recorded by the ED on Day 1. APR severity increases when a patient develops complications *during* the hospital stay (partial look-ahead), and WP2 established a `15–20%` shift between initial and final diagnosis. We therefore bound true Day-1 performance between two transparent models:
- **Strict Day-1 Lower Bound (8 features, zero diagnosis):** `permanent_facility_id`, `type_of_admission`, `emergency_department_indicator`, `payment_typology_1`, `age_group`, `gender`, `zip_code_3_digits`, and `is_missing_zip` (100% available at admission).
- **Discharge-DRG Upper Bound (13 features):** adds `apr_mdc_code`, `apr_medical_surgical`, `apr_drg_code`, `apr_severity_of_illness_code`, and `p75_used` as an optimistic ceiling until live EDIS working diagnoses are connected in the pilot.
- **Strictly Excluded:** `los`, `los_capped`, `patient_disposition`, `total_costs`, `kpi_eligible`, `excess_bed_days` (post-exit outcomes), plus `race`/`ethnicity` (fairness check only). Public SPARCS still omits WP2's `lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby`.

---

## 2. Technique Justification & 2019 Validation Selection (CRISP-DM Phase 4)

We use **supervised tabular gradient boosting (`HistGradientBoosting`)** rather than unsupervised clustering (which cannot rank daily admissions against a fixed cutoff) or deep neural networks (unneeded on structured codes). Histogram gradient boosting splits categorical hospital and diagnosis codes natively and learns non-linear interactions (`hospital × arrival × age`) in ~3 seconds on CPU.

| Candidate Model (2018 Train -> 2019 KPI Validation, `n = 107,157`) | Train Time | Val AUC | Val Recall@30% | Val Precision@30% | Selection Decision |
| :--- | :---: | :---: | :---: | :---: | :--- |
| Random 30% Flagging | 0.0 s | 0.500 | 30.0% | 18.3% | No-model baseline |
| Simple Clinical Heuristic (from WP1 EDA) | 0.01 s | 0.593 | 38.7% | 23.6% | Transparent point score |
| Lower Bound: `HistGradientBoosting` *(8 admin features, no DRG)* | 1.7 s | 0.616 | 41.4% | 25.3% | Strict Day-1 reference |
| Logistic Regression *(13 features, L2 one-hot)* | 1.1 s | 0.649 | 46.1% | 28.1% | Linear additive baseline |
| Random Forest *(13 features, 150 trees)* | 6.3 s | 0.661 | 46.6% | 28.4% | Non-linear bagged baseline |
| **`HistGradientBoosting` (Selected)** *(13 features, DRG proxy)* | **3.2 s** | **0.680** | **48.9%** | **29.8%** | **Selected on 2019 Val** |

---

## 3. Unseen 2023 Test Evaluation vs. WP1 Baseline (CRISP-DM Phase 5)

### 3.1 Bounded 2023 Test Results (After `2018+2019` Refit, `n = 94,132` KPI Stays)

| Benchmark / Model on Unseen 2023 KPI Stays | Test AUC | Recall @30% | Precision @30% | Post-KPI (Base 1.0d) | **Model Lift vs. Random 30%** | Total Program Net (Base) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **2023 Do-Nothing Baseline (WP1)** | — | 0.0% | — | **192.8 / 100** | — | $0.00M |
| **WP1 Year-1 Target (H1 = 65% — Not Met)** | — | 65.0% | 52.8% | **176.9 / 100** *(-15.8)* | +$12.48M | +$17.53M |
| Random 30% Flagging *(Baseline Economics)* | 0.500 | 30.0% | 24.4% | 185.5 / 100 *(-7.3)* | $0.00M | +$5.05M |
| **Lower Bound: Strict Day-1 HGB** *(No Diag.)* | **0.601** | **38.8%** | **31.5%** | **183.3 / 100 (-9.4)** | **+$3.12M** | +$8.17M |
| Simple Clinical Heuristic (from WP1 EDA) | 0.599 | 39.2% | 31.8% | 183.2 / 100 *(-9.5)* | +$3.27M | +$8.32M |
| Logistic Regression *(Upper Bound Proxy)* | 0.634 | 43.1% | 35.0% | 182.3 / 100 *(-10.5)* | +$4.68M | +$9.73M |
| Random Forest *(Upper Bound Proxy)* | 0.641 | 43.3% | 35.2% | 182.2 / 100 *(-10.6)* | +$4.76M | +$9.81M |
| **Upper Bound: Selected HGB** *(+ DRG Proxy)* | **0.641** | **42.8%** | **34.8%** | **182.3 / 100 (-10.4)** | **+$4.57M** | +$9.62M |

**Key Takeaways:**
1. **Interval vs. WP1 H1:** Real Day-1 performance sits between **`0.601` AUC (`38.8%` recall)** and **`0.641` AUC (`42.8%` recall)** — capturing `44.6%–53.2%` of excess bed-days (`+2,009` to `+2,941` caught stays over random) and cutting the regional KPI by `9.4–10.4` days per 100 admissions (`183.3–182.3`). However, both bounds fall short of WP1's `65%` H1 goal, confirming public SPARCS data is insufficient on its own.
2. **Pre-Test Refit & WP4 Ensemble Note:** Refitting on `2018+2019` improved Upper-Bound `HistGradientBoosting` AUC from `0.634` to `0.641`, matching `Random Forest` (`0.641`) on post-COVID 2023 shift (`RF` gained stability from shallower bagged trees). In WP4, testing a simple `HGB + Random Forest` average alongside an expected excess-days hurdle score on live pilot inputs is a natural upgrade.

### 3.2 Compact Decile Stratification & H2 Check (Upper-Bound `HistGradientBoosting`)

| 2023 Test Risk Bucket | Stays | Prolonged % | Excess / 100 | Post-Acute % (H2) | Cum. Recall | Cum. Excess % | **Cum. Model Lift vs. Random** | Cum. Total Net (Base) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **D1 (Top 10%)** | 9,414 | **43.2%** | **476.3** | **55.3%** | 17.7% | 24.7% | +$2.75M | +$4.44M |
| **D2 (10–20%)** | 9,413 | 31.8% | 302.2 | 51.8% | 30.7% | 40.4% | +$3.83M | +$7.20M |
| **D3 (20–30% · Cutoff)** | 9,413 | 29.4% | 247.6 | 50.5% | **42.8%** | **53.2%** | **+$4.57M** | +$9.62M |
| D4–D7 (Middle 40%) | 37,653 | 24.6% | 172.2 | 41.8% | 83.2% | 89.0% | +$4.70M | +$16.49M |
| **D8–D10 (Bottom 30%)** | 28,239 | **13.7%** | **70.9** | **29.0%** | 100.0% | 100.0% | $0.00M | +$16.84M |

Supporting **WP1 Hypothesis H2**, **52.5%** of patients in the top-30% worklist require post-acute care (`D1–D3`) vs. **29.0%** in `D8–D10`. Note also that cumulative Base *total* value climbs all the way to **`+$16.84M` at 100% flagged**, showing why headline ROI depends heavily on WP1's bed-refill assumptions rather than model targeting alone.

---

## 4. Business Translation: Confusion Matrix & Incremental Model Lift

At the `30%` staffing cap (`28,240` KPI flags/yr ≈ `77.4/day` across 45 staff; `$5.65M/yr` at `$200/flag`), the Upper-Bound confusion matrix yields **`9,824` TP**, **`18,416` FP**, **`13,120` FN**, and **`52,772` TN** (Lower Bound: `8,892` TP, `19,348` FP, `14,052` FN).
- A **False Positive (`$200`)** costs ~3 hours of nurse review with zero clinical harm.
- A **False Negative** in the Base case forfeits **`$1,554`** gross (`$375/d` cash + `50% × $2,359/d` refilled capacity) — **7.8× costlier than FP** (`p* = 12.9%`).

| WP1 Scenario (Saved, Refill) | Break-Even `p*` | Random 30% Net | **Lower Bound Lift (Total Net)** | **Upper Bound Lift (Total Net)** |
| :--- | :---: | :---: | :---: | :---: |
| **Cash-Only** (`1.0d, 0%`) | 53.3% | -$3.07M | **+$0.75M** *(Tot -$2.31M)* | **+$1.10M** *(Tot -$1.96M)* |
| **Conservative** (`0.5d, 25%`) | 41.5% | -$2.33M | **+$0.97M** *(Tot -$1.36M)* | **+$1.42M** *(Tot -$0.91M)* |
| **Base Case** (`1.0d, 50%`) | **12.9%** | +$5.05M | **+$3.12M** *(Tot +$8.17M)* | **+$4.57M** *(Tot +$9.62M)* |
| **Optimistic** (`1.5d, 75%`) | 6.2% | +$16.49M | **+$6.46M** *(Tot +$22.95M)* | **+$9.46M** *(Tot +$25.95M)* |

**Takeaway:** Under Cash-Only or Conservative assumptions, flagging at `31.5%–34.8%` precision loses money overall (`-$0.91M` to `-$2.31M/yr`) because precision sits below `41.5%–53.3%` break-even. Under Base economics, the model contributes **`+$3.12M–$4.57M/yr`** in true incremental lift on top of `+$5.05M/yr` from random 30% flagging.

---

## 5. Explainability & Descriptive Subgroup Check (Task 6)

Jointly permuting all columns within each clinical group across `20,000` unseen 2023 test stays (`5` repeats) on Upper-Bound `HistGradientBoosting`:
- **`Discharge-Coded DRG & Severity (Proxy)` (`ΔAUC 0.0849`, `42.8%`)** — dominates because post-exit SPARCS codes capture severe complications, motivating our `0.601–0.641` interval.
- **`Arrival Channel (ED / Admission Type)` (`0.0441`, `22.2%`)** — unplanned ED admissions arrive without pre-scheduled care.
- **`Hospital Identity (Site / Process Effect)` (`0.0366`, `18.4%`)** — **consistent with H3**, though this reflects *both* hospital discharge/SNF bottlenecks and unmeasured tertiary complexity at hubs like Strong Memorial beyond DRG/severity cells.
- **`Patient Age Group` (`9.5%`)**, **`Insurance / Payer` (`5.0%`)**, and **`3-Digit ZIP & Sex` (`2.1%`)**.

Exact grouped Shapley values (`2^6 = 64` coalitions vs. the `19.2%` baseline risk on `2018+2019` arrivals) decompose single patients additively:
- **Flagged (`50.6%` risk):** `70 or Older`, `Emergency` ED, `Medicare`, Strong Memorial, `DRG 310` (*Vertebral/Spinal Procedures*, `Sev 3`): `+13.5 pp` DRG/Sev, `+5.8 pp` ED arrival, `+4.4 pp` ZIP/Sex, `+3.5 pp` Hospital Site, `+2.2 pp` Medicare, `+2.0 pp` Age `70+` (`= 50.6%`; stayed **30d** vs. `11d` P75 → **Skilled Nursing Home**).
- **Unflagged (`2.4%` risk):** `30 to 49`, `Elective`, `Private Health Insurance`, Noyes Memorial, `DRG 519` (*Uterine Procedures*, `Sev 1`): `-10.7 pp` Elective arrival, `-2.2 pp` Age, `-1.4 pp` DRG/Sev, `-1.3 pp` Hospital Site, `-0.9 pp` Payer, `-0.3 pp` ZIP/Sex (`= 2.4%`; stayed **1d** vs. `3d` P75 → **Home**).

**Descriptive Subgroup Check (`race`/`ethnicity` excluded from training):** Because Black patients show higher baseline prolonged rates (`28.0%` vs. `23.8%` White; `287.6` vs. `174.6` excess days/100), they receive higher flag rates (`35.7%` vs. `28.9%`) and recall (`47.2%` vs. `41.7%`; Other Race `44.7%`), showing **no descriptive sign of racial under-flagging**. Across payers, `Medicaid` has higher excess days (`212.1/100`) than `Medicare` (`205.1/100`) but lower recall (`38.7%` vs. `45.3%`) because `50.0%` of adult Medicaid patients are under 50; adding WP2's `open_snf_beds_nearby` (Medicaid-accepting beds) addresses this in WP4.

---

## 6. Scalability & Day-to-Day Operation (Task 7)

Measured end-to-end on one standard CPU (no GPU) at exact WP2 volumes:

| Workload | Finger Lakes (17 Hospitals) | All NY State (~200 Hospitals, 15×) | Fit with WP2 Architecture |
| :--- | :---: | :---: | :--- |
| **Pre-Test / Annual Retrain** | 223,694 stays → **6.60 s** | 1,471,788 stays → **96.2 s** (`841 MB` RAM) | Fits one CPU container; WP2's **PySpark** handles multi-year notes and backfills. |
| **06:30 AM Scoring** *(encode + score)* | 275 stays/day → **17.5 ms** | 4,030 stays/day → **51.8 ms** | Completes inside WP2's 06:30–07:00 AM SLA. |
| **07:00 AM Users** | ~45 case managers | ~600 case managers | Pre-written to PostgreSQL (`FCT_DAY1_WORKLIST`); **<15 ms** reads, zero live model calls. |

WP2 `dbt` gates check daily completeness before scoring; monthly `FCT_COMPLETED_STAY` audits track KPI, precision/recall, and subgroup parity ahead of annual retraining against the frozen 2017 `DIM_DRG_RULER`.

---

## 7. Uncertainty, Recommendation (`IMPROVE`) & Owner Q&A (Task 8)

### 7.1 Three Sources of Uncertainty (Without Misleading Dollar CIs)
- **1. Economic Execution (Largest):** Total Base program net depends heavily on realized days saved and bed refill (`-$2.31M` Cash-Only vs. `+$25.95M` Optimistic), which require prospective pilot testing (**H4**).
- **2. Day-1 Diagnosis Proxy Gap:** Real-time EDIS diagnoses will land between **Lower Bound (`0.601` AUC, `+$3.12M` Base lift)** and **Upper Bound (`0.641` AUC, `+$4.57M` Base lift)**.
- **3. Statistical Sampling Noise (Negligible):** 200-resample bootstrap 95% CIs on AUC are tiny — **`0.597–0.606`** (Lower Bound) and **`0.636–0.645`** (Upper Bound; Recall `42.2%–43.3%`). We intentionally do not attach a statistical 95% CI to dollar projections so clinical and economic uncertainty is never understated.

### 7.2 Recommendation: **`IMPROVE`** (Controlled 90-Day Pilot in 4 Rochester Hubs)
Because **WP1 Hypothesis H1 (`65%`) is not met (`38.8%–42.8%`)** and SPARCS lacks live ED diagnoses and WP2 social/SNF features, we recommend **`IMPROVE`** via a gated **90-day pilot in the 4 Rochester hub hospitals** (Strong Memorial, Rochester General, Unity, Highland = `76.2%` of stays, `89.3%` of excess bed-days, **`+$2.06M–$3.31M/yr` pure model lift** / `+$6.56M–$7.81M/yr` Base total):
1. **Days 1–30 (Silent Shadow):** Wire real 06:00 AM EDIS working diagnoses, on-prem `lives_alone_flag` and `prior_nursing_home_flag`, and `open_snf_beds_nearby` (`SLA >= 99%`, shadow `AUC >= 0.68`).
2. **Days 31–90 (Controlled Wards):** Deploy the 07:00 AM worklist with additive Shapley reason codes on intervention wards vs. matched control wards to measure realized days saved (**H4**).
3. **Day-90 Rollout Gate:** Scale to all 17 sites only if case-manager Day-1 uptake **`>= 75%`**, precision **`>= 42%`**, realized savings **`>= 0.5` days/TP** with **`>= 40%` bed refill**, and no subgroup under-flagging.

### 7.3 Direct Answers to the Decision Owner's Three Questions
1. **What impact, profit, and risks can I expect?** Expect **`+$3.12M–$4.57M/yr`** in pure model targeting lift above random 30% flagging in the Base case (`1.0d` saved, `50%` refill), cutting the KPI from `192.8` to `183.3–182.3` (`vs. 176.9` target). Main risks: if freed beds go unfilled (`Cash-Only`), total program net loses `-$1.96M` to `-$2.31M/yr`, and H1 (`65%`) is not met without WP2's EHR and SNF feeds.
2. **How was it validated, and how often is it wrong?** Validated chronologically (`2018 -> 2019` selection, `2018+2019` refit -> unseen `2023` Test) plus a Lower-Bound zero-diagnosis check (`0.601–0.641` AUC). At 30% capacity, `31.5%–34.8%` of flags are true overstays (`65.2%–68.5%` are `$200` low-harm false alarms), while `57.2%–61.2%` of overstays sit outside the 30% nurse cap.
3. **Why does it decide this, in my use-case logic?** Risk follows discharge-coded DRG/Severity (`42.8%`), unplanned ED arrival (`22.2%`), hospital site (`18.4%`, consistent with H3 alongside unmeasured hub complexity), age (`9.5%`), and payer (`5.0%`), surfaced on screen as exact additive percentage-point Shapley shifts.
