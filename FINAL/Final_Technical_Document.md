# Day-1 Discharge Planning — Final Technical Document

**Team E · Jin fa Zheng & Andrea Brugnera** · Data Analysis (UPM)
**Health system:** Finger Lakes Health System (17 hospitals around Rochester, NY)
**Decision owners:** Director of Patient Flow and Head of Case Management

This document joins WP1–WP4 into one story. Detailed versions: `WP1/WP1_Executive_EDA_and_Business_Case.ipynb`, `WP2/WP2_Master_Technical_Document.md`, `WP3/WP3_Master_Technical_Document.md`, `WP4/WP4_Technical_Document.md`. Model numbers come from `WP3/results/wp3_metrics.json`; the checks on one list per hospital, the simple rule and the pilot length come from `FINAL/results/memo_checks.json` and `FINAL/results/pilot_power.json`. The executive version is `FINAL/TEAM-MEMO.pdf`.

---

## Executive summary

**Decision.** Every morning at **07:00**, flag the **30% of new admissions** most likely to stay too long, so case managers start discharge planning on **Day 1**. The owners are the Director of Patient Flow and the Head of Case Management.

**What it is worth.** In the base case (1 day saved per caught stay, half of freed beds refilled):
- the programme returns **+$8.2M–$9.6M a year**;
- of that, **+$3.1M–$4.6M** comes from the model's ranking over random flagging.

These figures use **one list for the 17 hospitals together**, as tested in WP3. In practice each hospital has its own list, which gives **+$7.5M–$9.0M** (§3.4).

The value depends mostly on whether freed beds are refilled: **−$2.3M** if they stay empty, **+$26M** in the optimistic case.

**The problem it solves.**
- US hospitals are paid per admission, not per day. Every extra day costs money, earns nothing and blocks a bed.
- In 2023 Finger Lakes had **181,460 excess bed-days**: **192.8 per 100 admissions**, the highest of the 8 New York regions and **+78%** since 2017.
- Three quarters of them (**74.8%**) belong to patients waiting for a nursing home, rehab or home care, which suggests that post-hospital care is arranged too late.

**One story, WP1 to WP4.**

| | What it set or delivered |
|---|---|
| **WP1** | The goal: catch **65%** of prolonged stays in the top 30%, worth **$17.5M** a year, KPI from 192.8 to **176.9** |
| **WP2** | A simple pipeline: one 06:00 batch, a 07:00 list inside the hospital record, ~$1,200 a year in cloud costs |
| **WP3** | The model catches **39–43%**: **60–66% of the WP1 KPI goal** (192.8 → 183.3–182.3) and **47–55% of the WP1 value** ($8.2M–$9.6M of $17.5M) |
| **WP4** | A 90-day pilot that adds the missing Day-1 data, then a go/no-go gate; about 9 months of live use to prove the days saved |

**Which model goes live.** The **Day-1 model**: gradient boosting on 8 fields known at admission (0.60 AUC, 38.8% caught on 2023). It is replaced by the version with the live emergency diagnosis only if that version beats it in the pilot's silent run. That version's ceiling on public data is 0.64 AUC and 42.8%.

**The gap to 65% is our storyline.** Missing data explains part of it, and a different algorithm does not close it. The emergency working diagnosis, social factors from nursing notes, open nursing-home beds by insurance and past admissions are not in public data. The pilot adds them one at a time and measures what each adds.

**Recommendation: IMPROVE.** Run a **90-day pilot in the 4 Rochester hub hospitals** (76% of stays, 89% of excess days):
- connect the Day-1 feeds and run silently;
- go live on intervention wards against control wards;
- on Day 90, continue in the hubs only if data, use, accuracy, fairness and safety checks pass;
- scale to all 17 hospitals only after about 9 months of live use, when the days saved are proven.

---

## Chapter 1 · Business case (WP1)

### 1.1 The question, the decision and its owner
- **Question:** which new patients are likely to stay too long, and can we act early enough to shorten their stay?
- **Decision:** at admission, flag likely overstays so case managers start arranging post-hospital care on Day 1, not at the end of the stay.
- **Owners:** Director of Patient Flow (beds) and Head of Case Management (the people who act).
- **Levers:**
  - **When** planning starts: Day 1 instead of near discharge.
  - **Who** is flagged: the top 30%, limited by case-manager time.
  - **Where** we start: the 4 hub hospitals.
  - **What** is done: nursing-home or rehab referral, family meeting, home-care set-up.

