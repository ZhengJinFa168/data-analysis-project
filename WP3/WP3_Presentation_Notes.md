# WP3 Presentation Notes & Speaker Guide

These speaker notes accompany the 10-slide executive deck (`WP3 – Data Science Modeling.pptx`) presented to the Hospital Chief Operating Officer / VP of Care Management. Every number is synchronized with `WP3/results/wp3_metrics.json`.

---

## Slide 1 — Executive Summary: What WP3 Built and Our Recommendation
**Talking Points (~60 seconds):**
- In WP1 we found `$17.5M/year` in avoidable excess-stay cost across the 11 Finger Lakes hospitals, concentrated around post-acute discharge delays, and in WP2 we designed the two-speed data architecture to feed a daily 07:00 AM discharge-planning worklist.
- In WP3 we built and audited the ranking model behind that worklist. Because public SPARCS does not record true Day-1 Emergency Department text, we report an interval rather than a single optimistic score: **`0.601` AUC** (`38.8%` recall @ 30%) using strict Day-1 admission fields only (Lower Bound) up to **`0.641` AUC** (`42.8%` recall @ 30%) when adding discharge-coded APR-DRG and severity as an upper-bound proxy.
- On the financial side, flagging 30% of stays randomly already yields `+$5.05M/year` under WP1's Base Case assumptions (`1.0` day saved, `50%` bed backfill). The model's **incremental net lift over random** is **`+$3.12M to +$4.57M/year`** (for **`+$8.17M to +$9.62M/year`** total program net). Across the 4 economic scenarios, total net ranges from **`-$2.31M` (Cash-Only) to `+$25.95M` (Optimistic)**.
- **Bottom line:** The WP1 Year-1 target (`>=65%` recall @ 30%) is **not met** (`38.8%–42.8%` on KPI stays, `38.3%–42.3%` under live Day-1 dilution). Our recommendation is **`IMPROVE`**: do not deploy region-wide yet; launch a **90-day 4-hospital Rochester hub pilot** (`76.2%` of stays, `89.3%` of excess days) using live Day-1 ED text, `lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby`.

---

## Slide 2 — Problem Framing & Leakage-Safe Data Splits
**Talking Points (~50 seconds):**
- We keep the **2017 NY Statewide Frozen Ruler** (`1,020` DRG x Severity cells) completely frozen from WP1 so `prolonged` (LOS above the 2017 P75 benchmark) never drifts over time.
- Model family selection happened strictly chronologically: train on **2018** (`111,559` adult stays), select the model on **2019 Validation** (`112,135` stays). Before scoring the unseen **2023 Test** set (`99,880` all stays / `94,132` KPI stays), we **refit on combined `2018 + 2019` (`223,694` stays)** so the final weights use all pre-pandemic data. Notice `2020–2022` are excluded due to COVID disruption.
- In 2023, Finger Lakes baseline KPI excess days stand at `192.8 per 100 stays` (`24.4%` prolonged, `181,460` total excess days), up sharply from `116.2` in 2019.
- **Boundary limitation:** Public SPARCS lacks true Day-1 ED free-text notes, `lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby`, while `apr_drg_code` and `apr_severity_of_illness_code` are coded at discharge. That is why we run both a strict Day-1 Lower Bound (8 fields) and a Discharge-DRG Upper Bound (13 fields).

---

## Slide 3 — Data Understanding & Target Formulation
**Talking Points (~55 seconds):**
- Four clinical and operational patterns remain stable from `2018–2019` to `2023`:
  1. **Age shift (`44.5% -> 46.7%` aged `70+`):** `27.4%` prolonged rate for `70+` vs `18.5%` under `50`.
  2. **Unplanned acute arrivals (`81.4% -> 86.1%`, `80.4%` ED):** `25.8%` prolonged for unplanned vs `15.4%` elective.
  3. **Payer mix (`63.5%` Medicare, `16.4%` Medicaid):** `92.3%` of `70+` stays are on Medicare (`25.7%` prolonged vs `19.2%` commercial), and `50.0%` of under-`50` stays are on Medicaid.
  4. **Hub concentration (`76.2%` of stays in the 4 Rochester hubs):** `26.3%` prolonged at hubs vs `18.2%` at community sites (`0.9% -> 1.1%` missing ZIP handled via an explicit `"Missing"` category).
