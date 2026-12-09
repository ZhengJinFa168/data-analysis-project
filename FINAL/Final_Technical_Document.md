# Day-1 Discharge Planning — Final Technical Document

**Team E · Jin fa Zheng & Andrea Brugnera** · Data Analysis (UPM)
**Health system:** Finger Lakes Health System (17 hospitals around Rochester, NY)
**Decision owners:** Director of Patient Flow and Head of Case Management

This document joins WP1–WP4 into one story. Detailed versions: `WP1/WP1_Executive_EDA_and_Business_Case.ipynb`, `WP2/WP2_Master_Technical_Document.md`, `WP3/WP3_Master_Technical_Document.md`, `WP4/WP4_Technical_Document.md`. All model numbers come from `WP3/results/wp3_metrics.json`.

---

## Executive summary

**Problem.** US hospitals are paid a fixed amount per admission, not per day. Every day a patient stays beyond the normal length for their condition costs money, earns nothing and blocks a bed. In 2023 Finger Lakes had **181,460 excess bed-days**: **192.8 per 100 admissions**, the highest of the 8 New York regions and **+78%** since 2017.

**Why.** Three quarters of excess days (**74.8%**) belong to patients who leave for a nursing home, rehab, home care or hospice. These are only 41% of patients. The pattern fits post-hospital care being arranged too late.

**Decision.** Every morning at **07:00**, flag the **30% of new admissions** most likely to overstay, so case managers start discharge planning on **Day 1**.

**What we built.**
- **WP2:** a data platform that brings live admission data in by 06:00, keeps patient identities inside the hospital and writes the risk list into the hospital record system.
- **WP3:** a gradient-boosting model, tested on 94,132 unseen 2023 stays.

**What we found.**
- The model catches **39–43% of prolonged stays** in the top 30% (random flagging catches 30%).
- That is below our **65%** goal (hypothesis H1 is not met), because public data lacks the real Day-1 diagnosis and social factors.
- The KPI would drop from **192.8 to 183.3–182.3** (WP1 target: 176.9).

**What it is worth.** In the base case (1 day saved per caught stay, half of freed beds refilled):
- the programme returns **+$8.2M–$9.6M a year**;
- of that, **+$3.1M–$4.6M** comes from the model's ranking over random flagging.

The value depends mostly on whether freed beds are refilled: **−$2.3M** if they stay empty, **+$26M** in the optimistic case.

**Recommendation: IMPROVE.** Run a **90-day pilot in the 4 Rochester hub hospitals** (76% of stays, 89% of excess days):
- connect the live Day-1 data;
- measure the real days saved against control wards;
- scale to all 17 hospitals only if a clear go/no-go gate is passed.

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
- **Cost:** $200 per flagged patient (about 3 hours of case-manager time). Flagging 30% = 28,240 patients a year = **$5.65M**.
- **Assuming the flag catches 65% of prolonged stays (H1):**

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

### 2.2 Two speeds
- **Fast path (every morning):** live admission data → scored by 06:30 → on the case manager's screen at 07:00.
- **Slow path (after discharge):** final coded stays → monthly KPI and yearly retraining.

### 2.3 Sources

| Source | Gives us | Speed |
|---|---|---|
| Admission & bed system (ADT) | Patient, age, payer, hospital, ward, times | Real time (HL7 messages) |
| Emergency department system | ED arrival, triage, **Day-1 working diagnosis** | Real time |
| Nursing intake notes | **Lives alone, came from a nursing home** (turned into yes/no flags on-site) | Within hours |
| Coding & billing | Final diagnosis group, severity, costs | Nightly batch, for the KPI only |
| Nursing-home bed feed (Health Data NY) | Open nursing-home beds nearby | Daily at 06:00 |
| Public SPARCS + Census | 2017 ruler, history, area deprivation | Yearly |

### 2.4 Architecture
- **Privacy split (hybrid):**
  - **Names, record numbers and note text never leave the hospital.**
  - A gateway on-site replaces identities with a hashed patient ID.
  - The cloud (AWS, HIPAA-compliant) sees only pseudonymised codes.
  - Names are re-attached on-site when the worklist is shown.
- **Pipeline:** Kafka (serverless) for live messages → Airflow for batches → S3 + Iceberg storage in three layers → dbt checks → scoring → PostgreSQL on-site (worklist) and Redshift in the cloud (KPI dashboard).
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
- **Quality gate before every 06:30 run** (4 dbt checks):
  - unique IDs;
  - no missing key fields (and an alert if a hospital sends zero admissions);
  - valid codes and nothing after 06:00;
  - overnight data has arrived.