### 1.2 KPI and baseline
- **KPI: excess bed-days per 100 admissions.** An excess day is a day beyond the typical stay (the 75th percentile, P75) for the same diagnosis group and severity in New York State in 2017.
- **The 2017 ruler is frozen** for the whole project (1,020 diagnosis × severity cells), so every year is measured the same way.
- **Example:**
  - Typical stay 3 days, patient stays 5 → 2 excess days.
  - Typical stay 10 days, patient stays 9 → 0 excess days.
- **2023 baseline: 192.8.** That is 181,460 excess days on 94,132 stays; 24.4% of stays are prolonged, by 7.9 days on average.
- **Who counts:**
  - Patients who died or were moved to another acute hospital had no discharge anyone could plan, so they are out of the KPI.
  - They stay in the model's data, because on Day 1 nobody knows how the stay will end.

### 1.3 What the data shows

| Finding | Number |
|---|---|
| The problem is growing | Like for like, 108.1 (2017) → 192.5 (2023), **+78%**; rest of New York 128.9 |
| Post-hospital care drives it | 41% of stays → **74.8% of excess days**. Nursing-home patients: 515 excess days per 100 stays, 6.6× those who go home |
| A few hospitals hold most of it | 4 Rochester hubs (Strong Memorial, Rochester General, Unity, Highland): **76% of stays, 89% of excess days** |
| A few conditions hold most of it | 30 of 272 diagnosis groups → 53% of excess days (sepsis, heart failure, lung infections, stroke, dementia) |
| It is visible on Day 1 | Emergency or urgent admissions: 207–258 excess days per 100 vs 81 for planned ones. Medicare and Medicaid: 205–212 vs 108–114 for private insurance |

- **Addressable part:** even at its own 2017 rate the system would have ~101,700 excess days (a normal tail no programme removes).
- **The gap above that is ~79,700 days a year = 218 beds every day.**

### 1.4 What it is worth (WP1 estimate)
- **Value of a saved day:**
  - **Cash $375.** Only the variable 16% of a $2,344 day is saved, because 84% of hospital costs are fixed.
  - **Capacity $2,359** if the freed bed is refilled by another paid admission.
- **Cost:** $200 per flagged patient (about 3 hours of case-manager time, our assumption). Flagging 30% = 28,240 patients a year = **$5.65M**.
- **Assuming the flag catches 65% of prolonged stays (H1).** The 65% was a target set to size the opportunity, not derived from data:

| Scenario | Days saved per caught stay | Beds refilled | Net per year |
|---|:---:|:---:|:---:|
| Conservative | 0.5 | 25% | +$1.5M |
| Base | 1.0 | 50% | **+$17.5M** |
| Optimistic | 1.5 | 75% | +$42.3M |

- **Break-even:**
  - 1.0 saved day per caught stay on cash alone;
  - 0.24 day if half the freed beds are refilled.

### 1.5 Hypotheses we set

| Hypothesis | Result |
|---|---|
| **H1:** Day-1 data catches ≥ 65% of prolonged stays in the top 30% | **Not met:** 39–43% (WP3) |
| **H2:** the need for post-hospital care is predictable on Day 1 | **Supported:** 52.5% of flagged patients need it vs 29.0% of the lowest-risk 30% |
| **H3:** hospital differences remain after patient-mix controls | **Consistent:** hospital is the 3rd strongest driver (18%) |
| **H4:** early planning saves more than break-even per caught stay | **Open:** measured in the WP4 pilot |

---

## Chapter 2 · Data engineering (WP2)

### 2.1 Why public data is not enough
- SPARCS (the public NY dataset we used) is written **after discharge**: final diagnosis, severity and costs are coded 5–14 days later. It also lacks:
  - patient ID;
  - dates;
  - Day-1 diagnosis;
  - social factors (lives alone, came from a nursing home);
  - nursing-home bed availability.
