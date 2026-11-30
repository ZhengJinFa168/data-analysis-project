# WP3 — Data Science Modeling: Predicting Prolonged Stays for the 07:00 AM Worklist

**System & Decision Owners:** Finger Lakes Health System (17 hospitals, Rochester, NY) · Director of Patient Flow & Head of Case Management  
**Pipeline & Reproducibility:** Built along **CRISP-DM** from WP1 (`WP1/data/*.parquet`) and WP2 (`FCT_DAY1_WORKLIST`, `FCT_COMPLETED_STAY`, `DIM_DRG_RULER`). All results come directly from `WP3/train_and_evaluate_wp3.py` and `WP3/results/wp3_metrics.json`.

---

## Executive Summary

In **WP1**, we showed that Finger Lakes lost **181,460 excess bed-days** in 2023 (**192.8 per 100 KPI-eligible admissions**) because post-acute discharge arrangements start too late. In **WP2**, we designed a hybrid hospital data platform that scores new adult admissions at **06:30 AM** and flags the **top 30% (~77–82 patients/day across 45 case managers)** on the **07:00 AM** EHR worklist.

In **WP3**, we test whether a Day-1 supervised model built on real NY SPARCS records is accurate, explainable, and financially viable enough to run that morning list:

- **Validation & Unseen Test Performance:** Trained on 2018 (`111,559` stays) and selected on 2019 (`107,157` KPI stays, `0.680` AUC), our **`HistGradientBoosting` classifier** reaches **`0.634` AUC** on unseen post-COVID 2023 stays (`94,132` KPI stays), catching **42.1% of prolonged stays** (`9,664 / 22,944`) and **53.7% of all excess bed-days** inside the top 30% worklist (vs. 30.0% for random selection and 39.2% for a simple clinical heuristic).
- **KPI & Financial Translation:** Under WP1's **Base Case** (`1.0` bed-day saved per caught stay, `50%` of freed beds refilled), the model reduces the regional KPI from **`192.8` to `182.5` excess bed-days per 100 admissions** (`-10.3`, vs. WP1's Year-1 target of `176.9`) and generates **+$9.37M/year net** (`95% CI: $9.13M–$9.62M`, or **+$4.32M/year** above random flagging). Under **Cash-Only** (`0%` bed refill), it loses **-$2.02M/year** because `34.2%` precision sits below the `53.3%` cash-only break-even bar.
- **Recommendation — `IMPROVE`:** Do not deploy across all 17 hospitals on public billing fields alone, and do not stop. Launch a **90-day controlled pilot in the 4 Rochester hub hospitals** (`76.2%` of stays, `89.3%` of excess bed-days, **+$7.51M/year** Base value) to connect WP2's missing Day-1 signals (`lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby`) before regional rollout.

---

## 1. Business Problem, Target & Temporal Split (CRISP-DM Phases 1–3)

### 1.1 Target Variable and WP1 Hypotheses
Joining `FCT_COMPLETED_STAY` to the frozen 2017 NY statewide 75th-percentile benchmark in `DIM_DRG_RULER` (`1,020` DRG × severity cells, with 2017 DRG/severity fallback for the `7.8%` of stays in post-2017 split codes), we predict a single binary target:
- **`prolonged = 1`** if `los > p75_used`, else `0` (`24.4%` of 2023 KPI stays, averaging `7.91` excess days each).
- Using this model, we directly evaluate **H1** (`>=65%` recall at top 30%), **H2** (concentration of post-acute discharges — SNF, home health, rehab, hospice — in top risk deciles), and **H3** (whether hospital identity predicts delays after patient-mix adjustment), while **H4** (realized days saved per flagged patient) is tested prospectively in the pilot.

### 1.2 Chronological Split & Denominator Alignment
To mirror live deployment across the post-COVID nursing-home crunch without future leakage, we split strictly by year and track both **All Adult Stays** (what arrives at 06:30 AM on Day 1) and **KPI-Eligible Stays** (excluding in-hospital deaths and acute transfers per WP1 Rule 5):

