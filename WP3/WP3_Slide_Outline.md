# WP3 — Slide-by-Slide Presentation Outline (Ordered by Template Flow)

> **Note:** Follows the 10-slide presentation order (`Cover -> 4.1 to 4.9`) using only our **Finger Lakes Hospital Prolonged-Stay WP3** data, models, and verified metrics (`WP3/results/wp3_metrics.json`). Plain, clear university-student English ready to turn into slides.

---

## Slide 1 — Cover Slide

**Title:** A 07:00 AM Alert Only Where It Prevents a Delay  
**Subtitle:** The prolonged-stay triage model behind the morning worklist · Hospital COO & VP of Care Management  
**Header Info:** Universidad Politécnica de Madrid · Data Analysis · WP3  
**Authors:** `[Your Team Names]`

---

## Slide 2 — `4.1. Features and Target` (`CRISP-DM · Data preparation`)

**Header:** `4.1. Features and Target`  

**Visual Timeline (Top Diagram):**
- `[At Admission (07:00 AM) -> Day-1 Features]` | *(admission cutoff — no ward/future info leaks in)* | `[Stay Outcome -> Target: LOS > 2017 P75]`
- Note below timeline: Built on **`2018+2019` (`223,694` stays)**, tested once on unseen **`2023` (`99,880` all stays / `94,132` KPI stays)**.

**Left Box — Target (`prolonged`):**
- Binary (`1` or `0`): whether a patient's stay exceeds the **frozen 2017 NY P75 benchmark** (`DIM_DRG_RULER`, `1,020` cells).
- One row = one adult inpatient admission across 11 Finger Lakes hospitals.

**Right Table — Features (`FCT_DAY1_WORKLIST`):**

| Group | Features Used in This Dataset | Data Availability Note |
| :--- | :--- | :--- |
| **Demographics** | age group, sex, 3-digit ZIP (`"Missing"` bin for `1.1%`) | Known at admission |
| **Arrival** | admission type (Emergency/Urgent/Elective), ED indicator | Known at admission |
| **Payer & Site** | primary insurance (`Medicare`/`Medicaid`/etc.), hospital ID | Known at admission |
| **Clinical Proxy** | `apr_drg_code`, `apr_severity_of_illness_code` | **Coded at discharge** in SPARCS (Upper Bound only) |
| **Missing Day-1 Gap** | ED triage notes, `lives_alone_flag`, `prior_nursing_home_flag`, `open_snf_beds_nearby` | Not in SPARCS; queued for 90-day pilot |

---

## Slide 3 — `4.2. Technique` (`CRISP-DM · Modeling`)

**Header:** `4.2. Technique: Binary Risk Ranking (`HistGradientBoosting`)`  

**Visual Pipeline (Top Diagram):**
- `[Admission Feed (06:30 AM, FCT_DAY1_WORKLIST)]` -> `[HistGradientBoostingClassifier]` -> `[P(prolonged) Risk Score]` -> `[Top 30% Worklist (~82 stays/day)]`
- *(Feedback loop after discharge updates `FCT_COMPLETED_STAY`)*

**Key Bullets (3 short points):**
- **Not regression on raw excess days:** A few `30–100+` day stays skew regression errors and hurt ranking right around the 30% nurse capacity cutoff.
- **Not unsupervised clustering:** Clustering groups similar diagnoses together instead of sorting who is likely to stay past the 2017 P75 benchmark.
- **Four candidates compared:** Simple Clinical Heuristic (from WP1 EDA), Logistic Regression, Random Forest, and `HistGradientBoosting` (plus a **Strict Day-1 Lower Bound** with 8 admission features and zero discharge diagnosis).

---

## Slide 4 — `4.3. Candidate Models on Validation` (`CRISP-DM · Modeling`)

**Header:** `4.3. Candidate Models on Validation`  

**Visual (`figures/chart1_model_comparison.png` left panel / Bar chart of 2019 Val AUC & Recall @ 30%):**
- Comparing all models at the exact same **top 30% daily capacity cap** on `2019` Validation (`107,157` KPI stays, trained on `2018`):
  - **Random 30%:** `0.500` AUC (`30.0%` recall)
  - **Simple Clinical Heuristic:** `0.593` AUC (`38.7%` recall)
  - **Lower Bound HGB (8 Day-1 fields):** `0.616` AUC (`41.4%` recall)
  - **Logistic Regression:** `0.649` AUC (`46.1%` recall)
  - **Random Forest:** `0.661` AUC (`46.6%` recall)
  - **`HistGradientBoosting` (Winner):** **`0.680` AUC (`48.9%` recall)**

