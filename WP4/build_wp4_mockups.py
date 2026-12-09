#!/usr/bin/env python3
"""
Build WP4_Mockups.pptx / .pdf: the WP4 exploitation prototype screens.

  A · Daily flow (06:00 data cut-off -> 07:00 worklist -> claim -> monthly KPI)
  B · 07:00 case-manager worklist (inside the hospital EHR)
  C · Patient detail: why this patient is flagged + Day-1 checklist
  D · Monitoring dashboard for the Director of Patient Flow

Slide 1 is drawn with the WP3 deck builder (same style, PPTX + PDF output);
slides 2-4 embed web-app screens rendered from HTML/CSS by mockup_screens.py.
Worklist and dashboard values are illustrative; the patient detail uses the real
de-identified 2023 test example from WP3/results/wp3_metrics.json.
"""
import importlib.util
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

WP4_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(WP4_DIR))
import mockup_screens  # noqa: E402

ROOT = WP4_DIR.parent
spec = importlib.util.spec_from_file_location("wp3deck", ROOT / "WP3" / "build_wp3_deck.py")
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)

D.OUT_PPTX = WP4_DIR / "WP4_Mockups.pptx"
D.OUT_PDF = WP4_DIR / "WP4_Mockups.pdf"
FIG_DIR = WP4_DIR / "figures"
FIG_DIR.mkdir(exist_ok=True)

M = json.loads((ROOT / "WP3" / "results" / "wp3_metrics.json").read_text())

NAVY, CARD_BG, CREAM_BG, BORDER, BORDER_DK = D.NAVY, D.CARD_BG, D.CREAM_BG, D.BORDER, D.BORDER_DK
TERRA, TERRA_LT, BLUE, BLUE_LT, GREEN, GREEN_BG = D.TERRA, D.TERRA_LT, D.BLUE, D.BLUE_LT, D.GREEN, D.GREEN_BG
AMBER, AMBER_BG, SLATE, MUTED, MUTED_CARD, PEACH = D.AMBER, D.AMBER_BG, D.SLATE, D.MUTED, D.MUTED_CARD, D.PEACH
MX, CW = D.MARGIN_X, D.CONTENT_W


def pill(s, x, y, w, text, fill, fg, size=10.0, h=0.30, border=None):
    s.add_rect(x, y, w, h, fill=fill, border=border, border_w=0.9 if border else 0, rounded=True)
    s.add_text(x, y + (h - 0.24) / 2, w, 0.24, [(text, size, True, fg)], align="c")


# =============================================================================
deck = D.DualDeck()

