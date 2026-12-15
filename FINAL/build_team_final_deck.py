#!/usr/bin/env python3
"""
Build TEAM-FINAL.pdf (the file for Moodle) and TEAM-FINAL.pptx (same slides, editable, with speaker notes).

Cover + 10 slides + questions slide. Content: Final_Slide_Outline.md. Style: the WP1-WP3 deck engine (WP3/build_wp3_deck.py).
All model numbers are read from WP3/results/wp3_metrics.json and FINAL/results/day1_model_explainability.json.
All charts are drawn as shapes, so they stay sharp in the PDF and editable in PowerPoint.

Run: python FINAL/build_team_final_deck.py   (needs python-pptx, matplotlib, numpy and Google Chrome for the mockup)
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

FINAL_DIR = Path(__file__).resolve().parent
ROOT = FINAL_DIR.parent
spec = importlib.util.spec_from_file_location("wp3deck", ROOT / "WP3" / "build_wp3_deck.py")
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)
sys.path.insert(0, str(ROOT / "WP4"))
import mockup_screens as W  # noqa: E402

D.OUT_PPTX = FINAL_DIR / "TEAM-FINAL.pptx"
D.OUT_PDF = FINAL_DIR / "TEAM-FINAL.pdf"
# Same fonts in PPTX and PDF, so both files look the same
D.FONT_SANS, D.FONT_SERIF = "Helvetica Neue", "Georgia"
SERIF = D.FONT_SERIF

NAVY, NAVY_LINE, CARD, CREAM = D.NAVY, D.NAVY_LINE, D.CARD_BG, D.CREAM_BG
BORDER, GREY, TRACK = D.BORDER, D.BORDER_DK, D.MUTED_CARD
TERRA, PEACH, BLUE, BLUE_LT = D.TERRA, D.PEACH, D.BLUE, D.BLUE_LT
GREEN, AMBER, AMBER_BG = D.GREEN, D.AMBER, D.AMBER_BG
SLATE, MUTED, LIGHT = D.SLATE, D.MUTED, D.LIGHT_MUTED
MX, CW = D.MARGIN_X, D.CONTENT_W
RX = MX + CW
TOP, BOT = 1.96, 6.74


class Slide(D.DualSlide):
    """Engine slide whose PPTX text uses the same size and line height as the PDF text."""

    def add_text(self, x, y, w, h, paragraphs, align="l", valign="t", line_mult=1.24):
        super().add_text(x, y, w, h, paragraphs, align, valign, line_mult)
        for para, p in zip(self.ppt_slide.shapes[-1].text_frame.paragraphs, paragraphs):
            para.line_spacing = D.Pt(p[1] * line_mult)
            for run in para.runs:
                run.font.size = D.Pt(round(p[1] * 0.92, 1))

    def header(self, kicker, title, sub=""):
        self.add_text(MX, 0.52, CW, 0.26, [(kicker.upper(), 11.5, True, TERRA)])
        self.add_text(MX, 0.82, CW, 0.50, [(title, 24, True, NAVY, SERIF)])
        if sub:
            self.add_text(MX, 1.36, CW, 0.36, [(sub, 14, False, SLATE)])

    def footer(self, note=""):
        self.add_line(MX, 6.92, RX, 6.92, color=BORDER)
        if note:
            self.add_text(MX, 6.99, CW - 0.9, 0.28, [(note, 10.5, False, MUTED)])
        self.add_text(RX - 0.8, 6.99, 0.8, 0.28, [(str(self.slide_num), 10.5, True, MUTED)], align="r")

    def card(self, x, y, w, h, kicker="", fill=CARD, col=TERRA, accent=None):
        dark = fill == NAVY
        self.add_rect(x, y, w, h, fill=fill, border=None if dark else BORDER, border_w=0 if dark else 1.0)
        if accent:
            self.add_rect(x, y + 0.10, 0.06, h - 0.20, fill=accent, border=None, border_w=0, rounded=False)
        if kicker:
            self.add_text(x + 0.26, y + 0.18, w - 0.5, 0.28, [(kicker.upper(), 11.5, True, PEACH if dark else col)])

    def bar(self, x, y, w, h, col):
        self.add_rect(x, y, max(w, 0.02), h, fill=col, border=None, border_w=0, rounded=False)

    def chip(self, x, y, w, text, fill=BLUE_LT, fg=NAVY, size=12.5, h=0.38, bold=True):
        self.add_rect(x, y, w, h, fill=fill, border=None, border_w=0)
        self.add_text(x, y, w, h, [(text, size, bold, fg)], align="c", valign="m")

    def arrow(self, x, y, w, h, col, left=False):
        kind = D.MSO_SHAPE.LEFT_ARROW if left else D.MSO_SHAPE.RIGHT_ARROW
        shp = self.ppt_slide.shapes.add_shape(kind, D.Inches(x), D.Inches(y), D.Inches(w), D.Inches(h))
        shp.fill.solid()
        shp.fill.fore_color.rgb = D.hex_to_rgb(col)
        shp.line.fill.background()
        b = w - h / 2  # where the head starts
        pts = [(0, h / 4), (b, h / 4), (b, 0), (w, h / 2), (b, h), (b, 3 * h / 4), (0, 3 * h / 4)]
        pts = [(x + (w - px if left else px), y + py) for px, py in pts]
        self.ax.add_patch(D.patches.Polygon(pts, closed=True, facecolor=D.hex_to_mpl(col), edgecolor="none"))

    def picture(self, x, y, w, png):
        arr = D.imread(str(png))
        h = w * arr.shape[0] / arr.shape[1]
        self.ppt_slide.shapes.add_picture(str(png), D.Inches(x), D.Inches(y), D.Inches(w), D.Inches(h))
        self.ax.imshow(arr, extent=(x, x + w, y + h, y), aspect="auto", zorder=5, interpolation="none")
        return h


D.DualSlide = Slide

# ---------------------------------------------------------------------------
# Numbers
# ---------------------------------------------------------------------------
M = json.loads((ROOT / "WP3" / "results" / "wp3_metrics.json").read_text())
X1 = json.loads((FINAL_DIR / "results" / "day1_model_explainability.json").read_text())
E, MODELS = M["econ"], M["models"]
LIVE, DIAG = M["lower_bound_admin"], MODELS["HistGradientBoosting"]
RULE = MODELS["Simple Clinical Heuristic (from WP1 EDA)"]
LR, RF = MODELS["Logistic Regression"], MODELS["Random Forest"]
RAND, GOAL = M["random_30_benchmark"], M["wp1_h1_benchmark"]
BASE = "Base (1.0d, 50%)"
KPI0, KPI_GOAL = E["baseline_kpi_per_100"], E["wp1_year1_target_kpi_per_100"]
KPI_RAND, KPI_LIVE, KPI_DIAG = RAND["post_kpi_base"], LIVE["test_post_kpi_base"], DIAG["test_post_kpi_base"]
MISS, FP = E["scenarios"][BASE]["fn_missed_gross"], E["cost_per_flag"]
CASH = E["cash_per_day"]
VAL, VAL_LIFT = LIVE[f"test_net_{BASE}"] / 1e6, LIVE[f"test_lift_net_{BASE}"] / 1e6
VAL_DIAG, VAL_RAND = DIAG[f"test_net_{BASE}"] / 1e6, RAND["net"][BASE] / 1e6
PAY = {r["group"]: r["recall_at_cutoff"] for r in X1["fairness_payer"]}
PAY_EXC = {r["group"]: r["excess_per_100"] for r in M["fairness"]["payer"]}
AUC_CI = M["bootstrap_stat_ci"]["lower_bound_admin"]["auc_ci"]
SHARE = {g["group"]: g["share_pct"] for g in X1["global_groups"]}
EX = X1["wp3_example_patient"]
SP = M["splits"]


def pct(v):
    return f"{v * 100:.0f}%"


def usd_m(v):
    return f"{'−' if v < 0 else '+'}${abs(v):.1f}M"


# ---------------------------------------------------------------------------
# 07:00 worklist screen: 5 rows, large text, only reasons known on Day 1
# ---------------------------------------------------------------------------
def worklist_png():
    rows = [
        ("R. K.", "4W-03", "70+ · Medicare", 44, ["Emergency arrival", "Lives alone"], "Nursing-home referral", "done 07:41"),
        ("M. S.", "4E-02", "70+ · Medicare", 39, ["From nursing home", "Age 70+"], "Rehab bed request", "done 07:48"),
        ("D. P.", "6W-14", "70+ · Medicare", 35, ["Emergency arrival", "Age 70+"], "Nursing-home referral", "open"),
        ("L. T.", "5E-17", "50–69 · Medicaid", 31, ["Lives alone", "Emergency arrival"], "Family meeting", "open"),
        ("A. B.", "3W-08", "50–69 · Blue Cross", 28, ["Emergency arrival"], "Home-care check", "open"),
    ]
    grid = "grid-template-columns:30px 250px 100px 360px 1fr 270px"
    body = ""
    for i, (ini, bed, who, p, why, act, st) in enumerate(rows):
        col = W.AVATAR_COLS[i]
        if st == "open":
            btn = ('<span class="btn btn-p" style="height:38px;font-size:16px;padding:0 20px">Claim</span>'
                   '<span class="btn btn-g" style="height:38px;font-size:16px;margin-left:8px">Not relevant</span>')
        else:
            btn = (f'<span class="chip c-green" style="height:36px;font-size:16px;padding:0 16px;border-radius:18px">'
                   f'{W.icon("check", 16, W.GREEN, 2.6)}Claimed {st.split()[1]}</span>')
        chips = "".join(f'<span class="chip c-grey" style="font-size:15.5px;height:30px;border-radius:15px;padding:0 13px">{r}</span>' for r in why)
        body += f'''
        <div style="display:grid;{grid};align-items:center;gap:14px;height:76px;padding:0 24px;border-top:1px solid #F0EDE6">
          <div style="font-size:17px;color:#9AA3B0;font-weight:600">{i + 1}</div>
          <div style="display:flex;align-items:center;gap:12px">
            <div style="width:42px;height:42px;border-radius:50%;background:{col}1A;color:{col};font-size:15px;font-weight:750;display:grid;place-items:center">{ini.replace(" ", "")}</div>
            <div><div style="font-size:17.5px;font-weight:650;color:#16253D">{ini} <span style="color:#8A93A1;font-weight:500">· Bed {bed}</span></div>
            <div style="font-size:15px;color:#6B7482;margin-top:1px">{who}</div></div></div>
          <div>{W.ring(p, W.TERRA if p >= 35 else W.AMBER, 54, 5.5, 15)}</div>
          <div style="display:flex;gap:8px">{chips}</div>
          <div style="font-size:16.5px;color:#3C4757;font-weight:600">{act}</div>
          <div style="text-align:right;white-space:nowrap">{btn}</div>
        </div>'''
    head = "".join(f"<div>{h}</div>" for h in ["#", "Patient", "Risk", "Why flagged", "Suggested action", ""])
    html = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>{W.CSS}
      html,body{{width:1500px;height:500px}}</style></head><body><div class="app" style="flex-direction:column;background:#fff">
      <div style="display:flex;align-items:center;gap:16px;padding:16px 24px;background:#16253D;color:#fff">
        <div style="font-size:22px;font-weight:700">Discharge planning · new patients</div>
        <div style="font-size:16.5px;color:#B9C3D1">Strong Memorial Hospital · Tue 15 Dec, 07:52</div>
        <div style="margin-left:auto;font-size:16.5px;color:#fff;display:flex;gap:10px;align-items:center"><span class="live"></span>Nursing-home beds open nearby: <b>4</b></div>
      </div>
      <div style="display:grid;{grid};gap:14px;padding:11px 24px;font-size:14.5px;font-weight:700;color:#7A8392;background:#FAF9F6">{head}</div>
      {body}</div></body></html>'''
    d = FINAL_DIR / "figures" / "team_final"
    d.mkdir(parents=True, exist_ok=True)
    hp, pp = d / "worklist_day1.html", d / "worklist_day1.png"
    hp.write_text(html, encoding="utf-8")
    subprocess.run([W.CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                    "--window-size=1500,500", "--default-background-color=00000000", f"--screenshot={pp}", hp.as_uri()],
                   check=True, capture_output=True, timeout=120)
    return pp


# ---------------------------------------------------------------------------
# Speaker notes (from Final_Slide_Outline.md, updated where a slide changed)
# ---------------------------------------------------------------------------
NOTES = {
    1: "Hello everyone. We are Team E, Jin fa and Andrea. Today we present our project on early discharge planning for the Finger Lakes Health System in New York.",
    2: "Let's start with the problem. In the United States, hospitals receive a fixed payment per admission, not per day. When a patient stays longer than normal, the hospital gets zero extra money and loses about 1,554 dollars per day in direct costs and lost bed capacity. In 2023, Finger Lakes had 192.8 excess bed-days per 100 admissions, 78 percent more than in 2017. That means 218 more beds blocked every day. And 75 percent of these days come from patients who need a nursing home, rehab, or home care.",
    3: "So, what is our decision? Today, planning starts near the end of the stay. We want to flag the 30 percent of new patients with the highest risk every morning at 7. That is about 80 patients a day, which fits our 45 case managers. They can call a nursing home or meet the family on Day 1. The owners are the Director of Patient Flow and the Head of Case Management. We measure success with one KPI: excess bed-days per 100 admissions, always compared with 2017.",
    4: "Public data is published months after discharge, so it cannot run a 7 AM list. Our design connects 4 hospital systems and 2 public feeds. Inside the hospital, patient names and notes never leave the building. We replace names with a hashed ID and turn notes into yes-or-no flags. In the cloud, we join the data of all 17 hospitals, run 4 quality checks at 6:15, and score 275 patients in milliseconds. The scores are back in the hospital for 7 AM. We decide once a day, so we do not need streaming.",
    5: "The model answers one question: will this patient stay longer than the typical stay, yes or no? We always go forward in time: train on 2018, choose the model on 2019, skip the COVID years, and test once on 94,000 stays from 2023. So the model never sees the future. The live model uses only 8 inputs known at admission. In the public data, diagnosis and severity are coded after discharge, so we test them separately, only to see how much a diagnosis could help.",
    6: "On the left, Gradient Boosting was the best model in 2019. On the right are the results on 2023 stays the model had never seen. The live model catches 39 percent of long stays, against 30 for a random list. Our simple rule from WP1 also catches 39 percent, but the model covers more excess days: 45 against 41 percent. With the diagnosis we reach 43. So we did not reach our 65 percent goal, and the reason is that public data has no Day-1 clinical and social information.",
    7: "Now let's look inside the live model. On the left, the hospital is the most important input with 41 percent, then emergency arrival with 25 percent. This suggests that delays are also about how each hospital works. On the right, we show how we explain one flag to a case manager: this real patient starts from the average of 18 percent, and each factor adds some risk, up to 28 percent. They stayed 30 days. We also found a problem: we catch 24 percent of long stays for Medicaid patients, but 46 for Medicare. We must fix this in the pilot.",
    8: "Let's translate this into money. A false alarm costs about 200 dollars of case-manager time and does not harm the patient. Missing a long stay costs 1,554 dollars, almost 8 times more. That is why two false alarms for each right flag are acceptable. In our base case, we save 1 day per caught stay and half of the freed beds are used again. This gives 8.2 million dollars per year, 3.1 million more than a random list. But if freed beds stay empty, the program loses money. This is our biggest uncertainty.",
    9: "How does this work every morning? We do not build a separate app and we do not send alerts. At 7, case managers open a tab in the hospital system they already use. They see the new patients ranked by risk, with the reasons, a suggested action, and the open nursing-home beds nearby. At the 7:30 ward meeting they discuss the patients, and by 8 they click Claim and start planning. The model only ranks. The case manager always decides.",
    10: "We propose a 90-day pilot in the 4 main Rochester hospitals, which have 89 percent of all excess bed-days. First we connect the 4 missing data sources, retrain the model on past stays, and run it silently for 45 days. Then, from day 46 to 90, some wards use the list and we compare them with similar wards that do not. We go to all 17 hospitals only if all three checks pass on Day 90.",
    11: "Finally, let's go back to the KPI from WP1. If we save one day per caught stay, the live model lowers excess bed-days from 192.8 to 183.3. That is 60 percent of the improvement we wanted. After the start, we check the data every day, the use of the list every week, and the model, fairness and KPI every month. Days saved and bed reuse are still not proven, so between deploy, improve and stop, we recommend improve: run the 90-day pilot first, and scale only if the results are confirmed.",
    12: "Thank you for listening. We are happy to answer your questions.",
}

deck = D.DualDeck()
info = deck.pdf.infodict()
info["Title"], info["Author"] = "Early Discharge Planning on Day 1", "Team E: Jin fa Zheng, Andrea Brugnera"

# 1 · Cover ------------------------------------------------------------------
s = deck.new_slide(1, bg_color=NAVY, notes=NOTES[1])
s.add_text(MX, 2.10, CW, 0.30, [("DATA ANALYSIS (UPM) · FINAL PRESENTATION", 13, True, PEACH)])
s.add_text(MX, 2.55, CW, 0.95, [("Early Discharge Planning on Day 1", 46, True, CREAM, SERIF)])
s.add_text(MX, 3.62, CW, 0.42, [("Finger Lakes Health System · 17 Hospitals, New York", 19, False, LIGHT)])
s.add_line(MX, 6.30, RX, 6.30, color=NAVY_LINE)
s.add_text(MX, 6.46, CW, 0.36, [("Team E · **Jin fa Zheng** & **Andrea Brugnera**", 15, False, CREAM)])
s.add_text(MX, 6.46, CW, 0.36, [("December 2026", 14, False, LIGHT)], align="r")
s.finish()

# 2 · Problem ----------------------------------------------------------------
s = deck.new_slide(2, notes=NOTES[2])
s.header("1 · Business case · WP1", "Long stays block 218 more hospital beds a day than in 2017",
         "**Excess bed-day** = a day in hospital beyond the typical stay for the same illness.")
tw = (CW - 0.40) / 3
tiles = [
    (f"{KPI0:.1f}", TERRA, "excess bed-days per 100 admissions (2023)"),
    (f"−${MISS:,.0f}", TERRA, "estimated loss per extra day"),
    ("75%", NAVY, "of excess bed-days: patients who need care after the hospital"),
]
for i, (big, col, txt) in enumerate(tiles):
    x = MX + i * (tw + 0.20)
    s.card(x, TOP, tw, 2.05, accent=col)
    s.add_text(x + 0.30, TOP + 0.18, tw - 0.4, 0.90, [(big, 48, True, col, SERIF)])
    s.add_text(x + 0.30, TOP + 1.22, tw - 0.5, 0.70, [(txt, 14.5, False, SLATE)], line_mult=1.28)
y = TOP + 2.27
s.card(MX, y, CW, BOT - y)
s.add_text(MX + 0.30, y + 0.24, CW - 0.5, 0.36, [("Patients who need a nursing home, rehab or home care", 17, True, NAVY)])
bx, bw = MX + 2.75, CW - 3.10
for k, (lab, v, col) in enumerate([("of all admissions", 0.41, GREY), ("of excess bed-days", 0.75, TERRA)]):
    yy = y + 0.86 + k * 0.80
    s.add_text(MX + 0.30, yy, 2.4, 0.58, [(lab, 15, False, SLATE)], valign="m")
    s.bar(bx, yy, bw, 0.58, TRACK)
    s.bar(bx, yy, bw * v, 0.58, col)
    s.add_text(bx + bw * v - 1.25, yy, 1.12, 0.58, [(pct(v), 22, True, CARD if k else NAVY)], align="r", valign="m")
s.footer(f"Source: SPARCS, public hospital data of New York State.  Loss per day = ${CASH:.0f} direct cost + ${MISS - CASH:,.0f} lost bed capacity (half of the beds used again).")
s.finish()

# 3 · Decision & KPI ---------------------------------------------------------
s = deck.new_slide(3, notes=NOTES[3])
s.header("1 · Business case · WP1", "Start discharge planning on Day 1 for the 30% most at risk",
         "Today, planning starts near the end of the stay. We want it to start on the first morning.")
lw, gap = 6.25, 0.22
H = BOT - TOP
s.card(MX, TOP, lw, H, "The decision", fill=NAVY)
rows = [
    ("Question", "Which new patients will probably stay too long?"),
    ("Decision", "Every day at **07:00**, flag the **top 30%** of new patients (~80 a day, what 45 case managers can follow)"),
    ("Owners", "Director of Patient Flow and Head of Case Management"),
    ("Actions", "Nursing-home or rehab request, family meeting, home care"),
    ("Where first", "**4 main Rochester hospitals**: 76% of stays, **89%** of excess days"),
]
for i, (k, v) in enumerate(rows):
    yy = TOP + 0.62 + i * 0.82
    if i:
        s.add_line(MX + 0.28, yy - 0.06, MX + lw - 0.28, yy - 0.06, color=NAVY_LINE)
    s.add_text(MX + 0.26, yy, 1.35, 0.70, [(k, 13.5, True, PEACH)], valign="m")
    s.add_text(MX + 1.62, yy, lw - 1.90, 0.70, [(v, 14, False, CREAM)], valign="m", line_mult=1.25)
x, w = MX + lw + gap, CW - lw - gap
s.card(x, TOP, w, 2.30, "How we measure it: one KPI")
s.add_text(x + 0.26, TOP + 0.52, w - 0.5, 0.40, [("Excess bed-days per 100 admissions", 17, True, NAVY)])
s.add_text(x + 0.26, TOP + 0.98, w - 0.5, 1.25, [
    ("Days above the **2017 New York limit (P75)**: 75% of patients with the same diagnosis and severity were discharged by then.", 13, False, SLATE),
    ("Example: limit 3 days, patient stays 5 = **2 excess days**.", 13, False, SLATE)], line_mult=1.26)
y = TOP + 2.48
s.card(x, y, w, BOT - y, "Our goal in WP1")
s.add_text(x + 0.26, y + 0.46, 1.75, 0.66, [(f"{KPI0:.1f}", 34, True, TERRA, SERIF)])
s.arrow(x + 1.96, y + 0.70, 0.42, 0.24, MUTED)
s.add_text(x + 2.58, y + 0.46, 1.9, 0.66, [(f"{KPI_GOAL:.1f}", 34, True, GREEN, SERIF)])
s.add_text(x + 0.26, y + 1.08, 1.8, 0.30, [("2023 baseline", 12.5, False, MUTED)])
s.add_text(x + 2.58, y + 1.08, 1.8, 0.30, [("target", 12.5, False, MUTED)])
s.add_text(x + 0.26, y + 1.46, w - 0.5, 0.75, [
    (f"Catch **65%** of long stays (hypothesis H1), worth **{usd_m(GOAL['net'][BASE] / 1e6)} a year**. "
     f"In 2023, **24.4%** of stays were too long.", 13.5, False, SLATE)], line_mult=1.28)
s.footer("Patients who died or moved to another acute hospital are not counted in the KPI: there was no discharge to plan.")
s.finish()

# 4 · Data engineering -------------------------------------------------------
s = deck.new_slide(4, notes=NOTES[4])
s.header("2 · Data engineering · WP2", "Names stay in the hospital, one daily batch runs in the cloud",
         "Public data arrives months after discharge, so a 07:00 list needs live data from the hospitals.")
cw, gapw = 5.18, CW - 2 * 5.18
xl, xr = MX, MX + cw + gapw
ch = 3.94
s.card(xl, TOP, cw, ch, "Inside the hospital · private data")
s.card(xr, TOP, cw, ch, "Cloud (AWS) · hashed IDs only", col=BLUE)
s.add_text(xl + 0.26, TOP + 0.50, cw - 0.5, 0.28, [("4 hospital sources", 13, True, NAVY)])
half = (cw - 0.52 - 0.12) / 2
for i, t in enumerate(["Admissions (ADT)", "Emergency dept. (EDIS)", "Nursing notes (EHR)", "Billing, DRG (KPI only)"]):
    s.chip(xl + 0.26 + (i % 2) * (half + 0.12), TOP + 0.82 + (i // 2) * 0.42, half, t, fill=D.TERRA_LT, size=12, h=0.35, bold=False)
s.add_text(xr + 0.26, TOP + 0.50, cw - 0.5, 0.28, [("2 public sources", 13, True, NAVY)])
for i, t in enumerate(["Open nursing-home beds (daily)", "SPARCS history (yearly)"]):
    s.chip(xr + 0.26, TOP + 0.82 + i * 0.42, cw - 0.52, t, size=12, h=0.35, bold=False)


def step(x, y, t, head, txt, col):
    s.chip(x + 0.26, y + 0.03, 0.78, t, fill=col, fg=CARD, size=12.5, h=0.33)
    s.add_text(x + 1.18, y, cw - 1.40, 0.30, [(head, 14, True, NAVY)])
    s.add_text(x + 1.18, y + 0.31, cw - 1.40, 0.76, [(txt, 12.5, False, SLATE)], line_mult=1.26)


y1, y2 = TOP + 1.84, TOP + 2.94
step(xl, y1, "06:00", "Extract and hide names", "Pseudonymisation: names become one hashed patient ID. NLP turns notes into yes/no flags.", TERRA)
step(xr, y1, "06:15", "Clean, store and check (ETL)", "Polars + S3 (Parquet): Bronze, Silver, Gold star schema. 4 dbt tests: IDs, gaps, codes, 06:00 cut-off.", BLUE)
step(xl, y2, "07:00", "List ready", "Scores are saved in PostgreSQL and shown in the hospital record system (EHR).", TERRA)
step(xr, y2, "06:30", "Score", "The scikit-learn model ranks ~275 new patients in **less than 0.02 seconds**.", BLUE)
mx = xl + cw + gapw / 2
for k in range(19):
    s.bar(mx - 0.01, TOP + k * (ch / 19) + 0.03, 0.02, ch / 19 * 0.55, GREY)
for yy, lab, left in [(y1 + 0.10, "hashed IDs", False), (y2 + 0.05, "risk scores", True)]:
    s.add_rect(mx - 0.54, yy, 1.08, 0.66, fill=CREAM, border=None, border_w=0, rounded=False)
    s.add_text(mx - 0.56, yy + 0.02, 1.12, 0.28, [(lab, 11.5, True, NAVY)], align="c")
    s.arrow(mx - 0.26, yy + 0.35, 0.52, 0.22, TERRA, left)
s.add_rect(mx - 0.54, TOP + 0.80, 1.08, 0.56, fill=CREAM, border=None, border_w=0, rounded=False)
s.add_text(mx - 0.56, TOP + 0.80, 1.12, 0.56, [("PRIVACY WALL\n(HIPAA)", 10, True, MUTED)], align="c", valign="m", line_mult=1.2)
y = TOP + ch + 0.16
s.add_rect(MX, y, CW, BOT - y, fill=NAVY, border=None, border_w=0)
s.add_text(MX + 0.28, y, CW - 0.5, BOT - y, [
    ("**Why hybrid, not all cloud?** Names must not leave the hospital.   **Why batch, not streaming (Kafka)?** "
     "We decide once a day.", 13.5, False, CREAM)], valign="m")
s.footer("SPARCS = public hospital data of New York State.  HIPAA = US health privacy law.  Cloud cost: about $100 a month (estimate).")
s.finish()

# 5 · Model setup ------------------------------------------------------------
s = deck.new_slide(5, notes=NOTES[5])
s.header("3 · Model setup · WP3", "We use only Day-1 data and test on a later year",
         f"**Target:** will this patient stay longer than the 2017 limit, yes or no? In 2023: yes for **{E['n_prolonged'] / E['n_stays'] * 100:.1f}%** of stays.")
s.card(MX, TOP, CW, 1.86, "Validation: always from past to future")
boxes = [("2018", "Train", SP["y2018"]["all_stays"], SLATE), ("2019", "Choose the model", SP["y2019"]["kpi_stays"], BLUE),
         ("2018 + 2019", "Train again", SP["y2018_19_refit"]["all_stays"], BLUE), ("2020–2022", "Skipped: COVID", None, None),
         ("2023", "Final test, used once", SP["y2023"]["kpi_stays"], TERRA)]
bw = (CW - 0.52 - 4 * 0.14) / 5
for i, (yr, what, n, col) in enumerate(boxes):
    x = MX + 0.26 + i * (bw + 0.14)
    s.add_rect(x, TOP + 0.56, bw, 1.06, fill=col or TRACK, border=None, border_w=0)
    fg, sub = (CARD, CARD) if col else (MUTED, MUTED)
    paras = [(yr, 17, True, fg), (what, 13, False, sub)]
    if n:
        paras.append((f"{n:,} stays", 12, False, sub))
    s.add_text(x, TOP + 0.56, bw, 1.06, paras, align="c", valign="m", line_mult=1.15)
y = TOP + 2.06
h = BOT - y
lw = 6.35
s.card(MX, y, lw, h, "Live model: 8 inputs known on Day 1")
feats = ["Hospital", "Admission type", "Emergency entry", "Insurance", "Age group", "Sex", "Home area (ZIP)", "ZIP missing?"]
fw = (lw - 0.52 - 3 * 0.12) / 4
for i, t in enumerate(feats):
    s.chip(MX + 0.26 + (i % 4) * (fw + 0.12), y + 0.58 + (i // 4) * 0.54, fw, t, size=12.2, h=0.43)
s.add_text(MX + 0.26, y + 1.78, lw - 0.5, 0.85, [
    ("**Left out:** length of stay, where the patient goes next, costs and procedures. We only know them later, "
     "so using them would be cheating (data leakage).", 13.2, False, SLATE)], line_mult=1.3)
x, w = MX + lw + 0.22, CW - lw - 0.22
s.card(x, y, w, h, "The limit of public data", col=AMBER, accent=AMBER)
s.add_text(x + 0.26, y + 0.52, w - 0.5, 0.62, [("Diagnosis is coded **after discharge**, so we test two versions:", 13.8, False, SLATE)], line_mult=1.28)
for i, (n, a, b, col) in enumerate([("8", "inputs: live model", "no diagnosis", TERRA), ("13", "inputs: best case", "with diagnosis and severity", BLUE)]):
    yy = y + 1.22 + i * 0.70
    s.add_text(x + 0.26, yy, 0.85, 0.60, [(n, 32, True, col, SERIF)], valign="m")
    s.add_text(x + 1.16, yy, w - 1.4, 0.60, [(a, 14, True, NAVY), (b, 12.8, False, SLATE)], valign="m", line_mult=1.15)
s.footer("We did not use random k-fold: it mixes the years, so the model would learn from the future.")
s.finish()

# 6 · Results ----------------------------------------------------------------
s = deck.new_slide(6, notes=NOTES[6])
s.header("4 · Model and test results · WP3", f"The live model catches {pct(LIVE['test']['recall_at_30'])} of long stays, below our 65% goal",
         "**Caught** = long stays that are on our top 30% list.   **AUC** = ranking quality: 0.5 is a coin flip, 1.0 is perfect.")
lw = 5.05
s.card(MX, TOP, lw, H, "1 · Choosing the model (2019)")
rows = [["Model", "AUC", "Caught"], ["Random list", "0.50", "30%"]]
for lab, m in [("Simple rule (WP1)", RULE), ("Logistic Regression", LR), ("Random Forest", RF), ("Gradient Boosting", DIAG)]:
    rows.append([lab, f"{m['val']['auc']:.2f}", pct(m["val"]["recall_at_30"])])
fills = [[CARD] * 3 for _ in rows]
cols = [[None] * 3 for _ in rows]
fills[-1], cols[-1] = [D.TERRA_LT] * 3, [TERRA] * 3
s.add_table(MX + 0.26, TOP + 0.56, [2.55, 0.94, 1.04], [0.38] * 6, rows, font_size=13.5, cell_fills=fills, cell_colors=cols,
            alignments=["l", "c", "c"])
s.add_text(MX + 0.26, TOP + 2.96, lw - 0.46, 1.80, [
    ("**Why Gradient Boosting:** best ranking, works with hospital codes and missing values, trains in under 7 seconds.", 12.8, False, SLATE),
    ("**Not used:** regression (a few 100-day stays distort it) and clustering (it cannot rank risk).", 12.8, False, SLATE),
    (f"**Same model, Day-1 data only (live model):** {LIVE['val']['auc']:.2f} AUC, {pct(LIVE['val']['recall_at_30'])} caught.", 12.8, False, SLATE)], line_mult=1.24)
x, w = MX + lw + 0.22, CW - lw - 0.22
s.card(x, TOP, w, H, f"2 · Final test on {SP['y2023']['kpi_stays']:,} new stays (2023)")
bx, bw = x + 1.82, 2.62          # 0-70% scale
c1, c2 = x + 4.50, x + 5.32
s.add_text(bx - 0.03, TOP + 0.50, 1.4, 0.46, [("Long stays\ncaught", 11, True, MUTED)], line_mult=1.15)
s.add_text(c1 - 0.05, TOP + 0.50, 0.90, 0.46, [("Right\nflags", 11, True, MUTED)], align="c", line_mult=1.15)
s.add_text(c2, TOP + 0.50, 0.90, 0.46, [("Excess\ndays", 11, True, MUTED)], align="c", line_mult=1.15)
res = [("Random list", "AUC 0.50", RAND["recall"], RAND["precision"], RAND["excess_capture"], GREY),
       ("Simple rule (WP1)", None, RULE, None, None, GREY), ("Live model", None, LIVE, None, None, TERRA),
       ("With diagnosis", None, DIAG, None, None, BLUE)]
for i, (lab, sub, r, p, e, col) in enumerate(res):
    if isinstance(r, dict):
        t = r["test"]
        sub, r, p, e = f"AUC {t['auc']:.2f}", t["recall_at_30"], t["precision_at_30"], t["excess_capture_at_30"]
    yy = TOP + 1.10 + i * 0.70
    live = lab == "Live model"
    if live:
        s.add_rect(x + 0.12, yy - 0.07, w - 0.24, 0.56, fill=D.TERRA_LT, border=None, border_w=0)
    s.add_text(x + 0.26, yy - 0.05, 1.60, 0.52, [(lab, 12.8, True, TERRA if live else NAVY), (sub, 10.8, False, MUTED)], valign="m", line_mult=1.12)
    s.bar(bx, yy + 0.04, bw * r / 0.70, 0.34, col)
    s.add_text(bx + bw * r / 0.70 + 0.05, yy + 0.02, 0.7, 0.38, [(pct(r), 16 if live else 14, True, NAVY)], valign="m")
    s.add_text(c1 - 0.05, yy + 0.02, 0.90, 0.38, [(pct(p), 13.5, live, NAVY)], align="c", valign="m")
    s.add_text(c2, yy + 0.02, 0.90, 0.38, [(pct(e), 13.5, live, NAVY)], align="c", valign="m")
gx = bx + bw * 0.65 / 0.70
for k in range(14):
    s.bar(gx, TOP + 0.96 + k * 0.205, 0.025, 0.125, GREEN)
s.add_text(gx - 1.0, TOP + 0.62, 1.20, 0.30, [("Goal 65%", 12, True, GREEN)], align="r")
y = TOP + 3.94
s.add_rect(x + 0.22, y, w - 0.44, BOT - y - 0.18, fill=AMBER_BG, border=None, border_w=0)
s.add_text(x + 0.38, y, w - 0.74, BOT - y - 0.18, [
    ("**Goal not met:** we have no clinical or social data on Day 1.", 13.5, False, NAVY)], valign="m", line_mult=1.26)
s.footer("The three 2019 machine-learning models also use the diagnosis.  Right flags = flagged patients who really stay too long.  Excess days = share of all excess bed-days on the list.")
s.finish()

# 7 · Drivers & fairness -----------------------------------------------------
s = deck.new_slide(7, notes=NOTES[7])
s.header("5 · What drives the score, and is it fair? · WP3", "Hospital and emergency arrival matter most for the risk score",
         "These results are for the live model, with Day-1 data only.")
lw = 5.35
s.card(MX, TOP, lw, H, "Importance of each input (total = 100%)")
drv = [("Which hospital", "Hospital"), ("Emergency or planned", "Arrival (emergency vs planned)"), ("Insurance", "Insurance"),
       ("Age", "Age"), ("Home area and sex", "Home area & sex")]
bx, bw = MX + 2.18, lw - 3.00
for i, (lab, k) in enumerate(drv):
    yy = TOP + 0.66 + i * 0.58
    v = SHARE[k]
    s.add_text(MX + 0.26, yy, 1.95, 0.40, [(lab, 13.2, i < 2, NAVY)], valign="m")
    s.bar(bx, yy + 0.02, bw * v / 41, 0.36, TERRA if i < 2 else GREY)
    s.add_text(bx + bw * v / 41 + 0.06, yy, 0.8, 0.40, [(f"{v:.0f}%", 16 if i < 2 else 14, True, NAVY)], valign="m")
y = TOP + 3.62
s.add_rect(MX + 0.22, y, lw - 0.44, BOT - y - 0.20, fill=BLUE_LT, border=None, border_w=0)
s.add_text(MX + 0.40, y, lw - 0.78, BOT - y - 0.20, [
    ("**Hospital = 41%.** Delays also depend on how each hospital works, not only on the patient. This supports hypothesis H3.", 13, False, NAVY)],
    valign="m", line_mult=1.28)
x, w = MX + lw + 0.22, CW - lw - 0.22
ph = 2.86
s.card(x, TOP, w, ph, "Why one real patient was flagged (2023)")
names = {"Hospital": "Strong Memorial", "Home area & sex": "Home area and sex", "Age": "Age 70+", "Insurance": "Medicare",
         "Arrival (emergency vs planned)": "Emergency arrival"}
b0, b1 = EX["baseline_prob"] * 100, EX["pred_prob"] * 100
bx, sc = x + 1.90, (w - 1.90 - 1.55) / 30
wf = [("Average patient", 0, b0, GREY, f"{b0:.0f}%")]
cur = b0
for c_ in EX["contributions"]:
    wf.append((names[c_["group"]], cur, c_["delta_pp"], TERRA, f"+{c_['delta_pp']:.1f}"))
    cur += c_["delta_pp"]
wf.append(("This patient", 0, b1, NAVY, f"{b1:.0f}% · top 10%"))
for i, (lab, st, v, col, t) in enumerate(wf):
    yy = TOP + 0.50 + i * 0.268
    strong = i in (0, 6)
    s.add_text(x + 0.26, yy, 1.65, 0.25, [(lab, 12, strong, NAVY)], valign="m", line_mult=1.1)
    s.bar(bx + st * sc, yy + 0.035, v * sc, 0.19, col)
    s.add_text(bx + (st + v) * sc + 0.05, yy, 1.5, 0.25, [(t, 12.5 if strong else 12, True, NAVY)], valign="m", line_mult=1.1)
s.add_text(x + 0.26, TOP + 2.45, w - 0.45, 0.32, [(f"What happened: stayed **{EX['actual_los']} days** (limit: {EX['p75_ruler']:.0f}), then went to a nursing home.", 12.8, False, SLATE)])
y = TOP + ph + 0.18
s.card(x, y, w, BOT - y, "Fairness problem: to fix in the pilot", col=AMBER, accent=AMBER)
for k, (g, sub, col) in enumerate([("Medicaid", "low income", TERRA), ("Medicare", "age 65+", NAVY)]):
    xx = x + 0.26 + k * 1.25
    s.add_text(xx, y + 0.46, 1.2, 0.56, [(pct(PAY[g]), 27, True, col, SERIF)])
    s.add_text(xx, y + 1.02, 1.2, 0.60, [(g, 12.5, True, NAVY), (sub, 11, False, MUTED)], line_mult=1.12)
s.add_text(x + 2.82, y + 0.50, w - 3.02, 1.20, [
    (f"of long stays caught. Yet Medicaid has the **most excess days** ({PAY_EXC['Medicaid']:.0f} per 100). "
     "These patients are younger, and we have no social or bed data.", 12.8, False, SLATE)], line_mult=1.26)
s.footer("Left: permutation importance. Right: Shapley values, in percentage points. Race and ethnicity are never used as inputs.")
s.finish()

# 8 · Value ------------------------------------------------------------------
s = deck.new_slide(8, notes=NOTES[8])
s.header("6 · Business value and uncertainty · WP3", f"Worth {usd_m(VAL)} a year, if the freed beds are used again",
         "Base case: we save 1 day for each long stay caught, and half of the freed beds get a new patient.")
lw = 5.05
s.card(MX, TOP, lw, H, "What each error costs")
bw = lw - 0.52
for i, (lab, sub, v, col) in enumerate([("False alarm", "~3 hours of review, no harm to the patient", FP, GREY),
                                        ("Missed long stay", "direct cost + lost bed capacity", MISS, TERRA)]):
    yy = TOP + 0.56 + i * 1.08
    s.add_text(MX + 0.26, yy, bw, 0.30, [(f"**{lab}:** {sub}", 13, False, NAVY)])
    s.bar(MX + 0.26, yy + 0.36, bw * v / MISS, 0.46, col)
    if i:
        s.add_text(MX + 0.38, yy + 0.36, 2, 0.46, [(f"${v:,.0f}", 20, True, CARD, SERIF)], valign="m")
    else:
        s.add_text(MX + 0.26 + bw * v / MISS + 0.08, yy + 0.36, 2, 0.46, [(f"${v:,.0f}", 20, True, NAVY, SERIF)], valign="m")
y = TOP + 2.78
s.add_line(MX + 0.26, y, MX + lw - 0.26, y)
s.add_text(MX + 0.26, y + 0.12, bw, 0.28, [("Live model in one year (2023)", 12.5, True, MUTED)])
t = LIVE["test"]
for i, (n, lab, col) in enumerate([(t["tp"], "caught", GREEN), (t["fp"], "false alarms", SLATE), (t["fn"], "missed", TERRA)]):
    xx = MX + 0.26 + i * (bw / 3)
    s.add_text(xx, y + 0.42, bw / 3, 0.46, [(f"{n:,}", 21, True, col, SERIF)])
    s.add_text(xx, y + 0.86, bw / 3, 0.28, [(lab, 12.5, False, SLATE)])
s.add_text(MX + 0.26, y + 1.24, bw, 0.66, [
    (f"About 2 false alarms for each right flag is acceptable: a miss costs **{MISS / FP:.1f} times** a false alarm.", 13.2, False, NAVY)], line_mult=1.28)
x, w = MX + lw + 0.22, CW - lw - 0.22
s.card(x, TOP, w, H, "Net value per year: 4 scenarios")
scen = [("Cash only", "1 day saved, 0% beds refilled", "Cash-Only (0% refill)"), ("Conservative", "0.5 day, 25% refilled", "Conservative (0.5d, 25%)"),
        ("Base case", "1 day, 50% refilled", BASE), ("Optimistic", "1.5 days, 75% refilled", "Optimistic (1.5d, 75%)")]
zx, sc = x + 3.05, 2.15 / 23
for i, (lab, sub, k) in enumerate(scen):
    v = LIVE[f"test_net_{k}"] / 1e6
    yy = TOP + 0.58 + i * 0.66
    base = k == BASE
    if base:
        s.add_rect(x + 0.12, yy - 0.06, w - 0.24, 0.62, fill=TRACK, border=None, border_w=0)
    s.add_text(x + 0.26, yy - 0.03, 2.45, 0.56, [(lab, 13.5, True, NAVY), (sub, 11.5, False, MUTED)], valign="m", line_mult=1.12)
    col = TERRA if v < 0 else (NAVY if base else GREY)
    s.bar(zx + min(v, 0) * sc, yy + 0.06, abs(v) * sc, 0.38, col)
    s.add_text(zx + max(v, 0) * sc + 0.07, yy, 1.5, 0.50, [(usd_m(v), 22 if base else 15, True, TERRA if v < 0 else NAVY, SERIF if base else D.FONT_SANS)], valign="m")
s.add_line(zx, TOP + 0.50, zx, TOP + 3.16, color=SLATE)
s.add_text(x + 0.26, TOP + 3.22, w - 0.45, 0.60, [
    (f"Base case: a random list gives {usd_m(VAL_RAND)}, the model adds **{usd_m(VAL_LIFT)}**. With diagnosis: {usd_m(VAL_DIAG)}. WP1 goal: {usd_m(GOAL['net'][BASE] / 1e6)}.", 12.8, False, SLATE)], line_mult=1.26)
y = TOP + 3.84
s.add_rect(x + 0.22, y, w - 0.44, BOT - y - 0.18, fill=AMBER_BG, border=None, border_w=0)
s.add_text(x + 0.38, y, w - 0.74, BOT - y - 0.18, [
    ("**Main uncertainty:** how many days we really save and how many beds we refill (H4). The statistical error is small.", 13, False, NAVY)],
    valign="m", line_mult=1.26)
s.footer(f"Net value = value of saved days − $200 per flagged patient.  95% range of the live model's AUC: {AUC_CI[0]:.3f}–{AUC_CI[1]:.3f}.")
s.finish()

# 9 · Use --------------------------------------------------------------------
s = deck.new_slide(9, notes=NOTES[9])
s.header("7 · How the list is used · WP4", "The model ranks the patients, the case manager decides",
         "The list is a tab in the hospital record system (EHR) they already use. No new app, no new login, no alerts.")
pw = 10.4
ph = s.picture(MX + (CW - pw) / 2, 1.80, pw, worklist_png())
y = 1.80 + ph + 0.10
steps = [("06:00", "Data cut-off", SLATE), ("06:30", "Patients scored", SLATE), ("07:00", "Open the list", BLUE),
         ("07:30", "Ward meeting", BLUE), ("08:00", "Claim and start planning", TERRA)]
sw = (CW - 4 * 0.14) / 5
for i, (t, lab, col) in enumerate(steps):
    x = MX + i * (sw + 0.14)
    s.chip(x, y, sw, t, fill=col, fg=CARD, size=16, h=0.42)
    s.add_text(x, y + 0.46, sw, 0.30, [(lab, 13, True, NAVY)], align="c")
s.add_text(MX, y + 0.86, CW, 0.32, [
    ("Every **Claim** or **Not relevant** click is saved, so we can measure real use and review false alarms each month.", 13.5, False, SLATE)], align="c")
s.footer("Example screen with invented patients, as it will look in the live test (from Day 46), when notes and bed data are connected.")
s.finish()

# 10 · Pilot -----------------------------------------------------------------
s = deck.new_slide(10, notes=NOTES[10])
s.header("8 · Adoption plan · WP4", "A 90-day pilot in 4 hospitals before going to all 17",
         "These 4 Rochester hospitals have **89%** of all excess bed-days.")
tw = (CW - 0.40) / 3
ch = 3.46
phases = [
    ("Days 1–45", "Silent test", SLATE, ["Connect 4 missing data sources", "Retrain the model", "Nobody sees the list yet"]),
    ("Days 46–90", "Live test", BLUE, ["Some wards use the 07:00 list", "Similar wards do not (**control**)", "1 hour of training"]),
    ("Day 90", "3 checks to continue", GREEN,
     ["**Use:** ≥ 75% claimed by 08:00", "**Quality:** > 39% caught, Medicaid close to Medicare", "**Effect:** ≥ 0.5 day saved per stay, ≥ 40% of beds used again"]),
]
for i, (k, head, col, items) in enumerate(phases):
    x = MX + i * (tw + 0.20)
    s.card(x, TOP, tw, ch)
    s.add_rect(x, TOP, tw, 0.09, fill=col, border=None, border_w=0, rounded=False)
    s.add_text(x + 0.26, TOP + 0.24, tw - 0.5, 0.50, [(k, 25, True, col, SERIF)])
    s.add_text(x + 0.26, TOP + 0.84, tw - 0.5, 0.34, [(head, 16, True, NAVY)])
    s.add_text(x + 0.26, TOP + 1.34, tw - 0.46, ch - 1.4, [(t, 14.5, False, SLATE) for t in items], line_mult=1.32)
y = TOP + ch + 0.20
s.add_rect(MX, y, CW, BOT - y, fill=NAVY, border=None, border_w=0)
s.add_text(MX + 0.28, y + 0.17, CW - 0.5, 0.30, [("THE 4 MISSING DATA SOURCES", 11.5, True, PEACH)])
fw = (CW - 0.56) / 4
for i, a in enumerate(["Emergency diagnosis", "Nursing notes", "Open nursing-home beds", "Past hospital stays"]):
    s.add_text(MX + 0.28 + i * fw, y + 0.54, fw - 0.1, 0.36, [(a, 15, True, CREAM)])
s.footer("If one check fails, we improve the model or stop. We do not scale.")
s.finish()

# 11 · Impact ----------------------------------------------------------------
s = deck.new_slide(11, notes=NOTES[11])
share = [(KPI0 - k) / (KPI0 - KPI_GOAL) for k in (KPI_LIVE, KPI_DIAG)]
s.header("9 · Impact and recommendation · WP4 back to WP1", f"The live model gets us {pct(share[0])} of the way to our KPI goal",
         "KPI from WP1: excess bed-days per 100 admissions. We assume 1 day saved for each long stay caught.")
bh = 0.82
ch = BOT - TOP - bh - 0.18
lw = 5.85
s.card(MX, TOP, lw, ch, "Effect on the KPI")
kx, bx, bw = MX + 2.05, MX + 3.22, lw - 3.22 - 0.85
s.add_text(kx, TOP + 0.50, 1.1, 0.28, [("KPI", 11.5, True, MUTED)])
s.add_text(bx - 0.03, TOP + 0.50, 2.4, 0.28, [("Improvement vs 2023", 11.5, True, MUTED)])
rows = [("2023 baseline", KPI0, TERRA), ("Random list", KPI_RAND, GREY), ("Live model", KPI_LIVE, NAVY), ("WP1 goal (65%)", KPI_GOAL, GREEN)]
for i, (lab, v, col) in enumerate(rows):
    yy = TOP + 0.84 + i * 0.60
    live = lab == "Live model"
    if live:
        s.add_rect(MX + 0.12, yy - 0.05, lw - 0.24, 0.56, fill=TRACK, border=None, border_w=0)
    s.add_text(MX + 0.26, yy, 1.85, 0.46, [(lab, 13.8, True, NAVY)], valign="m")
    s.add_text(kx, yy, 1.2, 0.46, [(f"{v:.1f}", 22, True, NAVY if col == GREY else col, SERIF)], valign="m")
    d = KPI0 - v
    if d > 0:
        s.bar(bx, yy + 0.06, bw * d / (KPI0 - KPI_GOAL), 0.34, col)
        s.add_text(bx + bw * d / (KPI0 - KPI_GOAL) + 0.06, yy, 0.8, 0.46, [(f"−{d:.1f}", 14, True, NAVY)], valign="m")
s.add_text(MX + 0.26, TOP + 3.28, lw - 0.45, 0.34, [(f"With the diagnosis: {KPI_DIAG:.1f}, or {pct(share[1])} of the way.", 12.8, False, SLATE)])
x, w = MX + lw + 0.22, CW - lw - 0.22
mh = 1.72
s.card(x, TOP, w, mh, "What we monitor", col=BLUE)
for i, (k, v) in enumerate([("Daily", "data arrives on time"), ("Weekly", "patients claimed by 08:00"),
                            ("Monthly", "right flags, Medicaid fairness, model drift, KPI"), ("Yearly", "retrain the model; the 2017 limit never changes")]):
    yy = TOP + 0.49 + i * 0.28
    s.add_text(x + 0.26, yy, 0.95, 0.28, [(k, 12.8, True, NAVY)])
    s.add_text(x + 1.16, yy, w - 1.30, 0.28, [(v, 12.8, False, SLATE)])
y = TOP + mh + 0.16
s.card(x, y, w, TOP + ch - y, "Main limits", col=AMBER, accent=AMBER)
lost = LIVE["test_net_Cash-Only (0% refill)"] / 1e6
s.add_text(x + 0.26, y + 0.48, w - 0.42, 1.45, [
    (f"**Days saved and bed reuse are not proven** ({usd_m(lost)} a year if freed beds stay empty)", 12.8, False, SLATE),
    ("**About 2 in 3 flags are false alarms**, so the list stops at 30%", 12.8, False, SLATE),
    ("**15–20% of first diagnoses change**, so we score again on Day 3", 12.8, False, SLATE)], line_mult=1.22)
y = BOT - bh
s.add_rect(MX, y, CW, bh, fill=NAVY, border=None, border_w=0)
s.add_text(MX + 0.28, y + 0.13, 2.4, 0.26, [("RECOMMENDATION", 11, True, PEACH)])
s.add_text(MX + 0.28, y + 0.36, 2.4, 0.42, [("Improve first", 20, True, CREAM, SERIF)])
s.add_text(MX + 2.75, y, CW - 3.0, bh, [
    ("**Not deploy yet:** the 65% goal is not met. **Not stop:** the model already beats a random list. "
     "We run the 90-day pilot, then go to all 17 hospitals only if every check passes.", 14, False, CREAM)], valign="m", line_mult=1.28)
s.footer("The KPI cannot see when a patient was medically ready to leave. This is why the pilot also compares days saved with control wards.")
s.finish()

# 12 · Questions -------------------------------------------------------------
s = deck.new_slide(12, bg_color=NAVY, notes=NOTES[12])
s.add_text(MX, 2.55, CW, 1.10, [("Questions?", 54, True, CREAM, SERIF)])
s.add_text(MX, 3.72, CW, 0.42, [("Thank you for listening", 19, False, LIGHT)])
s.add_line(MX, 6.30, RX, 6.30, color=NAVY_LINE)
s.add_text(MX, 6.46, CW, 0.36, [("Team E · **Jin fa Zheng** & **Andrea Brugnera**", 15, False, CREAM)])
s.add_text(MX, 6.46, CW, 0.36, [("Early Discharge Planning on Day 1", 14, False, LIGHT)], align="r")
s.finish()

deck.close()
print("Saved", D.OUT_PDF.name, "and", D.OUT_PPTX.name)