- **Why Binary Classification (`HistGradientBoostingClassifier`) instead of regression or clustering:** We need a calibrated probability at 07:00 AM (`FCT_DAY1_WORKLIST`) to rank the top 30% (`~82` patients/day) while naturally absorbing heavy right-skewed stays without distorting the cutoff. Post-discharge evaluation closes the loop on `FCT_COMPLETED_STAY`.

---

## Slide 4 — Candidate Model Comparison (2019 Validation -> 2023 Test)
**Talking Points (~60 seconds):**
- On **2019 Validation** (`107,157` KPI stays, trained on 2018), `HistGradientBoosting` wins cleanly (`0.680` AUC, `48.9%` recall @ 30%, `29.8%` precision in `3.2s`) over `Random Forest` (`0.661` AUC), `Logistic Regression` (`0.649` AUC), `Lower Bound HGB` (`0.616` AUC), and the `Simple Clinical Heuristic` (`0.593` AUC).
- When refit on `2018 + 2019` (`223,694` stays) and evaluated once on unseen **2023 Test** (`94,132` KPI stays), post-COVID shift drops performance into our reported interval:
  - **Lower Bound HGB (8 Day-1 fields, zero diagnosis):** **`0.601` AUC** (`95% CI: 0.597–0.606`), **`38.8%` recall** (`CI: 38.3%–39.3%`), `31.5%` precision, `+2,009` extra true positives over random (`8,892` vs `6,883`).
  - **Upper Bound HGB (13 fields + discharge DRG/Severity proxy):** **`0.641` AUC** (`95% CI: 0.636–0.645`), **`42.8%` recall** (`CI: 42.2%–43.3%`), `34.8%` precision, `+2,941` extra true positives (`9,824` TP).
- Notice two operational takeaways: statistical 95% CIs are tight (`+/-0.005`), and the `0.601–0.641` interval sits well below the `65%` H1 goal because discharge-coded APR severity rises partly from in-hospital complications that are unknown at 07:00 AM on Day 1.

---

## Slide 5 — Decile Lift & H2 Concentration Check
**Talking Points (~50 seconds):**
- Rather than treating the top 30% (`D1–D3`) as a uniform bucket, the decile breakdown shows strong risk concentration at the very top:
  - **Decile 1 (Top 10%):** `43.2%` prolonged rate and **`476.3` excess days per 100 stays** (`55.3%` post-acute transfer rate).
  - **Top 30% Combined (`D1–D3`):** captures `42.8%` of prolonged stays and **`53.2%` of all excess bed-days**, with a **`52.5%` post-acute discharge rate** (`55.3%` -> `51.8%` -> `50.5%`) vs `29.0%` in the bottom 30% (`D8–D10`).
- This confirms **H2 concentration**: social-work flags should be sequenced from Decile 1 downward, prioritizing SNF/rehab screening first.
- Also look at the right-hand columns: total cumulative Base net rises all the way to `+$16.84M/yr` at 100% flagging because WP1's Base assumptions make random screening positive (`+$5.05M` at 30%), while **incremental lift over random peaks around `+$4.57M` (`D3`) to `+$4.70M` (`D4–D7`)** and collapses to `$0` at 100%.

---

## Slide 6 — Business Translation, Error Costs & Live Dilution
**Talking Points (~60 seconds):**
- To answer what each error costs under the **Base Case** (`1.0` day saved when flagged, `50%` bed backfill at `$2,000/day` + `$200` net care-coordinator cost per flag):
  - **False Positive (`18,416` in UB):** wastes `$200` in coordinator screening time.
  - **False Negative (`13,120` in UB):** misses a true prolonged stay, costing `~$1,554` in expected lost bed-backfill/avoidable stay value — a **`7.8x` asymmetry** (`FN / FP`), giving an economic break-even threshold of `p* = 12.9%`.