### 2.5 Choices defended against alternatives

| We chose | Instead of | Why |
|---|---|---|
| One 07:00 batch | Real-time alerts | Case managers plan at shift start; alerts cause fatigue |
| Hybrid on-site + cloud | All cloud / all on-site | Privacy for identities; cheap, elastic compute for the rest |
| Serverless Kafka | Fixed 3-node cluster | ~15,000 messages a day; a fixed cluster would sit idle |
| Polars on one container (daily) | Always-on Spark | ~275 admissions a day score in seconds; Spark only for multi-year retraining |
| PostgreSQL + Redshift | One database | Fast single-hospital lookups vs large KPI sums |

- **Size and cost:** ~275 adult admissions a day; designed to scale 15× to all of New York.
- **Cloud cost:** about **$600–900 a month (~$10k a year)**, about 0.1% of the base-case value.

### 2.6 Limits
- About 15–20% of Day-1 diagnoses change later. We re-score on Day 3 after a new diagnosis or ICU transfer.
- Notes for patients admitted just before 06:00 may be missing; the model must handle gaps.
- The patient ID only links stays inside the 17 hospitals.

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
  - **Lower bound (Day-1 only, 8 features):** hospital, admission type, ED arrival, payer, age, sex, 3-digit zip, missing-zip flag.
  - **Upper bound (13 features):** adds diagnosis group, clinical area, medical/surgical, severity and the typical stay (P75). These stand in for the Day-1 working diagnosis the live system will have.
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

| Model | AUC | Catches (recall) | Flags that are right (precision) | KPI after | Model lift vs random | Total value (base) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| Do nothing | — | 0% | — | 192.8 | — | $0 |
| Random 30% | 0.500 | 30.0% | 24.4% | 185.5 | $0 | +$5.05M |
| **Lower bound (Day-1 only)** | **0.601** | **38.8%** | **31.5%** | **183.3** | **+$3.12M** | **+$8.17M** |
| **Upper bound (+ diagnosis)** | **0.641** | **42.8%** | **34.8%** | **182.3** | **+$4.57M** | **+$9.62M** |
| WP1 goal (H1) | — | 65.0% | 52.8% | 176.9 | +$12.48M | +$17.53M |

- **Excess days covered:** the flagged 30% hold **45–53% of all excess bed-days**.
- **Why random flagging already pays (+$5.05M):** in the base case break-even needs only 12.9% of flags to be right, and 24.4% of all patients overstay. The model's real contribution is the **lift: +$3.1M–$4.6M**.
- **Retesting on 2023:** random forest ties the gradient-boosting model (both 0.641 AUC). Its lead from 2019 narrowed on post-COVID data.
- **Sampling noise is tiny:** 95% bootstrap range for AUC is 0.597–0.606 (lower bound) and 0.636–0.645 (upper bound).

### 3.5 The cost of errors (upper bound, one year)
- **Counts:** 9,824 caught, 18,416 false alarms, 13,120 missed, 52,772 correctly left off.
- **False alarm ≈ $200** of review time, with no harm to the patient.
- **Missed prolonged stay ≈ $1,554** ($375 cash + half of $2,359 capacity): **7.8× a false alarm.** That is why we accept about 2 false alarms for every right flag.

| Scenario (days saved, beds refilled) | Total value per year |
|---|:---:|
| Cash only (1.0, 0%) | −$2.31M to −$1.96M |
| Conservative (0.5, 25%) | −$1.36M to −$0.91M |
| **Base (1.0, 50%)** | **+$8.17M to +$9.62M** |
| Optimistic (1.5, 75%) | +$22.95M to +$25.95M |

**The biggest uncertainty is economic, not statistical.** Bed refill and real days saved matter far more than model noise.

### 3.6 What drives the predictions
**Share of the model's signal (permutation importance):**

| Driver | Share |
|---|:---:|
| Diagnosis & severity | 42.8% |
| Arrival (ED, emergency vs planned) | 22.2% |
| Hospital | 18.4% |
| Age | 9.5% |
| Insurance | 5.0% |
| Zip & sex | 2.1% |

