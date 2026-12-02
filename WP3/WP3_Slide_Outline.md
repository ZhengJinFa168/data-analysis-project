# WP3 — Slide-by-Slide Presentation Outline (Simple, Clear & Natural)

> **Style Goal:** Simple, natural university-student English that anyone (including the professor or an external viewer who never saw our code) can understand immediately. Fewer secondary numbers, strong **bold** emphasis on what truly matters, and zero cryptic code/database names on slides.

---

## Slide 1 — Cover Slide

**Title:** Predicting prolonged hospital stays at admission  
**Subtitle:** Finger Lakes Health System · Risk model for the 07:00 AM discharge-planning worklist  

**Left Box — From WP1 & WP2 (The Context):**
- **The problem and the pipeline**
- WP1 found **$17.5M/year** in avoidable bed-days and set a goal to catch **65%** of prolonged stays by reviewing only the **top 30%** of admissions (~82 patients/day).
- WP2 built the daily data pipeline that prepares the morning list by **07:00 AM**.

**Right Box — WP3 Results & Decision (`IMPROVE`):**
- **Useful ranking lift, but needs a 90-day pilot first**
- **Unseen 2023 Result:** Catches **39%–43%** of prolonged stays (below our **65% goal**) and adds **+$3.1M to +$4.6M/year** above random selection (**0.60–0.64 AUC**).
- **Decision (`IMPROVE`):** Run a **90-day pilot** in the **4 main Rochester hospitals** to connect live Day-1 Emergency and social notes before full rollout.

---

## Slide 2 — `4.1. Features and Target` (`CRISP-DM · Data preparation`)

**Title:** Target definition and the Day-1 data limit  
**Subtitle:** Trained on **2018–2019** (224,000 stays) and tested once on unseen **2023** stays (94,000 stays).

**Left Box — Target (`prolonged`):**
- **Stay longer than the fixed 2017 benchmark**
- Equals **`1`** if a stay exceeds the **75th percentile** of New York stays in **2017** for the same condition and severity (**1,020 groups**, frozen from WP1 so the bar never shifts).
- In 2023, **24.4%** of stays are prolonged.

**Right Top Box — The Limit of Public Hospital Data:**
- **Missing Day-1 notes & late diagnosis coding**
- Public SPARCS records lack **Day-1 Emergency notes** and **social factors** (living alone, prior nursing home, open nursing-home beds nearby).
- Also, **diagnosis (DRG) and severity** are coded **at discharge** — and severity rises if complications happen during the stay.

**Right Bottom Split — How We Handled It (Reporting a Range):**
- **Lower Bound (8 true Day-1 features):** Only data known at admission — **age, sex, arrival type, Emergency entry, insurance, hospital, and 3-digit ZIP** *(no diagnosis)*.
- **Upper Bound (13 features):** Adds **discharge diagnosis (DRG) and severity** as an optimistic clinical proxy.

---

## Slide 3 — `4.2. Technique` (`CRISP-DM · Modeling`)

**Title:** Why we chose binary classification with Gradient Boosting  
**Subtitle:** Every morning at **07:00 AM**, nurses have capacity to review only the **top 30%** of new admissions (~82 patients/day).

**Top Banner — Our Choice (`HistGradientBoostingClassifier`):**
- Outputs a **probability `P(prolonged)`** for each new admission so we can **sort patients from highest to lowest risk** and flag the **top 30%**.

**Bottom 3 Cards — Why Not Other Techniques:**
1. **Why not regression on excess days?** A few extreme stays (**30–100+ days**) pull squared-error regression off track and **hurt the ranking** right around our **30% cutoff**.
2. **Why not unsupervised clustering?** Clustering **groups similar illnesses** together, but **does not learn** who is likely to exceed the **2017 benchmark**.
3. **Keeping the pipeline simple:** **One main model** (no parallel sub-models or heavy target encoding) because Gradient Boosting handles **categories** and **missing ZIP codes (~1%)** natively.

---

## Slide 4 — `4.3. Candidate Models on Validation` (`CRISP-DM · Modeling`)

**Title:** Comparing candidate models on the 2019 validation set  
**Subtitle:** Trained on **2018** and compared at the same **30% nurse cap** on **2019** (107,000 stays) before touching 2023.