- **Translating into incremental value vs. random 30% (`+$5.05M` baseline):**
  - Upper Bound earns **`+$4.57M/year` lift** (`+$9.62M` total); Lower Bound earns **`+$3.12M/year` lift** (`+$8.17M` total).
- **Live Day-1 Dilution Check:** In production at 07:00 AM, we flag 30% of **all `99,880` adult admissions** (`29,964` flags/year = `82.1/day`), including `2,029–2,084` stays whose final DRG ends up outside the KPI cell scope. Paying `$200` across all `29,964` flags slightly reduces realized Base lift to **`+$2.98M–$4.40M/year`** (`+$7.68M–$9.11M` total) and KPI recall to `38.3%–42.3%`.

---

## Slide 7 — Explainability: Global Drivers & Local Patient Cases
**Talking Points (~55 seconds):**
- Case managers ask two questions before acting: what drives the score overall, and why did this specific patient land near the top?
- **Global Grouped Permutation Importance (`Upper Bound`):** **`Discharge-Coded DRG & Severity (Proxy)` drives `42.8%`** of AUC drop (`0.0849`), followed by **Arrival Channel (`22.2%`)**, **Hospital Identity (`18.4%`)**, **Age (`9.5%`)**, **Payer (`5.0%`)**, and **ZIP & Sex (`2.1%`)**.
  - Two critical interpretations: first, because `42.8%` comes from post-discharge DRG/Severity (which reflects in-hospital complications), strict Day-1 performance drops to `0.601` AUC until ED triage text is connected. Second, Hospital Identity at `18.4%` is **consistent with H3 (WP1)** — site-level discharge practices matter alongside unmeasured tertiary case complexity at the hubs.
- **Local Shapley Patient Examples (baseline `19.2%`):**
  - *High-Risk (`50.6%`):* Age `70+` ED Medicare patient at Strong Memorial (`DRG 310 Sev 3`), stayed 30 days and discharged to SNF — driven by DRG/Sev (`+13.5 pp`), ED (`+5.8 pp`), Hub (`+3.5 pp`), Medicare (`+2.2 pp`), Age (`+2.0 pp`).
  - *Low-Risk (`2.4%`):* Age `30–49` elective surgical patient at Noyes (`DRG 519 Sev 1`), went home in 1 day — driven down by Elective (`-10.7 pp`) and Age (`-2.2 pp`).

---

## Slide 8 — Descriptive Subgroup Check & Scalability
**Talking Points (~55 seconds):**
- **Descriptive Subgroup Check:** Comparing 2023 actual prolonged burden against top-30% flag rates shows **no descriptive sign of racial under-flagging**:
  - `Black/African American` stays have the highest baseline prolonged rate (`28.0%`, `287.6` excess days/100 stays) and receive the highest flag rate (`35.7%`, `47.2%` recall) vs `White` (`23.8%` -> `28.9%` flag, `41.7%` recall) and `Other Race` (`24.0%` -> `30.9%` flag, `44.7%` recall).
  - By payer, `Medicare` receives `45.3%` recall while `Medicaid` has elevated excess days (`212.1`/100) yet a lower flag rate (`24.6%`, `38.7%` recall) due to younger age (`50.0%` under 50) and unmeasured social housing barriers (`lives_alone_flag`, housing instability). Because public SPARCS lacks causal controls, these are descriptive monitoring checks to re-verify post-deployment.
- **Scalability:** HistGradientBoosting uses histogram binning (`O(n * d)`): Finger Lakes refit (`223,694` rows) takes **`6.60s`**, and daily scoring of `275` admissions runs in **`17.5 ms`**. Scaling 6.6x to **New York Statewide (`1,471,788` train stays)** finishes training in **`96.2s` (`841 MB` peak RAM)** and daily 07:00 AM scoring of `4,030` admissions in **`51.8 ms`**.

---