- **Per patient (exact Shapley values):** each flag shows how much every factor moves the risk from the 19% average.
- **Example:** a 70+ Medicare patient with spinal surgery (severity 3), arrived through the ED at Strong Memorial:
  - risk 51%; diagnosis +13.5 points, ED arrival +5.8 points;
  - real outcome: stayed 30 days vs a typical 11, then went to a nursing home.
- **Fairness check by insurance:** Medicaid patients have the most excess days (212 per 100) but are caught less (38.7% vs 45.3% for Medicare), because half of them are under 50. The nursing-home bed feed (by insurance accepted) targets this; it is checked monthly.

### 3.7 Does it scale?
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
| **07:00** | **Worklist opens inside the hospital record system:** top 30% with reasons and a suggested action | Case managers (~45) |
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
| Connect & retrain | 1–45 | Connect live Day-1 diagnosis, note flags and nursing-home beds; retrain; run **silently** | Data on time ≥ 99% of mornings; AUC ≥ 0.68 |
| Live test | 46–90 | Worklist on intervention wards vs matched control wards | Measured days saved and bed reuse |

**People side:**
- 1-hour training and a 1-page guide for each case manager.
- One champion per hub.
- "Not relevant" reasons reviewed monthly.

**Day-90 go/no-go gate.** Scale to all 17 hospitals only if all of these hold:

| Check | Threshold |
|---|---|
| Flagged patients claimed by 08:00 | ≥ 75% |
| Flags that really overstay | ≥ 42% (today 31.5–34.8%), which means ≈ 52% of prolonged stays caught |
| Days saved per caught stay | ≥ 0.5 |
| Freed beds reused | ≥ 40% |
| No insurance group under-flagged | Checked monthly |

If the gate fails: improve (more data, retrain) or stop. Do not scale.

### 4.4 Monitoring

| What | Indicator | How often |
|---|---|---|
| Data health | Feeds on time; missing notes | Daily |
| Adoption | % claimed by 08:00; % "not relevant" | Weekly |
| Model | Precision, recall, score drift | Monthly |
| Fairness | Flag and catch rate by insurance | Monthly |
| **Outcome** | **Excess bed-days per 100 stays (WP1 KPI)**, days saved, bed reuse | Monthly |

- **Retraining:** yearly, or earlier if drift is detected.
- **The 2017 ruler never changes**, so the KPI stays comparable with the 192.8 baseline.

### 4.5 Impact on the WP1 KPI

| | Prolonged stays caught | KPI (excess days per 100) |
|---|:---:|:---:|
| Baseline 2023 | — | **192.8** |
| Random 30% | 30% | 185.5 |
| **Our model** | **39–43%** | **183.3–182.3** |
| WP1 target | 65% | 176.9 |

*Assumes 1 day saved per caught stay; the pilot measures the real figure.*

- **Pilot hubs alone:** model lift of +$2.1M–$3.3M a year (base case).

---

## Risks and limitations

| Risk | What we do about it |
|---|---|
| Public data lacks the real Day-1 diagnosis and social factors (H1 not met) | Pilot connects the live feeds; silent run before go-live |
| Value depends on bed refill and real days saved (H4 unproven) | Measured against control wards before any rollout |
| Alert fatigue (≈2 in 3 flags are false alarms) | 30% cap, reasons on screen, "Not relevant" button, cheap false alarms |
| Day-1 diagnosis changes later (15–20%) | Re-score on Day 3 |
| Medicaid patients caught less | Nursing-home bed feed by insurance; monthly fairness check |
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
| 0.601–0.641 | Test AUC, lower–upper bound | WP3 |
| 38.8%–42.8% | Prolonged stays caught in the top 30% | WP3 |
| 31.5%–34.8% | Flags that are right | WP3 |
| 183.3–182.3 | KPI with the model (base case) | WP3 |
| +$3.12M–$4.57M | Model lift over random flagging, per year | WP3 |
| +$8.17M–$9.62M | Total programme value, base case | WP3 |
| −$2.31M to +$25.95M | Full range across scenarios | WP3 |
| ~$10k/yr | Cloud cost | WP2 |

**Code:** `WP1/download_sparcs.py` (data), `WP3/train_and_evaluate_wp3.py` (model and all metrics), `WP4/mockup_screens.py` (prototype). **Data:** NY SPARCS (Health Data NY), de-identified at source: full stays for 2017–2019 and 2023, yearly counts 2016–2021 for the trend.