**Left Chart:** Bar chart of **% of Prolonged Stays Caught @ Top 30%** (`Random 30%`, `Simple Rule 38.7%`, `Day-1 Only 41.4%`, `Logistic Reg. 46.1%`, `Random Forest 46.6%`, **`Gradient Boosting 48.9% · 0.68 AUC`**).

**Right 3 Cards:**
- **Why time split instead of k-fold CV:** Random cross-validation would **mix 2019 into 2018** (leaking the future); **2017** is our frozen benchmark and **2020–2022** were COVID years.
- **Best model on 2019:** **Gradient Boosting wins (`0.68 AUC`)**, catching **48.9%** of prolonged stays in the top 30% by combining age, Emergency arrival, and hospital effects.
- **Refit before final test:** Once selected, we **re-train on 2018 + 2019 combined** (**224,000 stays**) before testing once on unseen **2023**.

---

## Slide 5 — `4.4. Evaluation on Unseen 2023 Stays` (`CRISP-DM · Evaluation`)

**Title:** Unseen 2023 results: clear lift over random, below the 65% goal  
**Subtitle:** Post-COVID delays rose sharply in 2023; we report the **Day-1 Lower Bound** alongside the **Diagnosis Upper Bound**.

**Left Chart:** 3 bars (`Random 30%`, **`Day-1 Only: 38.8%`**, **`With Diagnosis: 42.8%`**) vs. dashed line **`WP1 Goal: 65% (Not Met)`**.

**Right Simple Table:**

| Metric on Unseen 2023 Test | Random 30% | Day-1 Only (Lower) | With Diagnosis (Upper) |
| :--- | :---: | :---: | :---: |
| **AUC Score** | 0.50 | **0.60** | **0.64** |
| **Prolonged Stays Caught** *(Goal: 65%)* | 30% | **39%** | **43%** |
| **Extra Value Added vs. Random** | $0 | **+$3.1M / yr** | **+$4.6M / yr** |

**Right Bottom Takeaway Box:**
- **Why we miss the 65% goal:** With **94,000 test stays**, statistical noise is tiny — the gap comes from **missing Day-1 Emergency and social notes** in public data.
- **What the model adds in dollars:** Under WP1 base assumptions, random 30% already yields **+$5.1M/yr**; the model adds **+$3.1M to +$4.6M/yr** on top (**+$8.2M–$9.6M** total).

---

## Slide 6 — `4.5. What an Error Costs` (`CRISP-DM · Evaluation`)

**Title:** Missing a prolonged stay costs nearly 8 times a false alarm  
**Subtitle:** Base-case error costs (1 day saved, 50% of freed beds reused) and how well the score concentrates real delays.

**Left 2 Error Cards:**
- **False Positive · False alarm (`-$200`):** A nurse checks a patient on Day 1 who leaves on time anyway. **Low cost, zero patient harm.**
- **False Negative · Missed delay (`-$1,554`):** We miss a prolonged stay and lose the chance to free up a bed early (**7.8×** costlier than a false alarm).

**Right Chart — Actual Excess Bed-Days per 100 Patients by Risk Group:**
- Plain labels: `Lowest 30% risk (71 days)`, `Middle 40% risk (172 days)`, `Top 20–30% (248 days)`, `Top 10–20% (302 days)`, **`Top 10% highest risk (476 days)`**.
- **Bottom Callout:** Flagging the **top 30%** captures **53% of all excess bed-days** — and **over half (53%)** of flagged patients need a **nursing home or rehab** after discharge (vs. **29%** in the lowest-risk group).

---

## Slide 7 — `4.6. What Drives Each Prediction` (`CRISP-DM · Evaluation`)

**Title:** What drives the risk score — and how it treats patient groups  
**Subtitle:** Explaining global drivers, single-patient examples, and subgroup checks in plain clinical terms.

**Left Chart — Share of Model Importance (%):**
- **Diagnosis & severity (coded at discharge):** **43%**
- **How the patient arrives (Emergency vs. planned):** **22%**
- **Which hospital admits the patient:** **18%**
- **Patient age:** **10%** | **Insurance type:** **5%** | **Home area (ZIP) & sex:** **2%**

