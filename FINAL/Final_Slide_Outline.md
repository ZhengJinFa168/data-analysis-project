# Final Presentation — Blueprint & Speaker Notes (Team E)

**File to submit:** `TEAM-FINAL.pdf` · **Time limit:** max 10 minutes (target: ~8.5–9.0 min) + 5 min Q&A  
**Speakers:** Jin fa Zheng & Andrea Brugnera (clean 50/50 split: Slides 1–6 ≈ 4.5 min · Slides 7–11 ≈ 4.5 min)  
**Style:** Clean, minimal text on slides, simple student English, easy to speak calmly (~95–105 words/min).

---

## Slide 1 — Cover Slide (~15 s)

### Layout
- Clean dark-navy cover slide. Zero boxes, zero metrics, zero extra paragraphs.

### Exact Text on Slide
- **Top small line:** `DATA ANALYSIS (UPM) · FINAL PRESENTATION`
- **Title:** Early Discharge Planning on Day 1
- **Subtitle:** Finger Lakes Health System · 17 Hospitals, New York
- **Bottom line:** `Team E · Jin fa Zheng & Andrea Brugnera` | `December 2026`

### Speaker Notes (~25 words)
> Hello everyone. We are Team E, Jin fa and Andrea. Today we present our project on early discharge planning for the Finger Lakes Health System in New York.

---

## Slide 2 — The Problem (`WP1`) (~45 s)

### Layout
- **Top:** 3 clean KPI tiles (`192.8`, `-$1,554`, `75%`).
- **Bottom:** 1 simple horizontal comparison bar (`41% of patients` vs. `75% of excess bed-days`) + 1 short takeaway line.

### Exact Text on Slide
- **Tag:** `1 · BUSINESS CASE (WP1)`
- **Title:** Late discharge planning blocks 218 hospital beds every day
- **3 Big Numbers:**
  - **`192.8`** — Excess bed-days per 100 admissions in 2023 (`+78%` since 2017, highest in New York)
  - **`-$1,554`** — Estimated loss per avoidable extra bed-day (`$375` direct cost + lost bed capacity, with `$0` extra payment)
  - **`75%`** — Share of excess bed-days from patients waiting for post-hospital care
- **Bottom Visual (2 Horizontal Bars):**
  - *Patients needing a nursing home, rehab, or home care:*
  - **41%** of all admissions → **75%** of all excess bed-days
- **Short Takeaway Line:** Hospitals are paid a fixed amount per admission (DRG). Extra days earn nothing and happen mainly because post-hospital care is organized too late.

### Speaker Notes (~80 words)
> Let's start with the problem. In the United States, hospitals receive a fixed payment per admission, not per day. When a patient stays longer than normal, the hospital gets zero extra revenue and loses about 1,554 dollars per day in direct costs and lost bed capacity. In 2023, Finger Lakes reached 192.8 excess bed-days per 100 admissions, blocking 218 beds every day. As you can see below, 75 percent of these delays come from patients waiting for a nursing home, rehab, or home care.

---

## Slide 3 — The Decision & KPI (`WP1`) (~45 s)

### Layout
- **Left Card:** The operational decision (Who decides, When, Who is flagged, Where).
- **Right Card:** The KPI formula and the WP1 target.
- Plenty of whitespace, short bullet points only.

### Exact Text on Slide
- **Tag:** `1 · BUSINESS CASE (WP1)`
- **Title:** Start discharge planning on Day 1 for the top 30% highest-risk patients
- **Left Card — The Decision & Owners:**
  - **Question:** Can we spot likely overstays on Day 1 to start planning early?
  - **Decision:** Every morning at **07:00**, flag the **top 30%** of new admissions (~80 patients/day, fits our 45 case managers).
  - **Owners:** Director of Patient Flow & Head of Case Management.
  - **Where to start:** The **4 main Rochester hospitals** (76% of stays, **89%** of excess days).
