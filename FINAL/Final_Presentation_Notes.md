# Final Presentation — Speaker Notes

Ten minutes: about 20 seconds for the cover and 70 seconds per slide. The full numbers are in `Final_Technical_Document.md`.

The story in one line: WP1 set a goal (catch 65% of long stays, worth $17.5M). WP2 delivers a 07:00 list. WP3 reaches 60–66% of that goal, worth $8.2–9.6M. WP4 is the pilot that adds the missing data to close the gap.

---

## Slide 0 — Cover
**Talking points (~20 s):**
- We are Team E. Our recommendation, in one sentence: every morning at 07:00, flag the 30% of new patients most likely to stay too long, so case managers start planning their discharge on Day 1.
- In the base case that is worth $8.2 to $9.6 million a year. But first we run a 90-day pilot.

---

## Slide 1 — The decision and the money
**Talking points (~75 s):**
- Finger Lakes hospitals are paid per admission. Every extra day earns nothing and blocks a bed.
- Our KPI is excess bed-days per 100 admissions. The 2023 baseline is 192.8: up 78% since 2017, the worst region in New York, about 218 beds blocked every day.
- Three quarters of those days belong to patients waiting for a nursing home, rehab or home care.
- The decision: flag the top 30% at 07:00. The owners are the Director of Patient Flow and the Head of Case Management.
- Closing the loop with WP1:
  - WP1 promised $17.5M if we caught 65% of long stays.
  - Our model gets 60 to 66% of the way to the KPI target, and $8.2 to 9.6M of that value.
  - The rest of the talk explains the gap and how we close it.

---

## Slide 2 — Data pipeline
**Talking points (~70 s):**
- We simplified the WP2 design to match the model.
  - The decision is made once a day.
  - A 06:00 extract already includes the overnight admissions.
  - The model scores all ~275 patients in 18 milliseconds.
  - So there is no Kafka streaming and no separate warehouse: one morning batch.
- Privacy: names and note text stay inside the hospital. The cloud sees only hashed IDs, codes and yes/no flags.
- Four quality checks run before every scoring. The most important one: nothing recorded after 06:00 can enter the model.
- One cost: about $100 a month in cloud, $1,200 a year. The real cost is case-manager time, $5.65 million a year.

---

## Slide 3 — The model that goes live
**Talking points (~70 s):**
- We split by year, never shuffled: train on 2018, choose on 2019, refit on both, test once on 2023.
- Five candidates. Gradient boosting won.
- To be very clear about what goes live:
  - **The Day-1 model**, using only 8 fields known at admission: 0.60 AUC, 38.8% caught.
  - It is upgraded only if the version with the live emergency diagnosis beats it in the pilot's silent run.
- That version's ceiling on public data is 0.64 and 42.8%. We had to use the diagnosis coded at discharge as a stand-in, so 42.8% is a ceiling, not a promise.

---

## Slide 4 — Results and the gap
**Talking points (~70 s):**
- On 94,000 unseen stays the model catches 39 to 43% of long stays in the top 30%, against 30% for a random list. The flagged 30% hold about half of all excess days.
- The goal was 65%, so hypothesis H1 is not met. That gap is our storyline.
- The gap is missing data, not a weak model:
  - the emergency working diagnosis, worth about 4 points even as a stand-in;
  - social factors from nursing notes;
  - open nursing-home beds by insurance;
  - past admissions per patient.
- Statistical noise is tiny. The open question is how much each feed adds, and the pilot measures it.

---

## Slide 5 — Value and uncertainty
**Talking points (~70 s):**
- The errors are not equal:
  - A false alarm costs about $200 of review time.
  - A missed long stay costs about $1,554, almost 8 times more.
  - So we accept about two false alarms per right flag.
- Base case: $8.2 to 9.6M a year, about half of what WP1 promised. $3.1 to 4.6M of that comes from the model's ranking over a random list.
- The range is wide: minus $2.3M if freed beds stay empty, up to $26M in the optimistic case. Bed refill matters more than model accuracy.

---

## Slide 6 — What drives the live model
**Talking points (~70 s):**
- These explanations are for the Day-1 model that goes live, not for the diagnosis version.
- Without a diagnosis, the hospital drives most of the risk (41%), then the arrival route, then insurance and age. The hospital effect supports H3: part of the delay is process, not patients.
- The same real patient as in WP3, a 70+ Medicare emergency admission at Strong Memorial:
  - The live model already puts them in the top 10% at 28% risk.
  - With the emergency diagnosis (spinal surgery), the risk rises to 51%.
  - In reality they stayed 30 days, then went to a nursing home.
- An honest warning: the live model catches only 24% of Medicaid long stays vs 46% for Medicare. The pilot must fix this before any rollout, and the gate checks it.

---

## Slide 7 — Closing the gap: the pilot
**Talking points (~70 s):**
- The pilot turns the gap into a plan. It runs in the 4 Rochester hubs, about 60 flags a day.
- Days 1 to 45: we add each missing feed one at a time, retrain, and score silently. That tells us exactly what each feed adds.
- Days 46 to 90: the best model goes live on intervention wards, compared with matched control wards.
- Day 90: we scale only if every gate check passes, including the silent-run AUC, adoption, precision, days saved, bed reuse and Medicaid catch rate. Otherwise we improve or stop.
- The limit we cannot remove: the value depends on bed refill. That is why success is judged on days saved against control wards.

---

## Slide 8 — Use, success and monitoring
**Talking points (~70 s):**
- At 07:00 the case manager opens the list inside the hospital record they already use. They raise flagged patients at the 07:30 huddle, claim them by 08:00 and start the referral on Day 1. The model ranks; they decide.
- Success is the WP1 KPI: from 192.8 towards 183, on the way to the 176.9 target.
- Monitoring:
  - data health daily;
  - adoption weekly;
  - model quality, fairness by insurance and the KPI against control wards monthly;
  - retraining yearly or on drift, against a ruler that never changes.
- Recommendation: IMPROVE. Run the pilot, then scale only if the gate passes. Thank you.