**Right 3 Simple Cards:**
1. **Why diagnosis weighs 43% (Main Limit):** Severity rises with ward complications, so **43%** of the upper-bound score is **not fully known on Day 1**. The **18% hospital weight** reflects both slower discharge workflows and sicker patients at big hubs.
2. **Two real patient examples:** An **older Emergency patient** on Medicare at Strong Memorial scored **51% risk** *(stayed 30 days, went to a nursing home)*. A **planned surgery patient** aged 30–49 scored **2% risk** *(went home in 1 day)*.
3. **Subgroup fairness check:** **No sign of racial under-flagging** — **Black patients** have more prolonged stays (**28%**) and are flagged **more often (36%)** than White patients (**29%**). **Medicaid** patients are flagged less often because public data lacks **housing barriers**.

---

## Slide 8 — `4.7. Scalability` (`CRISP-DM · Deployment`)

**Title:** Fast enough for 11 hospitals today — and all of New York tomorrow  
**Subtitle:** Measured training and morning scoring speed on standard hardware, with no expensive 24/7 AI servers.

**Top 3 Key Numbers:**
- **`< 7 seconds`** — to train on **224,000** regional stays
- **`< 0.02 seconds`** — to score **~275** new admissions each morning
- **`~1.5 minutes`** — to train on all **1.5 million** New York State stays

**Bottom 3 Simple Cards:**
- **Training (Once a year):** Re-training on two full years of hospital history takes **under 7 seconds** (**1.5 minutes** for all of New York). Adding hospitals simply adds rows.
- **Scoring (Every morning at 06:30):** Scoring overnight admissions takes **milliseconds**, so the **top 30% worklist (~82 patients/day)** is always ready before the **07:00 AM** nurse shift.
- **Users (45 Care Managers):** Nurses open one **daily morning list** — no millisecond real-time predictions and **no costly 24/7 GPU servers** needed.

---

## Slide 9 — `4.8. Impact and Uncertainty` (`CRISP-DM · Evaluation`)

**Title:** Total net value ranges from -$2.3M to +$26M depending on bed reuse  
**Subtitle:** Why operational bed reuse — not statistical noise — drives the financial range.

**Top Visual Range Bar:**
- **`-$2.3M`** *(Worst case: freed beds stay empty)* <--- **`+$8.2M–$9.6M Base Case`** *(Model adds **+$3.1M–$4.6M** over +$5.1M random)* ---> **`+$26.0M`** *(Best case: 75% of freed beds reused)*

**Bottom 3 Simple Cards:**
- **Why the range is so wide:** With 94,000 test stays, statistical noise is tiny. The **$28M swing** comes from operations: **reusing freed beds (50%–75%)** generates major value, while **empty beds (0%)** produce a net loss.
- **Model lift is always positive:** Even in the **worst case** where empty beds make the program lose money overall, using the model **cuts losses by ~$1M/year** compared to picking patients at random.
- **How to narrow the range:** Run a **live hospital pilot** to measure **real days saved** and **how often freed beds get refilled** before rolling out region-wide.

---

## Slide 10 — `4.9. Recommendation` (`CRISP-DM · Deployment`)

**Title:** Recommendation: IMPROVE with a 90-day pilot in 4 main hospitals  
**Subtitle:** Do not deploy across all 11 hospitals yet — add missing Day-1 data and verify bed reuse first.

**Top Decision Banner:**
- **Decision: `IMPROVE` via a 90-day pilot · not full rollout yet, not stop**
- The model adds **+$3.1M–$4.6M/year** over random in the base case, **but catches only 39%–43%** of prolonged stays (below our **65% goal**). We upgrade and test it first where almost all delays happen.

**Middle Scope Bar:**
- **`4 Main Rochester Hospitals · 76% of patients · 89% of all excess bed-days`** | `7 Smaller Hospitals · 11% of excess days`

**Bottom 2 Pilot Steps:**
- **Days 1–45 · Add Real Day-1 Data:** Connect **live Emergency notes**, whether the patient **lives alone**, **prior nursing-home stays**, and **open nursing-home beds nearby** — replacing post-discharge diagnosis proxies.
- **Days 46–90 · Test Live & Go / No-Go:** Use the **07:00 AM top-30% list** in the **4 main hubs** and measure **actual days saved** and **bed reuse**. Roll out to all 11 hospitals **only if** accuracy moves toward **65%** and net savings are confirmed.