- **Right Card — KPI & WP1 Goal:**
  - **KPI:** Excess bed-days per 100 admissions above the **fixed 2017 NY benchmark** (75th percentile for the same diagnosis and severity).
  - **2023 Baseline:** **`192.8`** (`24.4%` of stays are prolonged).
  - **WP1 Goal (H1):** Catch **65%** of prolonged stays → lower KPI to **`176.9`** (**`+$17.5M/year`**).

### Speaker Notes (~80 words)
> So, what is our decision? Instead of waiting until a patient is already stuck, we want to flag the top 30 percent highest-risk admissions every morning at 7 AM. That is about 80 patients a day, which fits our 45 case managers. The owners are the Director of Patient Flow and the Head of Case Management, starting in the 4 main Rochester hospitals. We measure success with one KPI: excess bed-days per 100 admissions, compared to a fixed 2017 benchmark.

---

## Slide 4 — Data Engineering Pipeline (`WP2`) (~55 s)

### Layout
- **Center:** 2 clean side-by-side cards separated by a vertical dashed **Privacy Wall (HIPAA)** line with arrows (`hashed IDs →` / `← risk scores`).
- **Bottom:** 1 single short line defending the architecture choice.

### Exact Text on Slide
- **Tag:** `2 · DATA ENGINEERING (WP2)`
- **Title:** Hybrid hospital pipeline: strict privacy inside, one daily batch in the cloud
- **Subtitle:** Public SPARCS data arrives months after discharge, so production connects 4 hospital systems and 2 public feeds.
- **Left Card — Inside the Hospital (On-Premise · Private):**
  - **4 Hospital Sources:** Admissions (`HIS`), Emergency Dept, Nursing notes, Billing *(after discharge, for KPI only)*.
  - **Local Privacy & Cleaning:** Strip names into one **hashed patient ID** across all 17 hospitals; turn notes into `Yes/No` flags (*lives alone*, *prior nursing home*).
  - **07:00 Output:** Scores return to **PostgreSQL** inside the hospital EHR.
- **Right Card — Cloud Analytics (AWS · Anonymous Codes Only):**
  - **2 Public Feeds:** Daily NY nursing-home beds + yearly SPARCS history.
  - **Storage & ETL (06:15):** **S3 Parquet** (`Raw → Clean → Star Schema`) + **4 quality checks** (unique IDs, completeness, valid codes, **strict 06:00 cutoff**).
  - **Scoring (06:30):** Daily batch scores ~275 patients in **`< 0.02 s`**.
- **Bottom 1-Line Justification:** Hybrid keeps names inside the hospital while unifying 17 sites; one daily batch fits a 07:00 decision with no need for real-time streaming or 24/7 clusters.

### Speaker Notes (~90 words)
> Public SPARCS data is published months after discharge, so it cannot run a 7 AM list. Our architecture connects 4 hospital systems and 2 public feeds using a hybrid design. Inside the hospital, patient names and raw notes never leave the building. We replace names with a hashed ID and turn notes into simple yes-or-no flags. In the cloud, we unify all 17 hospitals in Parquet tables, run 4 quality checks at 6:15 with a strict 6 AM cutoff, and score 275 patients in milliseconds before sending the list back at 7 AM.

---

## Slide 5 — Target, Features & Validation (`WP3`) (~50 s)

### Layout
- **Top:** 1 compact horizontal strip showing the year split (`2018` → `2019` → `2023`).
- **Bottom:** 2 clean side-by-side cards (`Live Day-1 Features` vs. `Excluded Leakage & Diagnosis Limit`).

### Exact Text on Slide
- **Tag:** `3 · MODEL SETUP (WP3)`
- **Title:** Target definition, strict Day-1 features, and validation by year
- **Top Strip — Validated Forward in Time (No Random K-Fold):**
  - `2018 Train` → `2019 Validate & Choose Model` → *(2020–22 COVID skipped)* → **`2023 Final Test (94,132 stays)`**
  - *Target (`prolonged = 1`):* Stay longer than the fixed 2017 NY P75 benchmark (`24.4%` in 2023).