| Split Role | Year | All Adult Stays (Day-1 Scope) | All Prolonged % (Excess / 100) | KPI-Eligible Stays (Excl. Deaths/Transfers) | KPI Prolonged % (Excess / 100) | Pipeline Usage |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Frozen Ruler** | 2017 | 1,020 NY cells | — | — | — | Defines static `p75_used` in `DIM_DRG_RULER` only. |
| **Train Set** | 2018 | **111,559** | 19.3% (120.8) | 106,605 | 19.5% (117.0) | Trains models on all arriving Day-1 patients. |
| **Validation Set** | 2019 | 112,135 | 18.2% (119.7) | **107,157** | 18.3% (116.2) | Compares candidate models on consistent KPI rules. |
| **Unseen Test Set** | 2023 | 99,880 | 24.3% (201.1) | **94,132** | 24.4% (**192.8**) | Evaluated once against WP1's exact financial baseline. |

**Why both denominators matter operationally:** On Day 1 at 07:00 AM, clinicians do not yet know which `5.8%` (`5,748 / 99,880`) of 2023 admissions will end in death or acute transfer. Scoring all `99,880` arriving adults and flagging the top 30% (`29,964` flags/year = **82.1/day**) places `2,128` flags on non-KPI stays and `27,836` on KPI-eligible stays (`29.6%`), still catching `9,546` prolonged KPI stays (**41.6% recall**) and yielding **+$8.85M/year** Base net value even when charging the `$200` review cost on every single one of the `29,964` flags.

### 1.3 Day-1 Data Understanding & 13-Feature Set (`FCT_DAY1_WORKLIST`)
Profiling Day-1 inputs across 2018 Train (`111,559` stays) and 2023 Test (`94,132` KPI stays) reveals stable clinical gradients alongside post-COVID volume shifts:

| Day-1 Input Dimension | 2018 Train Share | 2023 Test Share | 2023 Prolonged Rate (Group vs. Reference) | Modeling & Data-Cleaning Note |
| :--- | :---: | :---: | :---: | :--- |
| **Older Adults (`70 or Older`)** | 44.0% | 46.7% | **27.4%** vs. 18.5% *(age 18–49)* | Strongest demographic predictor of post-acute care need. |
| **Unplanned Arrival (`Emergency`/`Urgent`)** | 81.5% | 86.1% | **25.8%** vs. 15.4% *(`Elective`)* | `80.4%` enter via the ED (`'true'`/`'false'` in 2018–19 standardized to `'Y'`/`'N'`). |
| **Public Payers (`Medicare` / `Medicaid`)** | 63.1% / 14.8% | 63.5% / 16.4% | **25.7%** vs. 19.2% *(Commercial)* | Strong age–payer overlap: **92.3%** of `70+` use Medicare; **50.0%** of `<50` use Medicaid. |
| **4 Rochester Hub Hospitals** | 73.6% | 76.2% | **26.3%** vs. 18.2% *(13 community sites)* | Captures regional referral concentration and site discharge bottlenecks. |
| **Missing 3-Digit ZIP (`is_missing_zip`)** | 0.9% (`995`) | 1.1% (`1,020`) | Preserved as `"MISSING"` + binary flag | Avoids dropping unhoused, rural, or privacy-redacted patients at 06:30 AM. |

We feed **13 clean, non-collinear Day-1 features** aligned with WP2 (`FCT_DAY1_WORKLIST` joined to `DIM_FACILITY`, `DIM_PATIENT`, and `DIM_DRG_RULER`):
- **Administrative, Arrival & Demographic (8):** `permanent_facility_id`, `type_of_admission`, `emergency_department_indicator`, `payment_typology_1`, `age_group`, `gender`, `zip_code_3_digits`, and `is_missing_zip`.
- **Provisional Clinical Proxy (5):** `apr_mdc_code`, `apr_medical_surgical`, `apr_drg_code`, `apr_severity_of_illness_code`, and `p75_used` — representing the admitting ED working diagnosis in WP2's `FCT_DAY1_WORKLIST`. To bracket coding uncertainty without complex simulations, we also evaluate an **8-feature Admin/Demographics Only control** (no diagnosis fields) on the 2023 test set.
- **Strictly Excluded:** Post-discharge columns (`los`, `los_capped`, `patient_disposition`, `total_costs`, `kpi_eligible`, `excess_bed_days`) to prevent leakage, and `race`/`ethnicity` (held out strictly for post-hoc fairness checks). Public SPARCS still lacks WP2's `lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby`.

