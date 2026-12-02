# WP3 Presentation Notes & Speaker Guide

These speaker notes accompany the simplified 10-slide presentation (`WP3 – Data Science Modeling.pptx`). Full technical details and exact tables remain in `WP3_Master_Technical_Document.md`.

---

## Slide 1 — Cover: Predicting prolonged hospital stays at admission
**Talking Points (~45 seconds):**
- Good morning. In WP1 we found `$17.5M/year` in avoidable prolonged-stay bed-days across Finger Lakes and set a goal to catch `65%` of prolonged stays while reviewing only the top `30%` of morning admissions (`~82` patients/day). In WP2 we built the daily data pipeline that prepares that worklist by `07:00 AM`.
- In WP3 we built and tested the risk model that ranks those patients.
- On unseen `2023` data, the model catches `39%–43%` of prolonged stays (`0.60–0.64` AUC) and adds `+$3.1M to +$4.6M/year` over random selection in the base case. Because we are still below our `65%` target on public data, we recommend **`IMPROVE`**: a focused 90-day pilot in the 4 main Rochester hospitals.

---

## Slide 2 — 4.1. Features and Target
**Talking Points (~55 seconds):**
- Our target `prolonged` equals `1` when a hospital stay exceeds the 75th percentile of New York stays in `2017` for the same diagnosis and severity (`1,020` groups kept frozen from WP1 so our benchmark never moves). In `2023`, `24.4%` of stays are prolonged.
- **Main limitation of public SPARCS data:** We do not have Day-1 Emergency notes or social risk factors (living alone, prior nursing home stay, free nursing-home beds nearby). In addition, diagnosis (DRG) and severity in SPARCS are coded at discharge, and severity increases if complications occur during the stay.
- **How we handle it:** Instead of quoting one optimistic score, we always report an interval between a **Lower Bound (`8` true Day-1 admission fields, zero diagnosis)** and an **Upper Bound (`13` fields adding discharge diagnosis and severity as a clinical proxy)**.

---

## Slide 3 — 4.2. Technique
**Talking Points (~50 seconds):**
- We use supervised binary classification (`HistGradientBoostingClassifier`), which gives each patient a probability `P(prolonged)` at `06:30 AM` so nurses can review the highest-risk `30%` (`~82` patients/day) at `07:00 AM`.
- **Why not regression on excess days?** A small number of extreme stays (`30–100+` days) dominate squared-error loss and distort the ranking right around the `30%` staffing cutoff.
- **Why not unsupervised clustering?** Clustering groups similar illnesses together, but does not learn who is at risk of exceeding the `2017` benchmark.
- **Keeping it simple:** We keep a single main model with no complex target encoding because Gradient Boosting handles categorical features and missing ZIP codes (`~1%`) natively.

---

## Slide 4 — 4.3. Candidate Models on Validation
**Talking Points (~50 seconds):**
- We trained four candidate approaches on `2018` and compared them at the exact same `30%` nurse cap on `2019` (`107,000` stays).
- **Why a chronological split instead of k-fold cross-validation?** Random k-fold would mix `2019` into `2018` and leak future patterns into the past; meanwhile `2017` is locked as our benchmark and `2020–2022` are excluded due to COVID-19.
- **Result:** `HistGradientBoosting` wins `2019` validation (`0.68` AUC, catching `48.9%` of prolonged stays in the top `30%`), beating Random Forest (`0.66`) and Logistic Regression (`0.65`). Before testing `2023`, we retrain on `2018 + 2019` combined (`224,000` stays).

---

## Slide 5 — 4.4. Evaluation on Unseen 2023 Stays
**Talking Points (~55 seconds):**
- Tested once on unseen `2023` stays (`94,000` stays), our model reaches **`0.60` AUC (`38.8%` caught)** on strict Day-1 data and **`0.64` AUC (`42.8%` caught)** with the diagnosis proxy.
- Both beat random `30%` selection, but **fall short of WP1's `65%` goal**. Because our test sample has `94,000` stays, statistical noise is tiny — the gap is caused by missing Day-1 Emergency and social notes.
- Financially, under WP1's base case, picking `30%` at random already returns `+$5.1M/year`; our model adds **`+$3.1M to +$4.6M/year` in extra value** on top (`+$8.2M–$9.6M` total; or `+$3.0M–$4.4M` lift when diluted across all arriving admissions).

