# WP3 — Speaker Notes & Decision-Owner Q&A Guide

**Target Audience:** The Decision Owner (**Director of Patient Flow** & **Head of Case Management**, Finger Lakes Health System — 17 hospitals, Rochester, NY).  
**Format:** 10 slides, ~10-minute presentation + 5-minute Q&A.

---

## Slide-by-Slide Speaker Notes

### Slide 1 — Cover & Executive Verdict (`IMPROVE`)
> "In WP1 we quantified 181,460 excess bed-days across Finger Lakes — 192.8 per 100 KPI admissions — and in WP2 we designed the hospital pipeline that refreshes `FCT_DAY1_WORKLIST` by 07:00 AM. In WP3, we test whether a Day-1 model built on real NY SPARCS data is trustworthy enough to drive that morning list. Tested on 94,132 unseen 2023 admissions, our selected `HistGradientBoosting` model catches 42.1% of prolonged stays and 53.7% of excess bed-days inside the top 30% worklist, cutting the KPI to 182.5 and generating +$9.37M a year in the Base case. Because public SPARCS lacks living-alone notes and live nursing-home beds, our recommendation is **IMPROVE**: launch a controlled 90-day pilot in the 4 Rochester hub hospitals to wire those WP2 signals before regional deployment."

### Slide 2 — Target, Temporal Split & Denominators
> "We join `FCT_COMPLETED_STAY` to the frozen 2017 benchmark in `DIM_DRG_RULER` to predict a single binary target: whether a stay exceeds the 2017 statewide P75 (`prolonged = 1`, 24.4% in 2023). To avoid future leakage, we train on all 111,559 arriving adult stays in 2018, select our model on 2019 KPI stays (107,157), and evaluate once on unseen 2023 KPI stays (94,132). We also check live Day-1 dilution: when we score all 99,880 arriving 2023 adults at 06:30 AM, 2,128 of the 29,964 top-30% flags (~82.1/day) fall on patients who later die or transfer, yet we still catch 41.6% of prolonged KPI stays and net +$8.85M a year even after charging $200 on every flag."

### Slide 3 — Day-1 Data Understanding, 13 Features & Anti-Leakage
> "Before modelling, we profiled our Day-1 inputs: patients 70+ make up 46.7% of 2023 stays (92.3% on Medicare), unplanned arrivals reach 86.1%, and the 4 Rochester hubs admit 76.2% of patients. We fixed a SPARCS coding change in `emergency_department_indicator` ('true'/'false' in 2018–19 vs. 'Y'/'N' in 2023) and preserved the 1,020 missing ZIPs via `is_missing_zip = 1`. Our model uses 13 clean Day-1 features from `FCT_DAY1_WORKLIST`, `DIM_FACILITY`, `DIM_PATIENT`, and `DIM_DRG_RULER`, excluding all post-discharge fields (`los`, `patient_disposition`, `total_costs`, `kpi_eligible`) and holding `race` and `ethnicity` out for fairness checks."

### Slide 4 — Technique Choice & Candidate Models on 2019 Validation
> "We use supervised learning because every historical stay has a verified outcome to rank the 07:00 AM cutoff. Among four candidate approaches evaluated on 107,157 validation stays in 2019, a `Simple Clinical Heuristic (from WP1 EDA)` catches 38.7% of prolonged stays (`0.593` AUC), `Logistic Regression` reaches 46.1% (`0.649`), `Random Forest` hits 46.6% (`0.661`), and `HistGradientBoosting` wins clearly across all metrics at `0.680` AUC, `48.9%` recall, and `29.8%` precision while training in 3.7 seconds on CPU."

### Slide 5 — Unseen 2023 Test Evaluation, Deciles & H1/H2
> "On 94,132 unseen post-COVID 2023 stays, `HistGradientBoosting` achieves `0.634` AUC, `42.1%` recall (`34.2%` precision), and captures `53.7%` of all excess bed-days, lowering the regional KPI from `192.8` to `182.5` (-10.3 per 100 vs. WP1's Year-1 target of `176.9`). Even an 8-feature Admin/Demographics control without any diagnosis reaches `0.600` AUC (`+$8.09M/yr`). Across deciles, prolonged rates drop monotonically from `40.5%` in D1 to `14.1%` in D8–D10, and post-acute discharges drop from `52.5%` (`52.0%` across Top 30%) to `28.7%` — confirming WP1 Hypothesis H2. Note that `Random Forest` held up slightly better on 2023 (`0.636`), motivating a simple `HGB + RF` ensemble test in WP4."

### Slide 6 — Business Translation & Error Cost Asymmetry
> "Translating metrics into hospital economics: flagging the top 30% (`28,240` KPI stays/year, `$5.65M/yr` nurse cost) catches `9,664` prolonged stays and produces `18,576` false alarms. A false alarm costs `$200` (3 hours of case-manager review, zero clinical harm), whereas missing a prolonged stay forfeits `$1,554` in Base cash and refilled bed capacity — `7.8×` more expensive, putting break-even precision at `12.9%`. That yields `+$9.37M/yr` net in the Base case (`+$4.32M` above random), while Cash-Only (`0%` bed refill, `53.3%` break-even) loses `-$2.02M/yr`."

