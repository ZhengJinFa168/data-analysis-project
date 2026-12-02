# WP3 Presentation Notes & Speaker Guide

These speaker notes accompany the 10-slide presentation (`WP3 – Data Science Modeling.pptx`), ordered identically to `WP3_Slide_Outline.md` (`Cover -> 4.1 to 4.9`) and styled to match the WP1 and WP2 decks. Every number is synchronized with `WP3/results/wp3_metrics.json`.

---

## Slide 1 — Cover: A 07:00 AM Alert Only Where It Prevents a Delay
**Talking Points (~45 seconds):**
- Good morning. In WP1 we quantified `$17.5M/year` in avoidable prolonged-stay cost across Finger Lakes (setting our Year-1 `H1` goal at `>=65%` recall within a 30% nurse screening cap), and in WP2 we built the two-speed data architecture to refresh `FCT_DAY1_WORKLIST` every morning by 06:30 AM.
- Today in WP3 we present the predictive model that ranks those overnight admissions before the 07:00 AM huddle.
- Our headline up front: on unseen `2023` stays, the model scores **`0.601–0.641` AUC** (`38.8%–42.8%` recall @ 30%) and adds **`+$3.12M to +$4.57M/year` Base lift** above random selection (`+$5.05M`). Because `H1` (`65%`) is not yet met on public SPARCS data, we recommend **`IMPROVE`** via a focused **90-day pilot on the 4 Rochester hubs**.

---

## Slide 2 — 4.1. Features and Target
**Talking Points (~55 seconds):**
- Every row represents one adult inpatient stay, split strictly at the 06:00 AM admission cutoff so no ward events leak into Day-1 inputs.
- **Target (`prolonged`):** `1` if length of stay exceeds the frozen **2017 NY Statewide P75 benchmark** (`DIM_DRG_RULER`, `1,020` DRG x Severity cells), keeping our yardstick constant across time. Models are refit on `2018+2019` (`223,694` stays) and tested once on unseen `2023` (`99,880` all stays / `94,132` KPI stays, where baseline excess days reached `192.8/100`).
- **Features (`FCT_DAY1_WORKLIST`) & Boundary:** Demographics, arrival channel, payer, and hospital ID (`8` fields) are strictly known on Day 1 (**Lower Bound**). Public SPARCS codes `apr_drg_code` and severity after discharge (**Upper Bound**, `13` fields), while true Day-1 ED triage text, `lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby` are missing from public files and queued for the pilot.

---

## Slide 3 — 4.2. Technique
**Talking Points (~50 seconds):**
- At 06:30 AM, `HistGradientBoostingClassifier` scores `~275` daily admissions in `FCT_DAY1_WORKLIST`, outputs calibrated `P(prolonged)`, and flags the **top 30%** (`~82` alerts/day). After discharge, outcomes close the loop in `FCT_COMPLETED_STAY`.
- Why binary classification instead of regression? Raw excess days have extreme `30–100+` day outliers that pull squared-error regression away from clean ranking near the 30% nurse cap.
- Why not unsupervised clustering? Clustering groups similar diagnoses together without learning which stays exceed the 2017 P75 benchmark.
- We benchmark four supervised approaches — Simple Clinical Heuristic (from WP1 EDA), Logistic Regression, Random Forest, and `HistGradientBoosting` — plus the 8-feature zero-diagnosis Day-1 Lower Bound.

---

## Slide 4 — 4.3. Candidate Models on Validation
**Talking Points (~55 seconds):**
- To choose the model family without touching `2023`, we train on `2018` (`111,559` stays) and compare every candidate at the same **30% nurse cap** on `2019` KPI validation (`107,157` stays).
- **Why chronological holdout instead of k-fold cross-validation:** Random k-fold shuffles years and leaks `2019` patterns into `2018` training; multi-year rolling CV is blocked because `2017` is locked in `DIM_DRG_RULER` and `2020–2022` are excluded for COVID-19 disruption. With `107,157` validation stays, sampling noise is already minimal.
- `HistGradientBoosting` wins cleanly (`0.680` AUC, `48.9%` recall @ 30% in `3.2s`) over Random Forest (`0.661`), Logistic Regression (`0.649`), Lower Bound (`0.616`), and the WP1 Heuristic (`0.593`). Before scoring `2023`, we refit on combined `2018+2019` (`223,694` stays).

---

## Slide 5 — 4.4. Evaluation on Unseen 2023 Stays
**Talking Points (~60 seconds):**
- On unseen `2023` KPI stays (`94,132`), post-COVID shift brings performance into our explicit boundary interval:
  - **Strict Day-1 Lower Bound (8 fields, zero diagnosis):** **`0.601` AUC** (`95% CI: 0.597–0.606`) and **`38.8%` recall** (`CI: 38.3%–39.3%`), adding **`+$3.12M/yr` Base lift** over random (`+$8.17M` total).
  - **Discharge-DRG Upper Bound (13 fields):** **`0.641` AUC** (`95% CI: 0.636–0.645`) and **`42.8%` recall** (`CI: 42.2%–43.3%`), adding **`+$4.57M/yr` Base lift** (`+$9.62M` total).
- **Key takeaway:** WP1's `H1` goal (`>=65%` recall @ 30%) is **not met** (`38.8%–42.8%`, or `38.3%–42.3%` and `+$2.98M–$4.40M` Base lift when diluted across all `99,880` arriving stays). Tight `±0.005` CIs prove this gap comes from missing Day-1 clinical/social features, not small-sample noise.