**Key Bullets (3 short points):**
- **Chronological holdout instead of k-fold CV:** Standard k-fold shuffles years and leaks `2019` into `2018`; `2017` is locked in the ruler and `2020–2022` are excluded for COVID-19, leaving `2018 -> 2019` (`107,157` KPI stays) with low sampling noise.
- **`HistGradientBoosting` wins 2019 Validation (`0.680` AUC):** Handles interactions (Age × ED × Hospital) and missing ZIPs natively in `3.2s`.
- **Pre-test refit:** Before testing `2023`, we re-train the locked models on **`2018 + 2019` combined (`223,694` stays)** so we use all clean pre-COVID data.

---

## Slide 5 — `4.4. Evaluation on Stays It Never Saw` (`CRISP-DM · Evaluation`)

**Header:** `4.4. Evaluation on Unseen 2023 Stays`  

**Visual (`figures/chart1_model_comparison.png` / Bar comparison vs. Random 30% & H1 Goal) + Compact Table (`n = 94,132` KPI stays):**

| Metric on Unseen 2023 Test | Random 30% | Lower Bound (Strict Day-1, 8 feats) | Upper Bound (+ Discharge DRG/Sev, 13 feats) | WP1 Year-1 Goal (`H1`) |
| :--- | :---: | :---: | :---: | :---: |
| **ROC-AUC** (`95% CI`) | `0.500` | **`0.601`** (`0.597–0.606`) | **`0.641`** (`0.636–0.645`) | — |
| **Recall @ Top 30%** (`95% CI`) | `30.0%` | **`38.8%`** (`38.3%–39.3%`) | **`42.8%`** (`42.2%–43.3%`) | **`65.0%` (Not Met)** |
| **Base Lift vs. Random / Yr** | `$0.00M` | **`+$3.12M`** (`+$8.17M` tot) | **`+$4.57M`** (`+$9.62M` tot) | — |

**Key Bullets (3 short points):**
- **Explicit boundary interval (`0.601–0.641` AUC):** Because SPARCS DRG and severity are coded after discharge, true Day-1 live performance sits inside this interval rather than at a single optimistic number.
- **WP1 `H1` (`>=65%` recall) is NOT MET:** Even the Upper Bound catches `42.8%` (`38.3%–42.3%` under live Day-1 dilution across all `99,880` admissions, yielding `+$2.98M–$4.40M/yr` Base lift).
- **Post-COVID baseline shift:** Unseen `2023` burden jumped to `192.8` excess days/100 stays (`116.2` in 2019); top-30% flagging trims this to `183.3–182.3` (`-9.4 to -10.4`).

---

## Slide 6 — `4.5. What an Error Costs` (`CRISP-DM · Evaluation`)

**Header:** `4.5. What an Error Costs`  

**Left Side — Two Error Cost Cards (Base Case: `1.0d` saved, `50%` bed backfill):**
- **False Positive · we flag a stay that leaves on time (`18,416` stays in UB):**
  - **`-$200`** per stay (wasted Day-1 nurse screening time; zero patient harm).
- **False Negative · we miss a prolonged stay (`13,120` stays in UB):**
  - **`-$1,554`** per stay (missed chance to recover an avoidable bed-day).

**Right Side — Risk Concentration Chart (`figures/chart2_lift_and_calibration.png` / Decile breakdown):**
- **D1 (Top 10%):** `43.2%` prolonged, **`476.3`** excess days/100 stays, **`55.3%`** post-acute transfers (`SNF`/rehab).
- **D2–D3 (`10–30%`):** `31.8%` / `29.4%` prolonged, `302.2` / `247.6` excess/100, `51.8%` / `50.5%` post-acute.
- **D8–D10 (Bottom 30%):** `13.7%` prolonged, `70.9` excess/100, `29.0%` post-acute.
- **Bottom Callout:** Missing a long stay costs **`7.8×`** a false alarm (break-even `p* = 12.9%`). Top 30% captures **`53.2%`** of excess days and confirms **`H2`** (`52.5%` post-acute rate vs. `29.0%` bottom 30%).

---

## Slide 7 — `4.6. Why the Model Picks a Patient` (`CRISP-DM · Evaluation`)

**Header:** `4.6. Why the Model Picks a Patient`  

**Visual (`figures/chart4_explainability.png` — Global Importance + Local Patient Examples):**
- **Global Drivers (Upper Bound Permutation Share):**
  - **Discharge-Coded DRG & Severity (Proxy): `42.8%`** — reflects post-discharge coding and ward complications (main reason live Day-1 falls back toward `0.601`).
  - **Arrival Channel (`22.2%`)** & **Hospital Identity (`18.4%`)** — ED arrival raises risk; site effect is **consistent with WP1 H3** (local discharge workflows + hub referral complexity).
  - **Age (`9.5%`), Payer (`5.0%`), 3-Digit ZIP & Sex (`2.1%`).**

