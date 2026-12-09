# WP4 · Exploitation — From Risk Score to Day-1 Discharge Planning

**Team E · Jin fa Zheng & Andrea Brugnera** · Finger Lakes Health System (17 hospitals, Rochester, NY)
**Decision owners:** Director of Patient Flow and Head of Case Management
**Users:** hospital case managers (≈45 across the system)

## Summary

Every morning the WP3 model ranks the overnight adult admissions. At **07:00** the case managers find the **top 30%** (≈82 patients a day across the 17 hospitals) in a worklist inside the hospital record system. Each patient comes with the **top reasons** and a **suggested Day-1 action**. The case manager decides, starts discharge planning on Day 1, and marks the patient as **claimed**. That click flows back to the data platform. The Director of Patient Flow follows adoption, model quality and the **WP1 KPI** (excess bed-days per 100 stays, baseline **192.8**) on a monthly dashboard. We start with a **90-day pilot in the 4 main Rochester hospitals** and scale only if a go/no-go gate is passed.

---

## 1 · Consumption mode — who uses what, and when

| Time | What happens | Who | Where |
|---|---|---|---|
| 06:00 | Day-1 data cut-off: admissions, Emergency working diagnosis, nursing intake (lives alone, prior nursing home), open nursing-home beds | Data pipeline (WP2) | Cloud + on-prem |
| 06:30 | Model scores every new admission and ranks them per hospital | Scoring job (WP3) | Cloud, results to on-prem PostgreSQL |
| 07:00 | **Worklist** opens: top 30% per hospital, with reasons and suggested action | Case managers | Worklist tab in the hospital EHR |
| 07:30 | Ward huddle: case manager raises flagged patients with the nurse in charge | Case manager, ward team | Ward |
| 08:00 | Case manager **claims** the patient; the status is written back | Case manager | EHR → PostgreSQL → nightly sync |
| Day 1–2 | Discharge planning starts: nursing-home/rehab referral, family meeting, home care, social work | Case manager, social worker | — |
| Monthly | KPI and model report after discharges are coded | Director of Patient Flow | Dashboard on the analytics store (Redshift) |

**Design choices**
- **One morning batch, not real-time alerts.** Case managers plan their day at the start of the shift; alerts every few minutes would cause alert fatigue and add no value to a Day-1 decision.
- **Inside the existing EHR, not a new app.** Case managers already work in the hospital record all day (the two largest groups, UR Medicine and Rochester Regional, each share one EHR across their hospitals). A separate tool means a second login and lower uptake.
- **A ranked list, not a yes/no verdict.** The model's output is a probability; the list shows a risk band plus the percentage, and the case manager decides. The model **supports** the decision; it never discharges anyone.
- **Patient names are re-attached only on-premise** (WP2 privacy design); the cloud sees pseudonymised IDs only.

---

## 2 · Prototype

Four slides, in `WP4_Mockups.pdf`:

| Screen | User | Content |
|---|---|---|
| **A · Daily flow** | Everyone | The 06:00 → monthly timeline above, in one picture |
| **B · 07:00 worklist** | Case manager | Ranked patients of one hospital: bed, age, arrival, insurance, risk, top reasons, suggested action, **Claim** button; a short morning briefing, today's open nursing-home/rehab beds and the team's claim progress |
| **C · Patient detail** | Case manager | Why the patient is flagged: how each factor moves the risk from the 19% average (exact additive Shapley values from WP3), a plain-language summary, the stay timeline against the 2017 benchmark, a Day-1 checklist, the care team, and **Claim** / **"Not relevant"** buttons |
| **D · Monitoring dashboard** | Director of Patient Flow | KPI tiles with trends, the weekly KPI for pilot vs control wards against the WP1 target, the insurance check and the Day-90 go / no-go checklist |

Screens B–D are designed as a web app embedded in the hospital EHR (HTML/CSS mockups in `mockups_html/`, rendered by `mockup_screens.py`). Values are **illustrative**, except the patient-detail example (a real de-identified 2023 test stay from WP3) and the insurance check (real WP3 2023 results).

---

## 3 · Adoption plan — 90-day pilot in the 4 Rochester hubs

The 4 hubs (Strong Memorial, Rochester General, Unity, Highland) hold **76% of stays and 89% of excess bed-days**; ≈60 patients a day would be flagged there.