- SPARCS can prove the business case and train a first model. **It cannot run a 07:00 worklist.**

### 2.2 One daily batch (simplified from the WP2 design)
The model is used once a day and scores all ~275 new admissions in **18 ms**. So the pipeline is a batch, not a stream:
- **Every morning:** 06:00 extract → privacy gateway → 4 checks + scoring → scores back on-site → 07:00 worklist.
- **After discharge:** nightly extract of final coded stays → monthly KPI and yearly retraining (6.6 s).

**What we removed from the WP2 design, and why:**
- **Kafka streaming.** Its only purpose was to catch overnight admissions (about 1 in 5 emergency admissions arrive between midnight and 06:00). A 06:00 extract already includes them, so streaming adds cost and moving parts and changes no decision.
- **Redshift warehouse.** The KPI is computed on ~100,000 stays a year, which a small PostgreSQL database (or DuckDB over the stored files) handles in seconds.
- **Airflow.** Three scheduled jobs (morning, nightly, monthly) need a simple scheduler, not an orchestration platform.

### 2.3 Sources

| Source | Gives us | How we read it |
|---|---|---|
| Admission & bed system (ADT) | Patient, age, payer, hospital, ward, times | 06:00 extract |
| Emergency department system | ED arrival, triage, **Day-1 working diagnosis** | 06:00 extract |
| Nursing intake notes | **Lives alone, came from a nursing home** (turned into yes/no flags on-site) | 06:00 extract |
| Coding & billing | Final diagnosis group, severity, costs | Nightly extract, for the KPI only |
| Partner nursing homes | Open nursing-home beds nearby, by insurance accepted | Daily, agreed directly |
| Public SPARCS + Census | 2017 ruler, history, area deprivation | Yearly |

**Correction:** WP2 planned to read open beds daily from the public Health Data NY census. That file (`uhyy-xp9s`) holds weekly counts, is published monthly and has no insurance data, so it can only show trends.

### 2.4 Architecture
- **Privacy split (hybrid):**
  - **Names, record numbers and note text never leave the hospital.**
  - A gateway on-site replaces identities with a keyed hash (HMAC). Only the hospitals hold the key.
  - The cloud (AWS) sees only pseudonymised codes and yes/no flags. This can still be protected health information, so a business associate agreement (BAA), encryption and access logs are required.
  - Names are re-attached on-site when the worklist is shown.
- **Pipeline:** 06:00 and nightly extracts (on-site) → privacy gateway → S3 storage (Parquet) in three layers → 4 quality checks → scoring in one small container (Polars + scikit-learn) → PostgreSQL on-site (worklist) and a small cloud database (KPI dashboard).
  - **Bronze:** raw copy.
  - **Silver:** clean stay records.
  - **Gold:** star schema.
- **Main ETL steps (Silver):**
  1. One patient ID across the 17 hospitals; names hashed.
  2. Remove duplicate messages; keep a **"what we knew at 06:00" snapshot** and a "latest" snapshot.
  3. Standardise payer codes; turn note text into two yes/no flags (handling "does **not** live alone").
  4. Apply the WP1 scope rules (adults, medical-surgical, no rehab codes); keep deaths and transfers but mark them out of the KPI.
  5. **Anti-leakage split:** the Day-1 table may hold nothing recorded after 06:00.
- **Data model (Gold):**
  - 2 fact tables: `FCT_DAY1_WORKLIST` (one row per new admission) and `FCT_COMPLETED_STAY` (one row per discharge).
  - 4 dimensions: facility, patient, date, and the frozen ruler `DIM_DRG_RULER`.
- **Quality gate before every 06:30 run** (4 checks, written as dbt tests):
  - unique IDs;
  - no missing key fields (and an alert if a hospital sends zero admissions);
  - valid codes and nothing after 06:00;
  - overnight data has arrived.

- **Governance:**
  - The two decision owners own the list; the data team owns the pipeline; a change of model needs joint approval.
  - Case managers see only their own hospital; analysts see coded data; race and ethnicity are used only for fairness checks.
  - Every score is stored with its model version and data snapshot.
  - Raw data is archived after 90 days and kept 7 years (New York requires at least 6 for medical records).