### Slide 7 — Explainability: Global Drivers (H3) & Local Shapley Cases
> "True grouped permutation importance on 20,000 test stays shows `Provisional Diagnosis & Severity` drives `41.8%` of AUC, `Arrival Channel` drives `21.6%`, and `Hospital Identity` drives `19.5%` — confirming WP1 Hypothesis H3 that site discharge workflows drive delays beyond patient illness mix. At the bedside, exact grouped Shapley contributions sum from the `19.1%` baseline to each patient's exact risk: a 70+ Emergency Medicare bowel-surgery stay at Strong Memorial (`DRG 231, Sev 3`) scores `64.7%` (`+34.7 pp` diagnosis, `+5.0 pp` ED arrival, `+3.7 pp` Strong Memorial — stayed 35 days to SNF), while an elective procedure at Noyes (`DRG 519, Sev 1`) scores `4.2%` (stayed 1 day home)."

### Slide 8 — Day-1 Risk Gradients & Post-Hoc Fairness Check
> "With `race` and `ethnicity` excluded from training, post-hoc auditing confirms equitable support: Black patients experience higher prolonged rates (`28.0%` vs. `23.8%` White; `287.6` vs. `174.6` excess days/100) and receive higher flag rates (`35.7%` vs. `28.9%`) and higher recall (`47.2%` vs. `40.8%`). However, `Medicaid` patients have lower recall (`38.4%`) than `Medicare` (`45.5%`) despite `212.1` excess days/100 because half of adult Medicaid patients are under age 50. Feeding WP2's `open_snf_beds_nearby` for Medicaid-accepting facilities directly addresses this gap."

### Slide 9 — Scalability & Day-to-Day Operation
> "Daily scoring and retraining easily fit our WP2 SLA on standard CPU hardware. End-to-end encoding plus scoring takes `11.8 ms` for Finger Lakes' 275 daily admissions and `31.8 ms` for all 4,030 daily adult admissions across New York State. Annual retraining takes `3.66 seconds` on 111,559 Finger Lakes stays and `83.7 seconds` (`841 MB` peak RAM) on all `1,471,788` NY 2023 adult stays. At 07:00 AM, 45 to 600 case managers read pre-computed rows from on-prem PostgreSQL (`FCT_DAY1_WORKLIST`) in under `15 ms` with zero live model calls, while WP2's serverless PySpark tier handles multi-year historical backfills and raw clinical notes."

### Slide 10 — Uncertainty, Recommendation (`IMPROVE`) & Decision-Owner Q&A
> "Statistical uncertainty on our selected `HistGradientBoosting` model is narrow (`95% CI: $9.13M–$9.62M` Base net value), whereas economic assumptions span `-$2.02M` (Cash-Only) to `+$25.43M` (Optimistic). We therefore recommend **IMPROVE** via a gated 90-day pilot in the 4 Rochester hubs (`76.2%` of stays, `89.3%` of excess days, `+$7.51M/yr` Base): Days 1–30 in silent shadow mode while wiring `lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby` (`SLA >= 99%`, `AUC >= 0.68`); Days 31–90 in controlled ward testing; and system-wide 17-hospital rollout at Day 90 only if nurse uptake hits `>= 75%`, precision reaches `>= 42%`, and savings reach `>= 0.5` bed-days per caught stay with `>= 40%` refill."

---

## Decision-Owner Q&A Summary (The 3 Brief Questions)

1. **What impact, profit, and risks can I expect?**  
   Cuts the regional KPI from `192.8` to `182.5` excess bed-days per 100 stays (`-10.3`) and delivers **+$9.37M/yr** net in the Base case (`95% CI: $9.13M–$9.62M`; `+$7.51M/yr` in the 4 Rochester hubs alone). Main risk: under `Cash-Only` (`0%` bed refill), `34.2%` precision sits below the `53.3%` break-even bar (`-$2.02M/yr`), so deployment must start in high-occupancy hubs and add WP2's EHR features.
2. **How was it validated, and how often is it wrong?**  
   Strict out-of-time split (`2018` Train → `2019` Validation → unseen `2023` Test) with zero post-discharge leakage. At the 30% worklist cap (`28,240` flags), `34.2%` are true prolonged stays (`65.8%` false alarms at `$200` nurse time, zero patient harm) and `57.9%` of prolonged stays fall outside the 30% cap — profitable under Base economics because a missed delay (`$1,554`) costs `7.8×` a false alarm (`p* = 12.9%`).
3. **Why does it decide this, in my use-case logic?**  
   Driven by **Provisional Diagnosis & Severity (`41.8%`)**, **Unplanned ED Arrival (`21.6%`)**, **Hospital Identity (`19.5%`, confirming WP1 H3)**, **Age (`7.8%`)**, and **Payer (`6.7%`)**, with each 07:00 AM alert displaying exact additive percentage-point Shapley reasons (e.g., `Strong Memorial + Emergency ED + DRG 231 Sev 3 = 64.7%`).