| Phase | Days | What we do | Exit criterion |
|---|---|---|---|
| 1 · Connect & retrain | 1–45 | Connect the live Day-1 feeds (Emergency working diagnosis, intake-note flags, nursing-home beds); retrain on them; run the worklist **silently** (scores stored, not shown) | Data on time ≥ 99% of mornings; silent-run AUC ≥ 0.68 (WP3 test: 0.60–0.64) |
| 2 · Live test | 46–90 | Show the worklist on **intervention wards**; compare with matched **control wards** that work as today | Measured days saved and bed reuse |

**People side**
- **One-hour training** per case manager, plus a 1-page guide: how to read the risk band and reasons, what "30%" means (most flags are cheap false alarms, see §5).
- **One champion per hub** (senior case manager) collects feedback weekly.
- **Feedback loop:** "Claim" and "Not relevant (reason)" clicks are stored and reviewed monthly; repeated "not relevant" reasons become model or workflow fixes.

**Day-90 go / no-go gate** (scale to all 17 hospitals only if all hold)

| Check | Threshold |
|---|---|
| Case managers claim flagged patients by 08:00 | ≥ 75% |
| Share of flagged patients who really stay too long | ≥ 42% (31.5–34.8% in WP3 test; ≈ 52% of prolonged stays caught) |
| Days saved per caught stay (intervention vs control wards) | ≥ 0.5 |
| Freed beds reused by waiting patients | ≥ 40% |
| No insurance group under-flagged relative to its excess days | Checked monthly |

If the gate fails: **improve** (more Day-1 data, retrain) or **stop**, rather than scale.

---

## 4 · Monitoring

| Area | Indicator | Frequency | Action if off-track |
|---|---|---|---|
| **Data health** | Feeds arrived by 06:00; share of missing intake notes | Daily | Pipeline alert; worklist shows "data incomplete" |
| **Adoption** | % of flagged patients claimed by 08:00 (the WP1 leading indicator: planning started on Day 1); % marked "not relevant" | Weekly | Champion follow-up, retraining of staff |
| **Model quality** | Share of flags that were prolonged; share of prolonged stays caught; score drift | Monthly (after discharges are coded) | Investigate; retrain early |
| **Fairness** | Flag rate and catch rate by insurance type | Monthly | Review features (e.g. nursing-home beds accepting Medicaid) |
| **Outcome** | **Excess bed-days per 100 stays** (WP1 KPI), days saved, bed reuse | Monthly | Report to decision owners |

**Retraining:** once a year with the new data, or earlier if drift is detected. The 2017 benchmark ruler stays **frozen**, so the KPI is always comparable with the WP1 baseline.

---

## 5 · Impact on the WP1 KPI

| Scenario | Prolonged stays caught | KPI (excess bed-days per 100 stays) |
|---|---|---|
| WP1 baseline (2023) | — | **192.8** |
| Random 30% flagging | 30% | 185.5 |
| **WP3 model (Day-1 only → with diagnosis)** | **39% – 43%** | **183.3 – 182.3** |
| WP1 target (65% caught) | 65% | 176.9 |

*Assumes each caught stay is shortened by 1 day (base case). The pilot measures this.*

- **Value (base case):** +$8.2M – $9.6M a year in total, of which **+$3.1M – $4.6M** comes from the model's ranking over random flagging. Full range across scenarios: **−$2.3M** (freed beds stay empty) to **+$26M** (75% of beds reused).
- **Cost of errors:** a false alarm costs ≈$200 of review time; a missed prolonged stay ≈$1,554 (7.8× more). That is why we accept ≈65% false alarms at the 30% cap.
- **What the pilot must prove:** that early planning really saves days (WP1 hypothesis H4) and that freed beds are reused. Without these, the KPI gain and the value stay estimates.

---

## 6 · Risks and limitations

| Risk | Mitigation |
|---|---|
| **Alert fatigue** (≈2 in 3 flags are false alarms) | Cap at 30%; show reasons; "not relevant" button; low cost per false alarm |
| **Day-1 diagnosis changes later** (≈15–20% of complex stays) | Re-score on Day 3 after a new diagnosis or ICU transfer |
| **Missing intake notes** for admissions just before 06:00 | Model trained to handle missing values; patient re-scored next morning |
| **Automation bias** (trusting the score blindly) | Training: the list prioritises, the case manager decides |
| **Medicaid patients flagged less** despite more excess days | Nursing-home beds feed by insurance accepted; monthly fairness check |
| **Value depends on bed reuse** | Measured in the pilot before any rollout |