### 2.5 Choices defended against alternatives

| We chose | Instead of | Why |
|---|---|---|
| One 06:00 batch, list at 07:00 | Streaming + real-time alerts | One decision a day; the batch already includes overnight admissions; alerts cause fatigue |
| Hybrid on-site + cloud | All cloud / all on-site | Privacy for identities; cheap compute for the rest |
| One small container (Polars + scikit-learn) | Always-on Spark cluster | 275 patients score in 18 ms; even all of New York retrains in 96 s on one CPU |
| PostgreSQL on-site + small cloud database | Redshift warehouse | ~100,000 stays a year; a warehouse is built for billions |

**One cost (estimate at AWS list prices, for the 17 hospitals):**

| Item | Per month |
|---|---:|
| Storage (S3, ~20 GB a year, kept 7 years) | < $5 |
| One small container: morning scoring, nightly batch, monthly report (~15 min a day) | ~$5 |
| Small database + dashboard for the KPI | ~$45 |
| Secure link to the hospital network (site-to-site VPN) | ~$36 |
| Logs and alerts | ~$10 |
| **Total** | **~$100 (~$1,200 a year)** |

The on-site PostgreSQL runs on existing hospital servers. **The real cost of the programme is case-manager time: $5.65M a year** (28,240 flags × $200). The cloud is about 0.02% of that. The estimate does not include the connection to the record system, legal agreements, on-site servers or the staff who maintain the pipeline.
- **Scale:** the same design handles all of New York (15×, ~4,000 admissions a day, 52 ms to score).

### 2.6 Limits
- We assume 15–20% of Day-1 diagnoses change later. We re-score on Day 3 after a new diagnosis or ICU transfer.
- Notes for patients admitted just before 06:00 may be missing; the model must handle gaps.
- The patient ID only links stays inside the 17 hospitals.
- The 17 hospitals are not one organisation (Strong Memorial and Highland are UR Medicine; Rochester General and Unity are Rochester Regional Health). We treat them as one system to have one owner and one KPI; each group would sign its own data agreement.

---

## Chapter 3 · Data science (WP3)

### 3.1 Target and data
- **Target:** prolonged stay = yes if the stay is longer than the 2017 P75 for its diagnosis and severity (24.4% in 2023).
- **Split by time, never shuffled**, so the model never sees the future:

| Role | Year | Stays |
|---|---|---|
| Train | 2018 | 111,559 |
| Choose the model | 2019 | 107,157 |
| Refit the chosen model | 2018 + 2019 | 223,694 |
| **Final test (used once)** | **2023** | **94,132** |

We skipped 2020–2022 (COVID) and did not use k-fold cross-validation: mixing years would leak future outcomes into training.

### 3.2 Feature engineering: the key decisions
- **Leakage rule:** only data known at admission.
  - Length of stay, discharge destination, costs and the KPI fields are excluded.
- **Two honest bounds**, because the public diagnosis and severity are coded after discharge:
  - **Day-1 model (lower bound, 8 features):** hospital, admission type, ED arrival, payer, age, sex, 3-digit zip, missing-zip flag. All known at admission.
  - **With diagnosis (upper bound, 13 features):** adds diagnosis group, clinical area, medical/surgical, severity and the typical stay (P75). These stand in for the Day-1 working diagnosis the live system will have.
- **Which model goes live:** the **Day-1 model**. The version with the live emergency diagnosis replaces it only if it beats it in the pilot's silent run (AUC ≥ 0.68). The upper bound is a ceiling, not a promise: it uses the diagnosis coded after discharge, which also reflects complications during the stay.
- **Cleaning:**
  - 2016 diagnosis codes padded to 3 digits.
  - The 7.8% of stays in post-2017 split codes use a fallback ruler.
  - ED flag values standardised.
  - Missing zips kept as "MISSING" plus a flag, so no patient drops off the list.

### 3.3 Technique and candidates
- **We chose scikit-learn HistGradientBoosting:**
  - a supervised model that ranks patients, which is exactly what a "top 30%" list needs;
  - it handles hospital and diagnosis codes natively and learns interactions such as hospital × arrival × age;
  - it trains in seconds on one CPU.