---

## 2. Modelling Technique & Validation Selection (CRISP-DM Phase 4)

### 2.1 Why Supervised Histogram Gradient Boosting?
- **Supervised vs. Unsupervised:** Historical stays carry verified outcomes (`prolonged`), letting us directly rank daily admissions by overstay probability; unsupervised clustering groups similar patients but cannot optimize the 07:00 AM triage cutoff.
- **Model Type (`HistGradientBoosting`):** Hospital intake mixes high-cardinality codes (`17` hospitals, `264` DRGs, ZIPs, payers) with non-linear interactions (for example, advanced age matters far more for unplanned emergency admissions at congested urban hubs than for planned surgery). Histogram-based gradient boosting splits categorical codes natively without wide one-hot matrices, trains on CPU in **3.7 seconds**, and outperforms linear models without the infrastructure cost or opacity of deep neural networks.

### 2.2 Candidate Comparison on 2019 Validation (`n = 107,157` KPI Stays)
*(Metrics explained briefly: **AUC** = probability a prolonged stay is ranked above a normal stay, from 0.50 random to 1.00 ideal; **Recall@30%** = % of all prolonged stays caught in the top 30% worklist; **Precision@30%** = % of flagged patients who actually overstay.)*

| Candidate Model (Trained on 2018, Evaluated on 2019 KPI) | Train Time | Val AUC | Val Recall@30% | Val Precision@30% | Selection Decision |
| :--- | :---: | :---: | :---: | :---: | :--- |
| Random 30% Selection | 0.0 s | 0.500 | 30.0% | 18.3% | No-skill floor |
| Simple Clinical Heuristic (from WP1 EDA) | 0.01 s | 0.593 | 38.7% | 23.6% | Manual point-score benchmark |
| Logistic Regression (L2, one-hot) | 0.9 s | 0.649 | 46.1% | 28.1% | Linear additive baseline |
| Random Forest (150 bagged trees) | 5.1 s | 0.661 | 46.6% | 28.4% | Non-linear bagged baseline |
| **HistGradientBoosting** *(13 Day-1 features)* | **3.7 s** | **0.680** | **48.9%** | **29.8%** | **Selected Primary Model** |

`HistGradientBoosting` leads every validation metric (`+0.087` AUC and `+10.2 pp` recall above the heuristic; `+0.019` AUC above Random Forest) and is locked in before touching 2023.

---

## 3. Unseen 2023 Test Evaluation vs. WP1 Baseline (CRISP-DM Phase 5)

### 3.1 Test Set Comparison & Primary KPI Impact (`n = 94,132` KPI Stays)

| Benchmark / Model on Unseen 2023 KPI Stays | Test AUC | Test Recall@30% | Test Precision@30% | Post-Intervention KPI (Base 1.0d) | Net Base Value ($/yr) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **2023 Do-Nothing Baseline (WP1)** | — | 0.0% | — | **192.8 / 100** | $0.00M |
| **WP1 Year-1 Aspirational Target (H1 = 65%)** | — | 65.0% | 52.8% | **176.9 / 100** *(-15.8)* | +$17.53M |
| Random 30% Flagging | 0.500 | 30.0% | 24.4% | 185.5 / 100 *(-7.3)* | +$5.05M |
| Admin/Demographics Control *(8 features, no diagnosis)* | 0.600 | 38.5% | 31.3% | 183.4 / 100 *(-9.4)* | +$8.09M |
| Simple Clinical Heuristic (from WP1 EDA) | 0.599 | 39.2% | 31.8% | 183.2 / 100 *(-9.5)* | +$8.32M |
| Logistic Regression | 0.631 | 42.4% | 34.4% | 182.4 / 100 *(-10.3)* | +$9.46M |
| Random Forest | 0.636 | 43.0% | 34.9% | 182.3 / 100 *(-10.5)* | +$9.68M |
| **HistGradientBoosting (Selected on 2019 Val)** | **0.634** | **42.1%** | **34.2%** | **182.5 / 100 (-10.3)** | **+$9.37M** |