## Slide 9 — Scenario Uncertainty & Why Dollar Projections Vary
**Talking Points (~55 seconds):**
- Rather than reporting narrow statistical bootstrap dollar intervals that give false precision, we show the full sensitivity matrix across **WP1's 4 operational assumptions**:
  - **Cash-Only (`1.0d` saved, `0%` backfill):** Break-even `p* = 53.3%` -> Total net is negative (`-$1.96M` UB / `-$2.31M` LB), though the model still improves loss by **`+$0.75M to +$1.10M`** vs random (`-$3.07M`).
  - **Conservative (`0.5d`, `25%`):** Break-even `p* = 41.5%` -> Total net `-$0.91M` to `-$1.36M`; model lift **`+$0.97M to +$1.42M`**.
  - **Base Case (`1.0d`, `50%`):** Break-even `p* = 12.9%` -> Total net **`+$8.17M to +$9.62M`**; model lift **`+$3.12M to +$4.57M`** vs random (`+$5.05M`).
  - **Optimistic (`1.5d`, `75%`):** Break-even `p* = 6.2%` -> Total net **`+$22.95M to +$25.95M`**; model lift **`+$6.46M to +$9.46M`**.
- **Takeaway for Finance:** Statistical sampling noise is minor (`+/-0.005` AUC), whereas operational bed backfill (`0%` to `75%`) and actual LOS days saved swing total value from `-$2.31M` to `+$25.95M`. That makes empirical backfill measurement the #1 priority of the pilot.

---

## Slide 10 — Final Recommendation (`IMPROVE`) & 90-Day Pilot Roadmap
**Talking Points (~60 seconds):**
- Our decision is **`IMPROVE`**: do not roll out across all 11 hospitals yet because **WP1 H1 (`>=65%` recall @ 30%) is not met (`38.8%–42.8%`)**, Day-1 social/clinical signals are missing from SPARCS, and financial return depends critically on actual bed backfill (`0%` vs `50%`).
- **Two-track 90-day 4-Hub Pilot (`Strong Memorial`, `Rochester General`, `Highland`, `Unity`):**
  - Together, these 4 sites hold **`76.2%` of regional stays** and **`89.3%` of excess days** (`+$2.06M to +$3.31M` Base lift on top of `+$4.50M` random).
  - **Track 1 — Data & Model Upgrade (Days 1–45):** Ingest live **Day-1 ED triage text**, `lives_alone_flag`, `prior_nursing_home_flag`, and `open_snf_beds_nearby` (`DIM_DRG_RULER` / `FCT_DAY1_WORKLIST`) so we remove discharge-DRG proxy reliance and push recall toward `>=65%`.
  - **Track 2 — Operational Shadow & A/B Trial (Days 46–90):** Run the 07:00 AM worklist capped at `<=30%`, track coordinator actions and SNF placement speed, and measure true bed-backfill (`%`) and LOS days saved (`FCT_COMPLETED_STAY`) before any full 11-hospital deployment.

---

## Decision-Owner Q&A Summary
1. **"Why show an AUC range (`0.601–0.641`) instead of one number?"** Because public SPARCS does not capture Day-1 ED text or living-situation notes, and its DRG/Severity fields are coded at discharge. Reporting both the strict Day-1 Lower Bound (`0.601`) and the Discharge-DRG Upper Bound (`0.641`) prevents overpromising live 07:00 AM accuracy.
2. **"If flagging everyone in Base Case makes `+$16.84M`, why build a model?"** Two reasons: staffing constraints cap case management near `30%` capacity (`~82` flags/day), and total dollar numbers rely on WP1's `50%` backfill assumption. At the `30%` budget cap, the model adds `+$3.12M–$4.57M/year` above random selection, and if backfill is `0%–25%`, only top-decile ranking separates net positive patients from net losses.
3. **"Why `IMPROVE` instead of `DEPLOY` if Base Case lift is positive?"** Because the model catches `38.8%–42.8%` of prolonged stays against WP1's `>=65%` H1 goal, and we have not yet validated Day-1 ED text or real-world backfill rates on live wards. A focused 90-day pilot at the 4 Rochester hubs validates both before scaling.