- **Not clustering:** it cannot rank patients against a cut-off.
- **Not a neural network:** not needed for structured codes.

| Candidate (2019 validation) | AUC | Catches (top 30%) |
|---|:---:|:---:|
| Random 30% | 0.500 | 30.0% |
| Simple rule from the WP1 analysis | 0.593 | 38.7% |
| Logistic regression | 0.649 | 46.1% |
| Random forest | 0.661 | 46.6% |
| **HistGradientBoosting (chosen)** | **0.680** | **48.9%** |

### 3.4 Results on unseen 2023 data

**One list for the 17 hospitals together:**

| Model | AUC | Catches (recall) | Flags that are right (precision) | KPI after | Model lift vs random | Total value (base) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| Do nothing | — | 0% | — | 192.8 | — | $0 |
| Random 30% | 0.500 | 30.0% | 24.4% | 185.5 | $0 | +$5.05M |
| Simple WP1 rule | 0.599 | 39.2% | 31.8% | 183.2 | +$3.27M | +$8.32M |
| **Day-1 model (goes live)** | **0.601** | **38.8%** | **31.5%** | **183.3** | **+$3.12M** | **+$8.17M** |
| **With diagnosis (ceiling)** | **0.641** | **42.8%** | **34.8%** | **182.3** | **+$4.57M** | **+$9.62M** |
| WP1 goal (H1) | — | 65.0% | 52.8% | 176.9 | +$12.48M | +$17.53M |

**One list per hospital (how it will run):**

| Model | Catches | Right flags | Excess days covered | KPI after | Lift vs random | Total value (base) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| Simple WP1 rule | 36.0% | 29.3% | 35.4% | 184.0 | +$2.14M | +$7.19M |
| **Day-1 model (goes live)** | **36.8%** | **29.9%** | **38.3%** | **183.8** | **+$2.44M** | **+$7.49M** |
| With diagnosis (ceiling) | 41.2% | 33.5% | 48.8% | 182.7 | +$3.99M | +$9.04M |

- **Why one list per hospital:** a single list puts 99.5% of the flags in the 4 hubs and flags only 4% of Rochester General's patients, although 26% of them overstay. The model learned hospital differences from 2018–2019, when that hospital had the lowest rate of the four hubs.
- **Model against rule:** with one shared list they catch the same number of stays (the difference is within noise) and the rule is worth slightly more; the model covers more excess days (44.6% vs 41.1%). With one list per hospital the model is better on both. The rule catches only 6–12% of Medicaid long stays. If the pilot data brings no gain, the simpler rule should be used.

The points below use the single list.

- **How much of the WP1 goal we reach:** 60–66% of the KPI improvement (192.8 → 183.3–182.3, target 176.9) and 47–55% of the value ($8.2M–$9.6M of $17.5M). Recall gives the same picture: 38.8–42.8% of a 65% goal.
- **Excess days covered:** the flagged 30% hold **45–53% of all excess bed-days**.
- **Why random flagging already pays (+$5.05M):** in the base case break-even needs only 12.9% of flags to be right, and 24.4% of all patients overstay. The model's real contribution is the **lift: +$3.1M–$4.6M**.
- **Retesting on 2023:** random forest ties the gradient-boosting model (both 0.641 AUC). Its lead from 2019 narrowed on post-COVID data.
- **Sampling noise is tiny:** 95% bootstrap range for AUC is 0.597–0.606 (Day-1 model) and 0.636–0.645 (with diagnosis).

### 3.5 The gap to 65%: what is missing
H1 is not met. Changing the technique does not close the gap (on 2023 every candidate lands between 0.60 and 0.64 AUC). As a rough guide, 65% would need an AUC of about 0.82. Public SPARCS lacks this Day-1 data:

| Missing Day-1 data | Why it should help | Evidence so far |
|---|---|---|
| Emergency working diagnosis | Diagnosis is the strongest signal | The discharge-coded stand-in adds +4 points (38.8% → 42.8%) |
| Nursing notes: lives alone, came from a nursing home | Predicts the need for post-hospital care | 75% of excess days are post-hospital-care patients (WP1) |
| Open nursing-home beds by insurance | Placement delays, mostly for Medicaid | Medicaid caught least (§3.7) |
| Past admissions per patient | Frequent returners stay longer | Needs the patient ID (WP2) |