- **Bottom Left Card — Live Day-1 Model (8 Features):**
  - **Only data known at admission:** Hospital, admission type, Emergency entry, insurance, age, sex, 3-digit ZIP, and `missing-ZIP` flag.
  - **Excluded (leakage):** Length of stay, discharge destination, costs, procedures.
- **Bottom Right Card — Limit of Public Data:**
  - In SPARCS, **diagnosis (`DRG`) and severity** are coded **after discharge**.
  - We keep them **out** of our live Day-1 model, and only test a 13-feature version separately as an **upper-bound reference** to see how much diagnosis helps.

### Speaker Notes (~85 words)
> To build the model, we defined a binary target: 1 if the stay is longer than the fixed 2017 benchmark, 0 otherwise. We validated forward in time: training on 2018, choosing the model on 2019, skipping COVID years, and testing once on 94,000 stays from 2023. We avoided random k-fold so future data never leaks into training. For our live model, we kept only 8 features truly known at admission. Since diagnosis and severity in SPARCS are coded at discharge, we test them separately only as an upper-bound reference.

---

## Slide 6 — Model Selection & Unseen 2023 Results (`WP3`) (~60 s)

### Layout
- **Left:** 1 compact 5-row table (`2019 Validation — Model Comparison`) + 2 short bullets on why Gradient Boosting was chosen.
- **Right:** 1 clean bar chart (`Unseen 2023 Test — Prolonged Stays Caught in Top 30%`) with the `65%` dashed WP1 goal line + 1 short takeaway line.

### Exact Text on Slide
- **Tag:** `4 · MODEL & TEST RESULTS (WP3)`
- **Title:** Gradient Boosting beats simple baselines, catching 39% on unseen 2023 stays
- **Left — 2019 Validation (Top 30% Cutoff):**

| Candidate Model | ROC AUC | Prolonged Caught |
| :--- | :---: | :---: |
| Random 30% list | 0.50 | 30% |
| Simple WP1 Rule | 0.59 | 39% |
| Logistic Regression | 0.65 | 46% |
| Random Forest | 0.66 | 47% |
| **Gradient Boosting (Chosen)** | **0.68** | **49%** |

  - *Why Gradient Boosting:* Best ranking for a top-30% list, handles categories and missing values natively, trains in `< 7 s`. *(Discarded: regression — skewed by 100-day outliers; clustering — cannot rank risk).*
  - *Note:* Candidates benchmarked with diagnosis fields; Day-1 only scores `0.62 AUC / 41%` on 2019.
- **Right — Unseen 2023 Test (94,132 stays, Top 30%):**
  - **Bar Chart (3 bars vs. 65% dashed target line):**
    - `Random 30%`: **30%** *(AUC 0.50 · 24.4% precision)*
    - **`Live Day-1 Model (8 features)`**: **`39%`** *(AUC 0.60 · 31.5% precision · **45%** of all excess days)*
    - `With Diagnosis (Ceiling, 13 feat.)`: **43%** *(AUC 0.64 · 34.8% precision · **53%** of excess days)*
  - **Takeaway:** **WP1 goal (65%) is not met.** Every model hits a `0.60–0.64` ceiling on public data — the gap is **missing Day-1 clinical and social data**, not the algorithm.

### Speaker Notes (~95 words)
> On the left, you can see our 2019 model comparison at the top 30 percent cutoff. Gradient Boosting won with 0.68 AUC, and it also handles hospital codes and missing ZIP codes natively. We rejected regression because extreme stays distort the ranking, and clustering because it cannot rank risk. On the right are the final results on unseen 2023 stays. Our live Day-1 model catches 39 percent of prolonged stays, and 45 percent of all excess bed-days, beating random selection. Even with diagnosis, we reach 43 percent, below our 65 percent goal because public data lacks Day-1 notes.

---

## Slide 7 — What Drives the Risk Score & Fairness (`WP3`) (~60 s)