---

## Slide 6 — 4.5. What an Error Costs
**Talking Points (~55 seconds):**
- Under WP1's base case (`1` day saved, `50%` of freed beds reused), the two errors have very different costs:
  - **False alarm (`-$200`):** a nurse screens a patient on Day 1 who leaves on time anyway — low cost and zero harm.
  - **Missed prolonged stay (`-$1,554`):** we lose the opportunity to free up an avoidable bed-day — **nearly `8` times costlier** than a false alarm.
- Looking across predicted risk groups on the right: the **top 10% highest-risk group** averages **`476` excess bed-days per 100 patients** vs. just **`71`** in the lowest-risk 30%. Overall, the **top 30% worklist captures `53%` of all excess bed-days**, and **`53%`** of those flagged patients require a nursing home or rehab after discharge.

---

## Slide 7 — 4.6. What Drives Each Prediction
**Talking Points (~55 seconds):**
- **Global drivers:** In the Upper Bound, **diagnosis and severity** drive `43%` of importance — which is also our biggest warning sign, since severity rises with in-hospital complications after Day 1. **Arrival channel** (Emergency vs. planned) accounts for `22%`, and **hospital identity** accounts for `18%` (consistent with WP1 `H3`: reflecting both slower discharge processes and complex cases at major hubs).
- **Single-patient examples:** An older Emergency patient on Medicare at Strong Memorial scored `51%` risk (stayed `30` days, discharged to a nursing home), whereas a planned surgical patient aged `30–49` scored `2%` (went home in `1` day).
- **Subgroup check:** Descriptive checks show **no sign of racial under-flagging** — Black patients have a higher prolonged-stay rate (`28%`) and are flagged more often (`36%`, catching `47%` of prolonged stays vs. `42%` for White patients). Medicaid patients are flagged less often (`25%`) because public data misses housing instability.

---

## Slide 8 — 4.7. Scalability
**Talking Points (~45 seconds):**
- Training on `224,000` Finger Lakes stays takes **under `7` seconds**, and scoring `~275` morning admissions takes **under `0.02` seconds** (`17.5 ms`).
- Even if scaled across **all `1.5 million` stays in New York State**, training finishes in **`~1.5` minutes** (`96s`) and morning scoring takes **`0.05` seconds** (`52 ms`).
- Because case managers only need one morning list at `07:00 AM`, everything runs as a lightweight daily batch with no expensive `24/7` servers.

---

## Slide 9 — 4.8. Impact and Uncertainty
**Talking Points (~50 seconds):**
- Across WP1's four operational scenarios, total program value ranges from **`-$2.3M/year`** (if freed beds stay completely empty) up to **`+$26.0M/year`** (optimistic `75%` bed reuse), with **`+$8.2M–$9.6M`** in the base case (`+$3.1M–$4.6M` added by the model above random).
- Notice two key points: first, the `$28M` spread comes from **operational bed reuse**, not statistical uncertainty. Second, **the model beats random selection in every single scenario** — even if empty beds cause an overall loss, ranking saves roughly `$1M/year` compared to random screening.
- Only a live pilot can measure real bed reuse in our wards.

---

## Slide 10 — 4.9. Recommendation
**Talking Points (~55 seconds):**
- Our recommendation is **`IMPROVE` via a 90-day pilot in the 4 main Rochester hospitals** (`Strong Memorial`, `Rochester General`, `Highland`, `Unity`) — not a full 11-hospital rollout yet, and not stop.
- Those 4 hubs handle **`76%` of regional patients** and **`89%` of all excess bed-days**, so we test where almost the entire problem sits.
- **Days 1–45:** Connect live Day-1 Emergency notes, living-alone status, prior nursing-home stays, and open nursing-home beds nearby, retraining without post-discharge proxies.
- **Days 46–90:** Run the `07:00 AM` top-30% list live on the wards and measure real days saved and bed reuse. Expand to all 11 hospitals **only if** recall moves toward `65%` and net savings are confirmed.