---

## Slide 6 — 4.5. What an Error Costs
**Talking Points (~55 seconds):**
- In WP1's Base Case (`1.0` day saved, `50%` bed backfill), errors are highly asymmetric:
  - **False Positive (`-$200`, `18,416` UB stays):** an extra Day-1 nurse screening on a patient who leaves on time — zero clinical harm.
  - **False Negative (`-$1,554`, `13,120` UB stays):** missing a true prolonged stay costs **`7.8x` more**, setting the economic break-even risk at `p* = 12.9%`.
- Ranking by decile confirms **WP1 `H2`**: Decile 1 averages **`476.3` excess days/100 stays** (`6.7x` the bottom 30% at `70.9`) and **`55.3%` post-acute transfers** (`52.5%` across top 30% vs. `29.0%` bottom 30%), capturing **`53.2%` of all excess days** within the 30% nurse cap.

---

## Slide 7 — 4.6. Why the Model Picks a Patient
**Talking Points (~60 seconds):**
- **Global drivers (Upper Bound):** `Discharge-Coded DRG & Severity (Proxy)` accounts for **`42.8%`** of AUC drop (showing why ward complications inflate the Upper Bound), followed by **Arrival Channel (`22.2%`)**, **Hospital Identity (`18.4%`)** — **consistent with H3 (WP1)**, reflecting both site discharge workflows and hub referral acuity — plus Age (`9.5%`), Payer (`5.0%`), and ZIP/Sex (`2.1%`).
- **Individual patient Shapley checks (vs. `19.2%` baseline):**
  - *High-risk (`50.6%` -> 30d to SNF):* `70+` ED Medicare patient at Strong Memorial (`DRG 310 Sev 3`), lifted by DRG/Sev (`+13.5 pp`), ED (`+5.8 pp`), ZIP/Sex (`+4.4 pp`), Hub (`+3.5 pp`).
  - *Low-risk (`2.4%` -> 1d home):* `30–49` Elective Private patient at Noyes (`DRG 519 Sev 1`), pulled down by Elective (`-10.7 pp`) and Age (`-2.2 pp`).
- **Descriptive subgroup check:** **No descriptive sign of racial under-flagging** (`Black/African American` stays carry `28.0%` prolonged burden and get `35.7%` flags / `47.2%` recall vs. `White` `41.7%`). `Medicaid` (`212.1`/100 excess, `38.7%` recall) needs Day-1 housing/social flags in the pilot.

---

## Slide 8 — 4.7. Scalability
**Talking Points (~45 seconds):**
- Histogram gradient boosting (`O(n * d)`) keeps training and daily scoring lightweight:
  - **Finger Lakes (`223,694` refit rows):** trains in **`6.60 s`** and scores `275` morning admissions in **`17.5 ms`**.
  - **NY Statewide (`1,471,788` rows):** trains in **`96.2 s`** (`841 MB` peak RAM) and scores `4,030` daily stays in **`51.8 ms`**.
- **Operations:** Batch scoring at `06:30 AM` writes ranked alerts to PostgreSQL (`FCT_DAY1_WORKLIST`) well before the `07:00 AM` huddle across 11 hospitals, with zero need for real-time model servers.

---

## Slide 9 — 4.8. Impact and Uncertainty
**Talking Points (~55 seconds):**
- We do **not** put statistical `95% CI` bars on dollar estimates because sampling noise on `94,132` stays is tiny; the real uncertainty is operational (`0%` to `75%` bed backfill and `0.5d` to `1.5d` saved):
  - **Cash-Only (`0%` backfill):** `-$2.31M` (LB) to `-$1.96M` (UB) total net — yet the model still cuts losses by **`+$0.75M to +$1.10M/yr`** vs. random (`-$3.07M`).
  - **Conservative (`0.5d, 25%`):** `-$1.36M` to `-$0.91M` total (lift **`+$0.97M to +$1.42M`**).
  - **Base Case (`1.0d, 50%`):** **`+$8.17M` to `+$9.62M`** total (**`+$3.12M to +$4.57M/yr` model lift** above `+$5.05M` random).
  - **Optimistic (`1.5d, 75%`):** `+$22.95M` to `+$25.95M` total (lift **`+$6.46M to +$9.46M`**).
- Only live pilot measurement of bed backfill can narrow this `$28M` operational spread.

---

## Slide 10 — 4.9. Recommendation
**Talking Points (~55 seconds):**
- **Recommendation: `IMPROVE`, with a 90-day 4-hub pilot — not full regional deployment yet, and not stop.**
- Why these **4 Rochester hubs** (`Strong Memorial`, `Rochester General`, `Highland`, `Unity`)? They cover **`76.2%` of stays** (`71,754`) and **`89.3%` of regional excess days** (`162,018`), generating `+$2.06M–$3.31M/yr` Base model lift on top of `+$4.50M` random.
- **Days 1–45:** Connect live ED triage notes, `lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby` into `FCT_DAY1_WORKLIST` and retrain without post-discharge proxies.
- **Days 46–90 & Go Gate:** Run the `07:00 AM` <=30% worklist, track nurse claims, and measure actual days saved + bed backfill in `FCT_COMPLETED_STAY`. Scale to all 11 hospitals **only if** recall moves substantially toward `H1` (`65%`) and measured backfill confirms positive net ROI.