### Layout
- **Left:** 1 clean horizontal bar chart (`Which Day-1 inputs matter most for the risk score?`).
- **Right Top:** 1 clean Shapley waterfall chart for one real 2023 patient (`18% → 28%`).
- **Right Bottom:** 1 amber callout box on the Medicaid fairness gap.

### Exact Text on Slide
- **Tag:** `5 · INTERPRETABILITY & FAIRNESS (WP3)`
- **Title:** Hospital and emergency arrival drive the Day-1 risk score
- **Left Chart — Which Day-1 Inputs Matter Most? (Feature Importance, Total = 100%):**
  - **Which hospital admits the patient:** **41%**
  - **Emergency vs. planned arrival:** **25%**
  - **Insurance type:** **14%**
  - **Patient age:** **13%**
  - **Home area (ZIP) & sex:** **7%**
  - *Short note:* Hospital weighing **41%** confirms WP1 Hypothesis H3 — delays depend on hospital workflow, not only patient illness.
- **Right Top — One Real 2023 Patient (Shapley Breakdown):**
  - Starts from **18%** average risk → **Strong Memorial (+3.3)** + **Area/sex (+1.9)** + **Age 70+ (+1.8)** + **Medicare (+1.3)** + **Emergency (+1.3)** = **28% risk (Top 10%)**.
  - *Actual outcome:* Stayed **30 days** (benchmark: 11), went to a nursing home.
- **Right Bottom — Fairness Warning (Insurance Check):**
  - **Medicaid** patients have the most excess days (`212/100`), but the Day-1 model catches only **24%** vs. **46% for Medicare** (Medicaid patients are younger, and social/bed barriers are missing). Must be fixed in the pilot.

### Speaker Notes (~95 words)
> Now let's look inside the live Day-1 model. On the left, we show how much each input drives the risk score. The admitting hospital accounts for 41 percent, followed by emergency arrival at 25 percent. This supports our idea that delays are also a hospital process problem. On the right, we show how we explain a single flag to a nurse using Shapley values: starting from an 18 percent average, each factor pushes this real patient up to 28 percent risk. Finally, our fairness check found a clear gap: Medicaid patients are caught much less than Medicare, so we must fix this in the pilot.

---

## Slide 8 — Business Value, Error Costs & Uncertainty (`WP3`) (~60 s)

### Layout
- **Left:** 2 clean horizontal cost bars (`False Positive: $200` vs. `False Negative: $1,554`) + 1 short summary line with Day-1 live counts.
- **Right:** 1 clean horizontal scenario bar chart (`-$2.3M`, `-$1.4M`, **`+$8.2M`**, `+$23.0M`) + 1 short takeaway on uncertainty.

### Exact Text on Slide
- **Tag:** `6 · BUSINESS VALUE & UNCERTAINTY (WP3)`
- **Title:** Worth +$8.2M/year in the base case, but value depends on bed reuse
- **Left Card — Cost of Each Error (Why Top 30% Makes Sense):**
  - **False Positive (false alarm): `$200`** — ~3 hours of review, zero patient harm.
  - **False Negative (missed overstay): `$1,554`** — **7.8× costlier** than a false alarm.
  - *Live Day-1 counts (2023):* **8,892** caught, **19,348** false alarms, **14,052** missed. Accepting ~2 false alarms per true catch pays off because a miss costs nearly 8× more.
- **Right Chart — Annual Net Value of the Live Day-1 Model Across Scenarios:**
  - *Cash only (1 day saved, 0% beds refilled):* **`-$2.3M`**
  - *Conservative (0.5 day, 25% refilled):* **`-$1.4M`**
  - **Base case (1 day, 50% refilled):** **`+$8.2M`** *(model adds **`+$3.1M`** lift above `+$5.1M` random; up to `+$9.6M` with diagnosis)*
  - *Optimistic (1.5 days, 75% refilled):* **`+$23.0M`**