# -----------------------------------------------------------------------------
# A · Daily flow
# -----------------------------------------------------------------------------
s = deck.new_slide(1)
s.add_wp_header(
    "WP4 · EXPLOITATION · CONSUMPTION MODE",
    "From overnight admission to Day-1 discharge planning",
    "One morning batch inside the hospital EHR: the model ranks, the case manager decides.",
)
steps = [
    ("06:00", "Data cut-off", "Admissions, Emergency working diagnosis, nursing intake, open nursing-home beds", "Data pipeline (WP2)", SLATE),
    ("06:30", "Scoring", "Model ranks every new admission per hospital", "Model (WP3)", SLATE),
    ("07:00", "Worklist", "Top 30% (~82 patients/day) with top reasons and suggested action", "Case managers", BLUE),
    ("07:30", "Ward huddle", "Flagged patients raised with the nurse in charge", "Case manager + ward", BLUE),
    ("08:00", "Claim", "Case manager claims the patient; status written back", "Case manager", GREEN),
    ("Monthly", "KPI report", "Excess bed-days per 100 stays vs. baseline 192.8", "Director of Patient Flow", TERRA),
]
n = len(steps)
gap = 0.16
bw = (CW - gap * (n - 1)) / n
for i, (t, head, body, who, col) in enumerate(steps):
    x = MX + i * (bw + gap)
    pill(s, x, 1.98, bw, t, col, CARD_BG, size=11.5, h=0.38)
    s.add_rect(x, 2.48, bw, 2.12, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
    s.add_rect(x, 2.48, bw, 0.06, fill=col, border=None, border_w=0, rounded=False)
    s.add_text(x + 0.14, 2.66, bw - 0.28, 0.30, [(head, 13.5, True, NAVY)])
    s.add_text(x + 0.14, 3.02, bw - 0.28, 1.10, [(body, 11.0, False, SLATE)], line_mult=1.2)
    s.add_text(x + 0.14, 4.20, bw - 0.28, 0.30, [(who, 9.8, True, col)])
    if i < n - 1:
        s.add_text(x + bw - 0.02, 3.35, gap + 0.04, 0.3, [("›", 16, True, MUTED)], align="c")

card_w = (CW - 0.24) / 3
cards = [
    ("WHY ONE MORNING BATCH", "Fits how case managers work",
     "They plan their day at the start of the shift. Real-time alerts would add **alert fatigue** and nothing to a **Day-1** decision.", BLUE),
    ("WHY INSIDE THE EHR", "No new app, no second login",
     "The list is a tab of the record they already use. Names are re-attached **on-premise only**; the cloud sees pseudonymised IDs.", GREEN),
    ("WHY THE CLAIM CLICK", "Closes the loop",
     "Each claim is written back, so we measure **adoption** (% planned on Day 1) and link it to the **KPI** after discharge.", TERRA),
]
for i, (k, h, b, col) in enumerate(cards):
    s.add_wp_card(MX + i * (card_w + 0.12), 4.86, card_w, 1.86, k, h, [(b, 12.0, False, SLATE)], kicker_col=col, accent_left=col)
s.add_wp_footer("Pilot: 4 Rochester hubs first (~60 flagged patients/day), then all 17 hospitals if the Day-90 gate is passed.")
s.finish()

# -----------------------------------------------------------------------------
# B, C, D · web-app screens (HTML/CSS rendered by headless Chrome, see mockup_screens.py)
# -----------------------------------------------------------------------------
SCREENS = mockup_screens.render_all(M, WP4_DIR / "mockups_html", FIG_DIR)
SHOT_W = CW + 0.20
SHOT_H = SHOT_W * mockup_screens.VIEW_H / mockup_screens.VIEW_W


def add_screen(s, png, y=1.74):
    x = MX - 0.10
    s.ppt_slide.shapes.add_picture(str(png), D.Inches(x), D.Inches(y), D.Inches(SHOT_W), D.Inches(SHOT_H))
    s.ax.imshow(D.imread(str(png)), extent=(x, x + SHOT_W, y + SHOT_H, y), aspect="auto", zorder=5, interpolation="lanczos")


ex = M["explainability"]["local_high_risk"]
slides = [
    ("WP4 · PROTOTYPE · CASE-MANAGER WORKLIST", "What a case manager sees at 07:00",
     "A ranked list, not a verdict: risk, top reasons and a suggested Day-1 action, next to today's open beds.",
     "worklist", "Illustrative patients and values. Risk = model probability of staying past the 2017 benchmark for the same diagnosis and severity."),
    ("WP4 · PROTOTYPE · PATIENT DETAIL", "Why this patient is on the list",
     "Each factor's push on the risk, in percentage points: they add up exactly to the patient's score.",
     "patient", f"Real de-identified 2023 test stay (WP3). In reality this patient stayed {ex['actual_los']} days and was discharged to a nursing home."),
    ("WP4 · PROTOTYPE · MONITORING DASHBOARD", "What the Director of Patient Flow follows",
     "The WP1 KPI against control wards, adoption and model quality, each checked against the Day-90 go / no-go gate.",
     "dashboard", "Tiles and trend are demo values; the insurance check uses the real WP3 2023 test results."),
]
for i, (kick, title, sub, key, foot) in enumerate(slides, start=2):
    s = deck.new_slide(i)
    s.add_wp_header(kick, title, sub)
    add_screen(s, SCREENS[key])
    s.add_wp_footer(foot)
    s.finish()


deck.close()
print("Saved", D.OUT_PPTX)
print("Saved", D.OUT_PDF)
