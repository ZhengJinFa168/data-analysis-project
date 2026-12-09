# Final Presentation — Speaker Notes

Ten minutes: about 20 seconds for the cover and 70 seconds per slide. The full numbers are in `Final_Technical_Document.md`.

---

## Slide 0 — Cover
**Talking points (~20 s):**
- We are Team E. Our client is Finger Lakes Health System: 17 hospitals around Rochester, New York.
- In one sentence: we predict on the day of admission which patients will stay too long, so case managers can start planning their discharge on Day 1.

---

## Slide 1 — Business case
**Talking points (~75 s):**
- US hospitals are paid per admission, not per day. Every extra day costs money, earns nothing and blocks a bed.
- Our KPI is excess bed-days per 100 admissions: days beyond the typical stay for the same diagnosis and severity in New York in 2017. The ruler is frozen.
- In 2023 the baseline is 192.8, up 78% since 2017, the highest region in the state. The avoidable gap is about 218 beds every day.
- Three quarters of excess days belong to patients who need a nursing home, rehab or home care, so the fix is to start arranging that care earlier.
- Decision: at 07:00, flag the top 30% of new admissions. The owners are the Director of Patient Flow and the Head of Case Management.

---

## Slide 2 — Data engineering
**Talking points (~75 s):**
- The public data we used is written after discharge, so it cannot run a morning list. We designed two speeds.
- Fast path: live admission, emergency and nursing-note data are cut off at 06:00, scored at 06:30 and shown at 07:00.
- Slow path: the final coded stay arrives after discharge and feeds the monthly KPI and the yearly retraining.
- Three choices we defend:
  - One morning batch, because case managers plan at shift start and alerts cause fatigue.
  - A hybrid design: names and note text never leave the hospital; the cloud only sees hashed IDs.
  - A strict no-leakage rule: the Day-1 table can hold nothing recorded after 06:00, checked by 4 automatic tests every morning.

---

## Slide 3 — Model
**Talking points (~70 s):**
- Target: will this stay be longer than the typical stay for its diagnosis and severity? Yes for 24% of stays.
- We split by year, never shuffled: train on 2018, choose on 2019, refit on both, and test once on 2023.
- Key feature decision: public diagnosis and severity are coded after discharge, so they flatter the model. We therefore report two bounds:
  - Day-1 only (8 admission fields);
  - with diagnosis (13 fields), standing in for the working diagnosis the live system will have.
- We benchmarked 5 candidates. Gradient boosting won with 0.68 AUC and 49% caught. It ranks patients, handles hospital and diagnosis codes natively, and trains in seconds.

---

## Slide 4 — Results vs baselines
**Talking points (~70 s):**
- On 94,000 unseen 2023 stays, the model catches 39 to 43% of prolonged stays in the top 30%. A random list catches 30%; our WP1 goal was 65%.
- So hypothesis H1 is not met. Public data lacks the real Day-1 diagnosis, the social factors and the nursing-home beds.
- Still, the list holds about half of all excess bed-days.
- More than half of flagged patients need care after discharge, which is exactly who case managers can help.
- Statistical noise is tiny: plus or minus 0.005 AUC. The real uncertainty is economic, which is the next slide.

---

## Slide 5 — Value, errors and uncertainty
**Talking points (~75 s):**
- The errors are not equal:
  - A false alarm costs about $200 of review time and does no harm.
  - A missed prolonged stay costs about $1,554, 7.8 times more.
  - So we accept about two false alarms per right flag.
- In the base case (1 day saved, half the freed beds refilled), the programme is worth $8.2 to $9.6M a year. $3.1 to $4.6M of that comes from the model's ranking over a random list.
- The range is wide: minus $2.3M if freed beds stay empty, up to $26M in the optimistic case.
- Bed refill drives the value far more than model accuracy. That is what the pilot must measure.

---

## Slide 6 — What drives the predictions
**Talking points (~65 s):**
- Overall, the risk is driven by diagnosis and severity, then by how the patient arrives (emergency vs planned), then by which hospital.
- The hospital effect is consistent with hypothesis H3: part of the delay is process, not patients.
- Every flag is explained on screen. This real 2023 patient starts at the 19% average, and the factors add up exactly to 51%. In reality they stayed 30 days against a typical 11, then went to a nursing home.
- Fairness check: Medicaid patients have the most excess days but are caught less, because half of them are under 50. We monitor this monthly and add nursing-home beds by insurance accepted.

---

## Slide 7 — Exploitation: consumption and adoption
**Talking points (~75 s):**
- At 07:00 the case manager opens a worklist inside the hospital record system they already use.
- It shows the ranked patients with risk, reasons and a suggested action. They claim a patient and the click flows back, so we measure adoption.
- The model ranks; the case manager decides.
- Adoption is a 90-day pilot in the 4 Rochester hubs:
  - 45 days connecting the live data and running silently;
  - 45 days live on intervention wards against matched control wards.
- We scale only if all five gate checks pass. Otherwise we improve or stop.

---

## Slide 8 — Impact and recommendation
**Talking points (~70 s):**
- On the WP1 KPI: from 192.8 to about 183. Random flagging gets 185.5; the WP1 target was 176.9.
- Recommendation: IMPROVE. The signal and the value are real, but H1 is not met and the days saved are still unproven, so we run the pilot before scaling.
- Limitations:
  - Public data lacks the Day-1 inputs.
  - Value depends on bed refill.
  - The KPI cannot see when a patient was medically ready to leave, so the pilot judges success on days saved against control wards.
- Thank you. We are happy to take questions.