We do not claim how far these close the gap: the pilot measures it, feed by feed (§4.3).

### 3.6 The cost of errors (one year)
- **Counts (with diagnosis):** 9,824 caught, 18,416 false alarms, 13,120 missed, 52,772 correctly left off. Day-1 model: 8,892 caught, 19,348 false alarms, 14,052 missed.
- **False alarm ≈ $200** of review time, with no harm to the patient.
- **Missed prolonged stay ≈ $1,554** ($375 cash + half of $2,359 capacity): **7.8× a false alarm.** That is why we accept about 2 false alarms for every right flag.

| Scenario (days saved, beds refilled) | Total value per year |
|---|:---:|
| Cash only (1.0, 0%) | −$2.31M to −$1.96M |
| Conservative (0.5, 25%) | −$1.36M to −$0.91M |
| **Base (1.0, 50%)** | **+$8.17M to +$9.62M** |
| Optimistic (1.5, 75%) | +$22.95M to +$25.95M |

**The biggest uncertainty is economic, not statistical.** Bed refill and real days saved matter far more than model noise.

### 3.7 What drives the live model
The explanations are computed for the **Day-1 model that goes live** (`FINAL/day1_model_explainability.py`, same method as WP3). It reproduces the WP3 test AUC of 0.601.

**Share of the model's signal (grouped permutation importance, 20,000 test stays):**

| Driver | Day-1 model (live) | With diagnosis (ceiling) |
|---|:---:|:---:|
| Diagnosis & severity | — | 42.8% |
| Hospital | **40.7%** | 18.4% |
| Arrival (emergency vs planned) | **25.1%** | 22.2% |
| Insurance | **13.9%** | 5.0% |
| Age | **13.1%** | 9.5% |
| Home area & sex | **7.2%** | 2.1% |

- **Without a diagnosis, the hospital carries most of the signal.** This supports H3: part of the delay is process, not patients.
- **Per patient (exact Shapley values):** each flag shows how much every factor moves the risk from the average.
- **Example:** a 70+ Medicare emergency admission at Strong Memorial:
  - The live model rates them **28%** (average 18%), in the **top 10%**. The hospital adds +3.3 points, home area & sex +1.9, age +1.8, Medicare +1.3, emergency arrival +1.3.
  - With the diagnosis (spinal surgery, severity 3), the risk rises to 51%, the diagnosis alone adding +13.5 points.
  - Real outcome: stayed 30 days vs a typical 11, then went to a nursing home.
- **Fairness check by insurance (live model):**
  - Medicaid patients have the most excess days (212 per 100), yet the model catches only **24% of their prolonged stays vs 46% for Medicare**. Blue Cross and private patients are caught at 8% and 12%.
  - The cause: without a diagnosis, the model leans on age and insurance, and more than half of Medicaid patients are under 50.
  - With one list per hospital the gap is wider: 13% vs 47%.
  - The with-diagnosis version narrows the gap (38.7% vs 45.3%; 36.0% vs 44.0% per hospital).
  - By race the gap is small: 38% of long stays caught for White patients, 35% for Black patients (one list per hospital).
  - **This must be fixed before any rollout:** the emergency diagnosis is connected first, and the Day-90 gate checks it.

### 3.8 Does it scale?
- Retraining on 223,694 stays: **6.6 s** on one CPU.
- Scoring a day (~275 patients): **18 ms**.
- All of New York (15×): 96 s to retrain, 52 ms to score.

---

## Chapter 4 · Exploitation (WP4)

### 4.1 Consumption: who uses what, and when

| Time | What happens | Who |
|---|---|---|
| 06:00 | Day-1 data cut-off | Data platform |
| 06:30 | Every new admission is scored and ranked per hospital | Scoring job |
| **07:00** | **Worklist opens inside the hospital record system:** top 30% of each hospital, with reasons and a suggested action | Case managers (~45, our estimate) |
| 07:30 | Ward huddle with the nurse in charge | Case manager, ward team |
| 08:00 | Case manager **claims** the patient; the click is stored | Case manager |
| Day 1–2 | Planning starts: referral, family meeting, home care | Case manager, social worker |
| Monthly | KPI and model report | Director of Patient Flow |