- **Short Takeaway:** Statistical noise is tiny (`AUC 0.597–0.606`). The real uncertainty is operational: **how many days we save and whether freed beds are refilled** (Hypothesis H4).

### Speaker Notes (~95 words)
> Let's translate these predictions into money. On the left, a false alarm costs about 200 dollars of case-manager time and causes no harm to the patient. Missing a prolonged stay costs 1,554 dollars — almost 8 times more. That is why accepting about two false alarms per true catch is economically justified. On the right, in our base case of 1 day saved and 50 percent bed reuse, the live model generates 8.2 million dollars per year — 3.1 million above random selection. However, if freed beds stay empty, the program loses money. So the biggest uncertainty is operational, not statistical.

---

## Slide 9 — How Case Managers Use the List (`WP4`) (~50 s)

### Layout
- **Top / Main:** Clean, updated screenshot of the **07:00 EHR Worklist** (no post-discharge `sev. 3` tags and no generative-AI `"✦ Morning Briefing"` box — showing realistic Day-1 reasons, open local nursing-home beds, and `Claim` / `Not relevant` buttons).
- **Bottom:** Simple 5-step horizontal morning timeline (`06:00` → `06:30` → `07:00` → `07:30` → `08:00`).

### Exact Text on Slide
- **Tag:** `7 · EXPLOITATION & WORKFLOW (WP4)`
- **Title:** Embedded in the hospital EHR: the model ranks, the case manager decides
- **Visual:** Clean 07:00 Worklist Mockup (Strong Memorial Hospital · Top 30% ranked patients with Day-1 risk reasons, suggested action, open nursing-home beds, and **`Claim`** / **`Not relevant`** buttons).
- **5-Step Daily Routine:**
  - **`06:00`** Data cutoff → **`06:30`** Batch scoring → **`07:00`** Open tab in EHR *(no new login)* → **`07:30`** Morning ward huddle → **`08:00`** Click **Claim** & start referral on Day 1.
- **Short Note:** Every `Claim` or `Not relevant` click is saved in PostgreSQL so we measure real adoption and review false-alarm feedback monthly.

### Speaker Notes (~80 words)
> How does this work on Monday morning? We do not build a separate app or send noisy pop-up alerts. At 7 AM, case managers open a simple tab inside the hospital EHR they already use. It shows the top 30 percent new admissions ranked by risk, with clear Day-1 reasons, a suggested action, and open nursing-home beds nearby. At the 7:30 ward huddle they review the patients, and by 8 AM they click Claim to start planning. The model only ranks; the case manager always decides.

---

## Slide 10 — 90-Day Pilot Plan (`WP4`) (~50 s)

### Layout
- **Top:** 3 clean phase cards (`Days 1–45`, `Days 46–90`, `Day 90 Gate`).
- **Bottom:** 1 compact horizontal strip listing the **4 missing Day-1 data feeds** added before live testing.

### Exact Text on Slide
- **Tag:** `8 · ADOPTION PLAN (WP4)`
- **Title:** 90-day pilot in the 4 Rochester hubs before scaling to 17 hospitals
- **Subtitle:** The 4 main hubs cover **76% of stays** and **89% of all excess bed-days** (~60 flags/day).
- **3 Phase Cards:**
  1. **Pre-Pilot & Days 1–45 · Retrain & Silent Run:** Connect the 4 missing Day-1 feeds, retrain offline on **past closed EHR stays**, and run the 06:30 pipeline silently (`≥ 99%` on-time check, nothing shown to nurses yet).
  2. **Days 46–90 · Live Controlled Test:** Turn on the 07:00 worklist in **intervention wards** vs. **matched control wards** (with 1-hour nurse training and 1 champion per hub).
  3. **Day 90 · Go / No-Go Gate (3 Checks):**
     - **Adoption:** `≥ 75%` of flagged patients claimed by 08:00.
     - **Quality & Fairness:** Recall improves over `39%` **and** Medicaid catch rate approaches Medicare.
     - **Real Impact (H4):** Days saved vs. control wards beat break-even.