**Key evaluation findings:**
1. **Clear lift over baselines, clear gap vs. H1:** Selected `HistGradientBoosting` catches `9,664` prolonged stays (`+2,781` over random) and **53.7% of all regional excess bed-days** (`344.9` excess days/100 in the flagged 30% vs. `127.6` in the unflagged 70%), lowering the regional KPI from **`192.8` to `182.5`** (`65%` of WP1's Year-1 KPI reduction goal). However, public SPARCS fields alone plateau around `42–43%` recall — below WP1's `65%` H1 target — confirming why WP2's nursing-note and SNF-bed features are needed. Even if admission diagnoses are completely missing (`Admin/Demographics Control`), performance stays above random at `0.600` AUC and `+$8.09M/yr`.
2. **Future WP4 Modelling Enhancements:** Notice that while `HistGradientBoosting` clearly won 2019 Validation (`0.680` vs. `0.661`), `Random Forest` (bagging shallower trees) weathered the 4-year post-COVID shift slightly better on 2023 Test (`0.636` vs. `0.634`). In WP4, retraining on recent stays should test a simple `HistGradientBoosting + Random Forest` average for drift stability, alongside a two-stage expected excess-days hurdle score to further prioritize multi-week SNF stays.

### 3.2 Risk Stratification & Descriptive Check of Hypothesis H2

| 2023 Test Risk Bucket (`HistGradientBoosting`) | Stays | Prolonged Rate | Excess Days / 100 | Post-Acute Discharge % (H2) | Cum. Stay Recall | Cum. Excess-Days Share | Cum. Net Base ($/yr) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **D1 (Top 10%)** | 9,414 | **40.5%** | **456.1** | **52.5%** | 16.6% | 23.7% | +$4.04M |
| **D2 (10–20%)** | 9,413 | 31.8% | 303.2 | 51.9% | 29.6% | 39.4% | +$6.80M |
| **D3 (20–30% · Worklist Cutoff)** | 9,413 | 30.4% | 275.4 | 51.5% | **42.1%** | **53.7%** | **+$9.37M** |
| D4–D7 (Middle 40%) | 37,653 | 24.7% | 171.6 | 42.4% | 82.6% | 89.3% | +$16.28M |
| **D8–D10 (Bottom 30%)** | 28,239 | **14.1%** | **69.0** | **28.7%** | 100.0% | 100.0% | +$16.84M |

Prolonged rates drop monotonically from **40.5%** (`D1`) to **14.1%** (`D8–D10`, `10.5%` in `D10`), and excess bed-days per 100 admissions are **6.6× higher** in `D1` (`456.1`) than in the bottom 30% (`69.0`). Supporting **WP1 Hypothesis H2**, **52.0%** of patients in the top-30% worklist require post-acute care (SNF, home health, rehab, or hospice) versus **28.7%** in the bottom 30%, confirming that Day-1 risk flags naturally concentrate patients needing external placement coordination.

---

## 4. Business Translation: Confusion Matrix & Error Costs

At the 30% staffing cap (`28,240` KPI flags/year ≈ `77.4/day` across 17 hospitals; total review cost `$5.65M/yr` at `$200` per flagged patient), the 2023 test confusion matrix is:
- **True Positives (`9,664` / yr, `26.5/day`):** Prolonged stays caught on Day 1 for early discharge planning.
- **False Positives (`18,576` / yr, `50.9/day`):** Early nurse review (`$200` staff time, zero clinical harm) on patients who discharge on time.
- **False Negatives (`13,280` / yr, `36.4/day`):** Prolonged stays outside the top-30% cap that receive standard discharge planning.
- **True Negatives (`52,612` / yr, `144.1/day`):** Routine stays appropriately left unflagged.

Using WP1's verified 2023 unit economics (`$375/day` variable cash saved; `$2,359/day` contribution margin when a freed bed is refilled):

| WP1 Economic Scenario | Assumptions (Saved, Refill) | FP Cost | Missed FN Gross Value | FN / FP Ratio | Break-Even Precision (`p*`) | Selected HGB Net Value ($/yr) | Lift vs. Random 30% |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Cash-Only** | 1.0 d, 0% refill | $200 | $375 | 1.9× | 53.3% | **-$2.02M** | +$1.04M |
| **Conservative** | 0.5 d, 25% refill | $200 | $482 | 2.4× | 41.5% | **-$0.99M** | +$1.34M |
| **Base (Planning Case)** | **1.0 d, 50% refill** | **$200** | **$1,554** | **7.8×** | **12.9%** | **+$9.37M** | **+$4.32M** |
| **Optimistic** | 1.5 d, 75% refill | $200 | $3,216 | 16.1× | 6.2% | **+$25.43M** | +$8.94M |

**Decision-owner takeaway:** Under Base hospital occupancy (`50%` bed refill), missing a prolonged stay (`$1,554`) costs **7.8× more** than a false alarm (`$200`), putting break-even precision at just `12.9%` — well below our realized `34.2%`. Because Deciles 1–9 all exceed `12.9%`, the 30% cutoff is a **case-manager staffing cap**, not a profit peak. Conversely, if freed beds go unfilled (`Cash-Only`) or savings are half a day with low refill (`Conservative`), `34.2%` precision falls short of the `41.5%–53.3%` break-even threshold, meaning deployment must target high-occupancy hubs first and lift precision above `42%` using WP2's EHR features.

---

## 5. Explainability & Fairness (Task 6)

### 5.1 Global Drivers (True Grouped Permutation Importance)
Jointly permuting all columns within each clinical concept across `20,000` unseen 2023 test stays (`5` repeats) shows what drives `HistGradientBoosting`:

| Clinical Feature Group | Grouped `ΔAUC` | Share of Signal | Clinical & Operational Meaning |
| :--- | :---: | :---: | :--- |
| **Provisional Diagnosis & Severity** (`DRG, Sev, P75, MDC, Med/Surg`) | 0.0727 | **41.8%** | Complex surgical/organ-failure stays require longer recovery and post-acute rehab. |
| **Arrival Channel** (`Admission Type, ED Indicator`) | 0.0376 | **21.6%** | Unplanned ED admissions lack pre-arranged home care compared to elective surgery. |
| **Hospital Identity** (`permanent_facility_id`) | 0.0339 | **19.5%** | **Confirms WP1 H3:** Nearly one-fifth of risk comes from hospital discharge processes and local SNF bottlenecks, independent of diagnosis, age, and payer. |
| **Patient Age Group** (`age_group`) | 0.0136 | **7.8%** | Older patients (`70+`) face higher functional care needs at discharge. |
| **Insurance / Payer** (`payment_typology_1`) | 0.0117 | **6.7%** | Medicare/Medicaid authorization rules delay external facility placement. |
| **3-Digit ZIP & Sex** (`zip, is_missing_zip, gender`) | 0.0044 | **2.5%** | Minor geographic and demographic adjustment. |

### 5.2 Individual Patient Explanations (Exact Grouped Shapley Values)
To let nurses trust or challenge any morning alert, we compute exact grouped Shapley contributions (`2^6 = 64` coalitions against 2018 training admissions, `19.1%` baseline risk) so contributions add up to the exact predicted probability:
- **Flagged High-Risk Patient (`64.7%` predicted risk — Top Decile):** Age `70 or Older`, `Emergency` via ED, `Medicare`, admitted to **Strong Memorial Hospital** with `DRG 231` (*Major Large Bowel Procedures*, `Severity 3`). Shifts from `19.1%` baseline: **`+34.7 pp`** Diagnosis & Severity, **`+5.0 pp`** Emergency ED Arrival, **`+3.7 pp`** Strong Memorial hub effect, **`+1.6 pp`** Medicare, **`+1.5 pp`** Age 70+, **`-0.9 pp`** ZIP/Sex (`= 64.7%`). *Actual outcome:* stayed **35 days** (`P75 = 9d` → **26 excess days**), discharged to **Skilled Nursing Home**.
- **Unflagged Low-Risk Patient (`4.2%` predicted risk — Bottom Decile):** Age `30 to 49`, `Elective`, `Private Health Insurance`, admitted to **Nicholas H. Noyes Memorial Hospital** with `DRG 519` (*Uterine & Adnexa Procedures*, `Severity 1`). Shifts from `19.1%` baseline: **`-8.5 pp`** Diagnosis & Severity, **`-3.5 pp`** Elective arrival, **`-1.2 pp`** Private Insurance, **`-1.1 pp`** Age 30–49, **`-0.7 pp`** community hospital, **`-0.0 pp`** ZIP/Sex (`= 4.2%`). *Actual outcome:* stayed **1 day** (`P75 = 3d` → **0 excess days**), discharged to **Home or Self Care**.

### 5.3 Post-Hoc Fairness Check
`race` and `ethnicity` are excluded from model training and audited afterward on 2023 test stays. Because Black/African American patients face higher baseline prolonged rates (`28.0%` vs. `23.8%` White; `287.6` vs. `174.6` excess days/100), the model flags `35.7%` of Black stays and catches **`47.2%`** of their prolonged stays (vs. `28.9%` flagged and `40.8%` recall for White), confirming zero racial under-serving. Across payers, `Medicaid` patients have high excess days (`212.1/100`) but lower recall (`38.4%`) than `Medicare` (`45.5%`) because half of adult Medicaid patients are under age 50; adding WP2's `open_snf_beds_nearby` (specifically Medicaid-accepting SNF beds) directly targets this gap in WP4.

---

## 6. Scalability & Day-to-Day Operation (Task 7)

Measured on a single standard CPU (no GPU) using exact WP2 volumes (`99,880/yr ≈ 275/day` for Finger Lakes; `1,471,788/yr ≈ 4,030/day` for all ~200 NY State hospitals):

| Workload | Finger Lakes (17 Hospitals) | All NY State (~200 Hospitals, 15×) | Operational Fit with WP2 |
| :--- | :---: | :---: | :--- |
| **Annual Retraining** | 111,559 rows → **3.66 s** | 1,471,788 rows → **83.7 s** (`841 MB` RAM) | Structured model fits on one container; WP2's serverless **PySpark** tier handles multi-year historical backfills and raw clinical-note processing. |
| **06:30 AM Batch Scoring** *(encode + score)* | 275 stays → **11.8 ms** | 4,030 stays → **31.8 ms** | Completes well inside WP2's 06:30–07:00 AM batch SLA. |
| **07:00 AM User Concurrency** | ~45 case managers | ~600 case managers | Scores are pre-written at 06:30 AM to on-prem PostgreSQL (`FCT_DAY1_WORKLIST`), serving morning clicks via B-Tree index in **<15 ms** without live model calls. |

**Monitoring & Retraining Cadence:** Because top-30% daily ranking selects a fixed morning quota per hospital, case-manager workload remains stable even when baseline prolonged rates shift (as between 2019's `18.3%` and 2023's `24.4%`). In production, WP2's `dbt` gates check Day-1 completeness before 06:30 AM, monthly jobs track realized KPI, precision/recall, and race/Medicaid parity in `FCT_COMPLETED_STAY`, and the model retrains annually against the frozen 2017 `DIM_DRG_RULER`.

---

## 7. Uncertainty, Recommendation & Decision-Owner Q&A (Task 8)

### 7.1 Statistical vs. Economic Uncertainty
- **Statistical Uncertainty (200-Resample Bootstrap 95% CI on Selected `HistGradientBoosting`):** AUC **`0.629–0.637`**, Recall@30% **`41.5%–42.7%`**, Precision@30% **`33.7%–34.8%`**, Post-KPI **`182.3–182.7`**, and Base Net Value **`$9.13M–$9.62M/yr`**.
- **Economic & Data Uncertainty:** Across WP1's four operational scenarios, net value spans **`-$2.02M` (Cash-Only)**, **`-$0.99M` (Conservative)**, **`+$9.37M` (Base)**, and **`+$25.43M` (Optimistic)** — showing that bed-refill rate and realized days saved (**H4**) outweigh statistical sampling error (`±$0.25M`) by more than 50×.

### 7.2 Recommendation: **`IMPROVE`** (Controlled 4-Hospital Rochester Pilot)
We recommend **`IMPROVE`** — specifically launching a gated **90-day pilot in the 4 Rochester hub hospitals** (Strong Memorial, Rochester General, Unity, Highland), which represent **76.2% of regional stays (`71,754`)**, **89.3% of excess bed-days (`162,018`)**, and **+$7.51M/year** in Base net value (`35.3%` precision, `40.3%` recall):
1. **Days 1–30 (Silent Shadow & WP2 Feature Integration):** Run the 06:30 AM job silently in the 4 Rochester hubs while wiring live EDIS provisional diagnoses, on-premise nursing-note flags (`lives_alone_flag`, `prior_nursing_home_flag`), and `open_snf_beds_nearby`. *Gate:* 07:00 AM SLA `>= 99%` and shadow AUC `>= 0.68`.
2. **Days 31–90 (Controlled Ward Pilot vs. Matched Wards):** Display the 07:00 AM worklist and top-3 Shapley reason codes on intervention wards while holding matched wards as controls to measure **H4** directly.
3. **Day-90 Go/No-Go Gate for 17-Hospital Rollout:** Scale system-wide only if case-manager Day-1 uptake is **`>= 75%`**, precision reaches **`>= 42%`** (clearing Conservative break-even), realized savings reach **`>= 0.5` bed-days per caught stay** with **`>= 40%` bed refill**, and Medicaid/race recall shows no subgroup under-serving.

### 7.3 Direct Answers to the Decision Owner's Three Questions
1. **What impact, profit, and risks can I expect?** Catching `42.1%` of prolonged stays (`53.7%` of excess bed-days) cuts the regional KPI from `192.8` to `182.5` per 100 stays and returns **+$9.37M/year** in the Base case (`+$7.51M/year` in the 4 Rochester hubs alone, vs. `~$10k/year` cloud cost). The primary risk is low bed refill: if freed beds remain empty (`Cash-Only`), the `$5.65M/yr` nurse review cost exceeds direct variable savings (`-$2.02M/yr`).
2. **How was it validated, and how often is it wrong?** Validated strictly out-of-time (`2018` Train → `2019` Validation → unseen `2023` Test) with zero post-discharge leakage. At the 30% worklist cap, `34.2%` of flags are true prolonged stays (`65.8%` false alarms costing `$200` each with zero patient harm) and `57.9%` of prolonged stays fall outside the 30% cap — profitable in the Base case because a missed delay (`$1,554`) costs `7.8×` a false alarm (`p* = 12.9%`).
3. **Why does it decide this, in my use-case logic?** Predictions follow clinical discharge logic: **Diagnosis & Severity (`41.8%`)**, **Unplanned ED Arrival (`21.6%`)**, **Hospital Process Identity (`19.5%`, confirming H3)**, **Age (`7.8%`)**, and **Payer (`6.7%`)**, with each 07:00 AM patient row displaying its exact additive percentage-point drivers so clinicians can verify or override every alert.