**Key Bullets (3 short points):**
- **High-Risk Patient (`50.6%` risk -> stayed `30` days, discharged to SNF):** `70+`, ED, Medicare at Strong Memorial (`DRG 310, Sev 3`) — pushed up by DRG/Sev (`+13.5 pp`), ED (`+5.8 pp`), ZIP/Sex (`+4.4 pp`), Hub (`+3.5 pp`), Medicare (`+2.2 pp`), Age (`+2.0 pp`).
- **Low-Risk Patient (`2.4%` risk -> stayed `1` day, home):** `30–49`, Elective, Private payer at Noyes (`DRG 519, Sev 1`) — pulled down by Elective (`-10.7 pp`), Age (`-2.2 pp`), DRG/Sev (`-1.4 pp`), Site (`-1.3 pp`).
- **Subgroup Monitoring (Descriptive Check):** **No descriptive sign of racial under-flagging** (`Black/African American`: `28.0%` base burden receives `35.7%` flag rate and `47.2%` recall vs. `White` `41.7%`). `Medicaid` (`38.7%` recall) shows a gap because SPARCS lacks housing/social flags.

---

## Slide 8 — `4.7. Scalability` (`CRISP-DM · Deployment`)

**Header:** `4.7. Scalability`  

**Top 3 Headline Numbers:**
- **`6.60 s`** — to refit on `223,694` Finger Lakes stays
- **`17.5 ms`** — to score `275` daily regional admissions
- **`96.2 s / 51.8 ms`** — to train (`1.47M` stays, `841 MB` RAM) and score (`4,030` daily stays) across all NY State

**3 Bottom Cards:**
- **Training:** Re-trained periodically inside the scheduled batch pipeline (`O(n * d)` histogram binning). Adding hospitals or years only adds rows — same model code.
- **Scoring:** Runs every morning at `06:30 AM` on `FCT_DAY1_WORKLIST`; writes the top-30% ranked list (`~82` alerts/day) before `07:00 AM` and audits results after discharge on `FCT_COMPLETED_STAY`.
- **Users:** Care-management teams across `11` hospitals (starting with `4` hubs). Batch once per day — zero real-time serving bottleneck.

---

## Slide 9 — `4.8. Impact and Uncertainty` (`CRISP-DM · Evaluation`)

**Header:** `4.8. Impact and Uncertainty`  

**Top Visual (Horizontal Value Range Across WP1's 4 Operational Scenarios):**
- Range: **`-$2.31M`** *(Cash-Only, `0%` backfill)* <--- **`+$8.17M to +$9.62M`** *(Base Case, `50%` backfill)* ---> **`+$25.95M`** *(Optimistic, `75%` backfill)*
- Reference marker: Random 30% flagging in Base Case already equals **`+$5.05M/yr`** -> Model adds **`+$3.12M to +$4.57M/yr`** lift.

**3 Bottom Cards:**
- **Why the range is wide (`-$2.31M to +$25.95M`):** Not statistical noise (`95% CI` is `±0.005` AUC, and we keep CIs off dollar numbers). The `$28M` spread comes from operational unknowns: whether freed beds stay empty (`0%` backfill) or get refilled (`50%–75%`).
- **Lift stays positive in all 4 scenarios:** Even when `Cash-Only` (`0%` backfill) loses `-$1.96M to -$2.31M` overall, predictive targeting cuts losses by **`+$0.75M–$1.10M/yr`** vs. random (`-$3.07M`).
- **How to narrow the range:** A live **90-day pilot** tracking real length-of-stay saved and actual bed backfill rates side-by-side in the wards.

---

## Slide 10 — `4.9. Recommendation` (`CRISP-DM · Deployment`)

**Header:** `4.9. Recommendation`  

**Top Decision Banner:**
- **Recommendation: `IMPROVE`, with a 90-day 4-hub pilot · not full rollout yet, not stop**
- WP1 **`H1` (`65%` recall)** is not met (`38.8%–42.8%`), Day-1 ED/social features are missing from SPARCS, and bed backfill (`0%` vs `50%`) decides ROI.

**Middle Scope Bar (`figures/chart6_uncertainty_and_roadmap.png`):**
- **`[4 Rochester Hubs: 76.2% of stays · 89.3% of excess days]`** (`Strong Memorial`, `Rochester General`, `Highland`, `Unity` · `+$2.06M–$3.31M` Base lift above `+$4.50M` random) | `[Remaining 7 Community Sites: 23.8% stays · 10.7% excess days]`

**Bottom Roadmap Bullets:**
- **Days 1–45 (Improve data & retrain):** Connect live **ED triage notes**, `lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby` into `FCT_DAY1_WORKLIST`, removing post-discharge proxies.
- **Days 46–90 (Live pilot & Go gate):** Run the `07:00 AM` <=30% worklist on the 4 hubs, log care-manager actions, and measure real days saved + bed backfill on `FCT_COMPLETED_STAY`. Roll out to all 11 hospitals **only if** recall moves toward `H1` and empirical backfill confirms net positive ROI.