- **Bottom Strip — 4 Missing Feeds Connected:** Emergency working diagnosis · Nursing notes (*lives alone*, *prior nursing home*) · Open nursing-home beds by insurance · Past hospital stays.

### Speaker Notes (~85 words)
> Instead of rolling out to all 17 hospitals immediately, we propose a 90-day pilot in the 4 main Rochester hubs, which represent 89 percent of all excess bed-days. First, we connect the 4 missing Day-1 feeds, retrain offline on historical closed EHR stays, and run the pipeline silently for 45 days to verify reliability. Then, from day 46 to 90, we go live on intervention wards and compare them with matched control wards. We scale to all 17 hospitals only if all three Day-90 gate checks pass.

---

## Slide 11 — Impact on WP1 KPI, Limits & Recommendation (`WP4 → WP1`) (~55 s)

### Layout
- **Left:** 1 clean 4-bar chart showing the effect on the **WP1 KPI** (`192.8 → 185.5 → 183.3 → 176.9`).
- **Right:** 2 short cards (`Monitoring Plan` and `Honest Limitations`).
- **Bottom Banner:** Clear final recommendation (`IMPROVE`).

### Exact Text on Slide
- **Tag:** `9 · IMPACT & RECOMMENDATION (WP4 → WP1)`
- **Title:** Closing the loop on the WP1 KPI: recommend IMPROVE via pilot
- **Left Chart — WP1 KPI: Excess Bed-Days per 100 Admissions (Base Case):**
  - `2023 Baseline`: **`192.8`**
  - `Random 30%`: **`185.5`**
  - **`Live Day-1 Model (today)`**: **`183.3`** *(reaches `182.3` with diagnosis — **60–66%** of WP1 KPI reduction)*
  - `WP1 Target (65% caught)`: **`176.9`**
- **Right Top Card — Monitoring:**
  - **Daily:** Data feeds on time. **Weekly:** Claim rate by 08:00.
  - **Monthly:** Precision, Medicaid fairness, drift, and WP1 KPI vs. control wards.
  - **Yearly:** Retrain model, keeping the **2017 benchmark fixed**.
- **Right Bottom Card — Main Limitations:**
  - **Bed reuse & days saved (H4)** are not proven by historical data (`-$2.3M` if beds stay empty).
  - **~2 in 3 flags are false alarms** (controlled via the 30% cap).
  - **15–20% of Day-1 diagnoses change later** (handled by Day-3 re-scoring).
- **Bottom Banner:** **Recommendation: IMPROVE.** Run the 90-day pilot in the 4 Rochester hubs to add live Day-1 data, fix Medicaid fairness, and prove real bed-days saved before full rollout.

### Speaker Notes (~90 words)
> Finally, let's close the loop with the KPI we set in WP1. Assuming one day saved per caught stay, our current Day-1 model lowers excess bed-days from 192.8 to 183.3 — about 60 percent of the way to our WP1 target. After go-live, we monitor data daily, adoption weekly, and model quality, Medicaid fairness, and the KPI every month against the same fixed 2017 benchmark. Because bed reuse and real days saved are still unproven, our recommendation is IMPROVE: run the 90-day pilot first, and scale only if the results are confirmed. Thank you.

---

## Speaking Time Check (~95–105 words/min, calm non-native pace)

| Speaker | Slides | Approx. Words | Estimated Time |
| :--- | :--- | :---: | :---: |
| **Speaker 1** | Slides 1–6 *(Cover, WP1, WP2, WP3 Model & Results)* | ~455 words | **~4 min 20 s – 4 min 45 s** |
| **Speaker 2** | Slides 7–11 *(Drivers/Fairness, Value/Uncertainty, WP4 Workflow, Pilot & Impact)* | ~445 words | **~4 min 15 s – 4 min 40 s** |
| **Total** | **11 clean slides** | **~900 words** | **~8 min 40 s – 9 min 25 s** *(safe buffer under 10 min)* |