**Design choices:**
- **One morning list, not alerts.**
- **Inside the existing record system, not a new app:** no second login.
- **A ranked list with reasons, not a yes/no verdict:** the model supports the decision, the case manager decides.

### 4.2 Prototype (`WP4/WP4_Mockups.pdf`)
1. **Daily flow:** the timeline above.
2. **07:00 worklist:** ranked patients with bed, risk, top reasons, suggested action and a Claim button, plus open nursing-home beds today.
3. **Patient detail:** why the patient is flagged (real Shapley values), stay timeline vs the typical stay, a Day-1 checklist, and Claim / "Not relevant" buttons.
4. **Director's dashboard:** KPI for pilot vs control wards, insurance check, Day-90 checklist.

### 4.3 Adoption: 90-day pilot in the 4 hubs (~60 flags a day)

| Phase | Days | What happens | Exit check |
|---|---|---|---|
| Connect & retrain | 1–45 | Add the Day-1 feeds **one at a time**, retrain, run **silently** (scores stored, not shown) | Data on time ≥ 99% of mornings; AUC ≥ 0.68 |
| Live test | 46–90 | The best silent-run model goes live on intervention wards vs matched control wards | Decision 1 (Day 90): continue in the hubs? |
| Proof of value | ~9 months live | The same comparison continues | Decision 2: extend to other hospitals? |

**Closing the gap, feed by feed (silent run):**

| Feed added | Gap it targets | Measured by |
|---|---|---|
| Emergency working diagnosis | Diagnosis signal | Catch rate vs the Day-1 model |
| Nursing notes: lives alone, came from a nursing home | Need for post-hospital care (H2) | Catch rate, post-acute share of flags |
| Open nursing-home beds by insurance | Placement delays | Medicaid catch rate |
| Past admissions (patient ID) | Frequent returners | Catch rate |

**People side:**
- 1-hour training and a 1-page guide for each case manager.
- One champion per hub.
- "Not relevant" reasons reviewed monthly.

**Decision 1, on Day 90: continue in the hubs?**

| Check | Threshold |
|---|---|
| Data on time | ≥ 99% of mornings |
| Silent-run AUC | ≥ 0.68 |
| Flagged patients claimed by 08:00 | ≥ 75% |
| Flags that really overstay | ≥ 42% (hubs today: 33%), which means ≈ 48% of prolonged stays caught in the hubs |
| Medicaid catch rate | ≥ 80% of the Medicare rate (hubs today: 25%; 82% with diagnosis) |
| 30-day returns and deaths | No worse than control wards |

**Decision 2, after about 9 months live: extend to other hospitals?**

| Check | Threshold |
|---|---|
| Days saved per caught stay | ≥ 0.5, with a 95% interval above zero |
| Freed beds reused | ≥ 40% |
| Time per flagged patient | About 3 hours or less |
| Decision 1 checks | Still pass |

**Why two decisions.** 45 live days can only reveal a saving of about 2.5 days per caught stay. Showing one day needs about 277 live days in the four hubs, and half a day about 3 years (`FINAL/pilot_power_check.py`; 80% power, stays capped at 60 days, ward differences ignored).

If a check fails: improve (more data, retrain) or stop. Do not scale.

### 4.4 Monitoring

| What | Indicator | How often |
|---|---|---|
| Data health | Feeds on time; missing notes | Daily |
| Adoption | % claimed by 08:00; % "not relevant" | Weekly |
| Model | Precision, recall, score drift | Monthly |
| Fairness | Catch rate by insurance and race | Monthly |
| Safety | 30-day returns, deaths | Monthly |
| **Outcome** | **Excess bed-days per 100 stays (WP1 KPI)**, days saved, bed reuse | Monthly |

- **Retraining:** yearly, or earlier if drift is detected.
- **The 2017 ruler never changes**, so the KPI stays comparable with the 192.8 baseline.

### 4.5 Impact on the WP1 KPI

| | Prolonged stays caught | KPI (excess days per 100) |
|---|:---:|:---:|
| Baseline 2023 | — | **192.8** |
| Random 30% | 30% | 185.5 |
| Our model, one list per hospital | 37–41% | 183.8–182.7 |
| **Our model, one list for all 17** | **39–43%** | **183.3–182.3** |
| WP1 target | 65% | 176.9 |

*Assumes 1 day saved per caught stay; the pilot measures the real figure.*

- **Share of the WP1 goal:** 60–66% of the KPI improvement; $8.2M–$9.6M of the $17.5M WP1 value (47–55%). With one list per hospital: 57–63% and 43–52%.
- **Pilot hubs alone:** model lift of +$2.1M–$3.3M a year (base case).

---

## Risks and limitations

| Risk | What we do about it |
|---|---|
| Public data lacks the real Day-1 diagnosis and social factors (H1 not met) | Pilot connects the live feeds; silent run before go-live |
| Value depends on bed refill and real days saved (H4 unproven) | Measured against control wards before any rollout |
| Alert fatigue (≈2 in 3 flags are false alarms) | 30% cap, reasons on screen, "Not relevant" button, cheap false alarms |
| Day-1 diagnosis changes later (15–20%, assumption) | Re-score on Day 3 |
| Medicaid patients caught less (24% vs 46% for Medicare, live model) | Emergency diagnosis connected first; gate check; monthly fairness check |
| Automation bias | Training: the list prioritises, the case manager decides |
| The KPI ruler can't see when a patient was medically ready to leave | Use days saved vs control wards, not the KPI alone, to judge the pilot |

---

## Annex · Key numbers

| Number | Meaning | Source |
|---|---|---|
| 17 / 4 / 13 | Hospitals in the system / hubs / community hospitals | WP1 |
| 99,880 / 94,132 | 2023 adult medical-surgical stays / KPI-eligible stays | WP1 |
| 192.8 | 2023 KPI baseline (excess days per 100 stays) | WP1 |
| 176.9 | WP1 target KPI (if 65% caught) | WP1 / WP3 |
| 79,700 days = 218 beds | Addressable gap per year | WP1 |
| 28,240 flags/yr (≈77–82 a day) | Top 30% of KPI-eligible / of all arrivals | WP1 / WP3 |
| $200 / $375 / $2,359 / $1,554 | Cost per flag / cash per saved day / capacity per refilled day / cost of a missed stay | WP1 / WP3 |
| 0.601–0.641 | Test AUC, Day-1 model – with diagnosis | WP3 |
| 38.8%–42.8% | Prolonged stays caught, one list for 17 hospitals | WP3 |
| 36.8%–41.2% | Prolonged stays caught, one list per hospital | FINAL |
| +$7.49M–$9.04M | Total value, base case, one list per hospital | FINAL |
| 31.5%–34.8% | Flags that are right | WP3 |
| 183.3–182.3 | KPI with the model (base case) | WP3 |
| +$3.12M–$4.57M | Model lift over random flagging, per year | WP3 |
| +$8.17M–$9.62M | Total programme value, base case | WP3 |
| −$2.31M to +$25.95M | Full range across scenarios | WP3 |
| 60–66% / 47–55% | Share of the WP1 KPI goal / of the WP1 value reached | WP1 / WP3 |
| 24% vs 46% | Medicaid vs Medicare prolonged stays caught (live Day-1 model) | FINAL |
| ~$100/month (~$1,200/yr) | Cloud cost (estimate) | FINAL §2.5 |

**Code:** `WP1/download_sparcs.py` (data), `WP3/train_and_evaluate_wp3.py` (model and all metrics), `FINAL/day1_model_explainability.py` (explanations and fairness for the live Day-1 model), `FINAL/memo_checks.py` (rule, list per hospital, fairness), `FINAL/pilot_power_check.py` (pilot length), `FINAL/build_memo.py` (memo), `WP4/mockup_screens.py` (prototype). **Data:** NY SPARCS (Health Data NY), de-identified at source: full stays for 2017–2019 and 2023, yearly counts 2016–2021 for the trend.
