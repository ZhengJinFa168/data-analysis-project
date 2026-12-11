#!/usr/bin/env python3
"""
Build the final 10-minute presentation (cover + 8 slides), ordered as the WP3 feedback asked:
lead with the decision and the money, use the gap to the 65% goal as the storyline, and end with
how case managers use the list, how success is measured and how the model is monitored.

  0 Cover: decision, value, what it needs
  1 Decision and money (WP1 goal, how much of it we reach)
  2 Data pipeline: one daily batch, one cost (WP2, simplified)
  3 The model that goes live (WP3)
  4 Results vs baselines and the gap to 65% (WP3)
  5 Value, cost of errors, uncertainty (WP3)
  6 What drives the live Day-1 model + fairness (WP3 / FINAL/results)
  7 Closing the gap: the 90-day pilot (WP4)
  8 Use, success and monitoring (WP4)

Reuses the WP3 deck engine (same style, PPTX + PDF), WP3 slide charts and the WP4 worklist screen.
Numbers: WP3/results/wp3_metrics.json and FINAL/results/day1_model_explainability.json.
"""
import importlib.util
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

FINAL_DIR = Path(__file__).resolve().parent
ROOT = FINAL_DIR.parent
spec = importlib.util.spec_from_file_location("wp3deck", ROOT / "WP3" / "build_wp3_deck.py")
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)

D.OUT_PPTX = FINAL_DIR / "TEAM_E_Zheng_Brugnera-FINAL.pptx"
D.OUT_PDF = FINAL_DIR / "TEAM_E_Zheng_Brugnera-FINAL.pdf"
FIG_DIR = FINAL_DIR / "figures"
FIG_DIR.mkdir(exist_ok=True)
WP3_FIGS = ROOT / "WP3" / "figures" / "slides"
WORKLIST_PNG = ROOT / "WP4" / "figures" / "screen_worklist.png"

M = json.loads((ROOT / "WP3" / "results" / "wp3_metrics.json").read_text())
X1 = json.loads((FINAL_DIR / "results" / "day1_model_explainability.json").read_text())
NOTES = D.parse_speaker_notes(FINAL_DIR / "Final_Presentation_Notes.md")

NAVY, NAVY_CARD, NAVY_LINE = D.NAVY, D.NAVY_CARD, D.NAVY_LINE
CARD_BG, CREAM_BG, BORDER, BORDER_DK, MUTED_CARD = D.CARD_BG, D.CREAM_BG, D.BORDER, D.BORDER_DK, D.MUTED_CARD
TERRA, TERRA_LT, PEACH, BLUE, BLUE_LT = D.TERRA, D.TERRA_LT, D.PEACH, D.BLUE, D.BLUE_LT
GREEN, GREEN_BG, AMBER, AMBER_BG = D.GREEN, D.GREEN_BG, D.AMBER, D.AMBER_BG
SLATE, MUTED, LIGHT_MUTED = D.SLATE, D.MUTED, D.LIGHT_MUTED
MX, CW = D.MARGIN_X, D.CONTENT_W
RX = MX + CW
c = D.hex_to_mpl

# ---------------------------------------------------------------------------
# Numbers
# ---------------------------------------------------------------------------
E = M["econ"]
UBM, LBM = M["models"]["HistGradientBoosting"], M["lower_bound_admin"]
UB, LB = UBM["test"], LBM["test"]
UB_KPI, LB_KPI = UBM["test_post_kpi_base"], LBM["test_post_kpi_base"]
UB_LIFT, LB_LIFT = UBM["test_lift_net_Base (1.0d, 50%)"] / 1e6, LBM["test_lift_net_Base (1.0d, 50%)"] / 1e6
UB_TOT, LB_TOT = UBM["test_net_Base (1.0d, 50%)"] / 1e6, LBM["test_net_Base (1.0d, 50%)"] / 1e6
BASE_KPI = E["baseline_kpi_per_100"]
TARGET_KPI = E["wp1_year1_target_kpi_per_100"]
WP1_VALUE = M["wp1_h1_benchmark"]["net"]["Base (1.0d, 50%)"] / 1e6
RAND = M["random_30_benchmark"]
EX_UB = M["explainability"]["local_high_risk"]
EX_D1 = X1["wp3_example_patient"]
PAY1 = {r["group"]: r for r in X1["fairness_payer"]}
PAY_UB = {r["group"]: r for r in M["fairness"]["payer"]}
FN_COST = E["scenarios"]["Base (1.0d, 50%)"]["fn_missed_gross"]
RATIO = E["scenarios"]["Base (1.0d, 50%)"]["fn_to_fp_ratio"]

# How much of the WP1 goal we reach (Day-1 only -> with diagnosis)
GOAL_KPI = [(BASE_KPI - k) / (BASE_KPI - TARGET_KPI) for k in (LB_KPI, UB_KPI)]
GOAL_VAL = [LB_TOT / WP1_VALUE, UB_TOT / WP1_VALUE]
G_LO, G_HI = round(100 * GOAL_KPI[0]), round(100 * GOAL_KPI[1])
V_LO, V_HI = round(100 * GOAL_VAL[0]), round(100 * GOAL_VAL[1])
CLOUD_COST_MONTH, CLOUD_COST_YEAR = 100, 1200  # estimate, see Final_Technical_Document.md §2.5


def scen_total(tp, s):
    sc = E["scenarios"][s]
    return (tp * sc["gross_value_per_tp"] - 28240 * E["cost_per_flag"]) / 1e6


def money(v):
    return f"{'−' if v < 0 else '+'}\\${abs(v):.1f}M"


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
plt.rcParams["font.family"] = "Helvetica Neue"


def style(ax):
    ax.set_facecolor(c(CARD_BG))
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_color(c(BORDER_DK))
    ax.spines["bottom"].set_color(c(BORDER_DK))


def save(fig, name):
    plt.tight_layout()
    p = FIG_DIR / name
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def chart_scenarios():
    order = [
        ("Cash only\n(1 day, 0% refilled)", "Cash-Only (0% refill)"),
        ("Conservative\n(0.5 day, 25%)", "Conservative (0.5d, 25%)"),
        ("Base case\n(1 day, 50%)", "Base (1.0d, 50%)"),
        ("Optimistic\n(1.5 days, 75%)", "Optimistic (1.5d, 75%)"),
    ]
    fig, ax = plt.subplots(figsize=(6.6, 4.6), dpi=220)
    fig.patch.set_facecolor(c(CARD_BG))
    style(ax)
    for i, (lab, key) in enumerate(order):
        lo, hi = scen_total(LB["tp"], key), scen_total(UB["tp"], key)
        col = c(TERRA) if hi < 0 else (c(NAVY) if "Base" in key else c(BLUE))
        ax.barh(i, hi - lo, left=lo, height=0.46, color=col, zorder=3)
        ax.plot([0, lo], [i, i], color=col, alpha=0.25, lw=8, solid_capstyle="butt", zorder=2)
        txt = f"{money(lo)} to {money(hi)}"
        ax.text(0.6 if hi < 0 else hi + 0.6, i, txt, ha="left", va="center", fontsize=10, fontweight="bold", color=col)
    ax.axvline(0, color=c(SLATE), lw=1.0, zorder=4)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([o[0] for o in order], fontsize=10, fontweight="bold", color=c(NAVY))
    ax.invert_yaxis()
    ax.set_xlim(-9, 33)
    ax.set_xlabel("Total programme value per year (\\$M) · range from Day-1 only to with diagnosis", fontsize=9.5, color=c(SLATE))
    ax.grid(axis="x", color=c(BORDER), lw=0.6, zorder=0)
    ax.set_title("Value depends on days saved and beds refilled", fontsize=12, fontweight="bold", color=c(NAVY), pad=10)
    return save(fig, "scenario_range.png")


def chart_day1_drivers():
    rows = X1["global_groups"]
    fig, ax = plt.subplots(figsize=(6.2, 4.6), dpi=220)
    fig.patch.set_facecolor(c(CARD_BG))
    style(ax)
    cols = [c(BLUE), c(NAVY), "#7A9CB8", "#A2B4C8", "#BFC8D4"]
    labs = {
        "Hospital": "Which hospital\nadmits the patient",
        "Arrival (emergency vs planned)": "How the patient arrives\n(emergency vs planned)",
        "Insurance": "Health insurance",
        "Age": "Patient age",
        "Home area & sex": "Home area & sex",
    }
    y = range(len(rows))
    ax.barh(list(y), [r["share_pct"] for r in rows], color=cols[: len(rows)], height=0.56, zorder=3)
    for i, r in enumerate(rows):
        ax.text(r["share_pct"] + 0.8, i, f"{r['share_pct']:.0f}%", va="center", fontsize=11.5, fontweight="bold", color=c(NAVY))
    ax.set_yticks(list(y))
    ax.set_yticklabels([labs[r["group"]] for r in rows], fontsize=10.5, fontweight="bold", color=c(NAVY))
    ax.invert_yaxis()
    ax.set_xlim(0, 50)
    ax.set_xlabel("Share of model importance (%)", fontsize=10, color=c(SLATE))
    ax.grid(axis="x", color=c(BORDER), lw=0.6, zorder=0)
    ax.set_title("Live Day-1 model: what weighs most", fontsize=12, fontweight="bold", color=c(NAVY), pad=10)
    return save(fig, "day1_drivers.png")


def chart_patient_day1():
    names = {
        "Hospital": "Strong Memorial",
        "Home area & sex": "Home area & sex",
        "Age": "Age 70+",
        "Insurance": "Medicare",
        "Arrival (emergency vs planned)": "Emergency arrival",
    }
    contrib = [(names[x["group"]], x["delta_pp"]) for x in EX_D1["contributions"]]
    base = EX_D1["baseline_prob"] * 100
    fig, ax = plt.subplots(figsize=(6.3, 2.75), dpi=220)
    fig.patch.set_facecolor(c(CARD_BG))
    style(ax)
    labels = ["Average patient"] + [n for n, _ in contrib] + ["This patient"]
    cur = base
    ax.barh(0, base, color=c(BORDER_DK), height=0.58, zorder=3)
    ax.text(base + 0.4, 0, f"{base:.0f}%", va="center", fontsize=9.5, fontweight="bold", color=c(SLATE))
    for i, (_, d) in enumerate(contrib, start=1):
        ax.barh(i, d, left=cur, color=c(TERRA), height=0.58, zorder=3)
        ax.text(cur + d + 0.4, i, f"+{d:.1f} pts", va="center", fontsize=9.5, fontweight="bold", color=c(TERRA))
        cur += d
    k = len(labels) - 1
    ax.barh(k, cur, color=c(NAVY), height=0.58, zorder=3)
    ax.text(cur + 0.4, k, f"{cur:.0f}% risk · top 10%", va="center", fontsize=10, fontweight="bold", color=c(NAVY))
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=9.5, color=c(NAVY), fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(0, 40)
    ax.set_xlabel("Risk of a long stay (%)", fontsize=9.5, color=c(SLATE))
    ax.grid(axis="x", color=c(BORDER), lw=0.6, zorder=0)
    return save(fig, "patient_explanation_day1.png")


def chart_kpi():
    fig, ax = plt.subplots(figsize=(5.3, 2.3), dpi=220)
    fig.patch.set_facecolor(c(CARD_BG))
    style(ax)
    lab = ["2023 baseline", "Random 30%", "Our model", "WP1 target"]
    vals = [BASE_KPI, RAND["post_kpi_base"], LB_KPI, TARGET_KPI]
    cols = [c(SLATE), c(BORDER_DK), c(TERRA), c(GREEN)]
    bars = ax.bar(range(4), vals, color=cols, width=0.56, zorder=3)
    ax.bar(2, LB_KPI - UB_KPI, bottom=UB_KPI, color=c(PEACH), width=0.56, zorder=4)
    txts = [f"{BASE_KPI:.1f}", f"{RAND['post_kpi_base']:.1f}", f"{LB_KPI:.1f}–{UB_KPI:.1f}", f"{TARGET_KPI:.1f}"]
    for b, t, col in zip(bars, txts, [SLATE, SLATE, TERRA, GREEN]):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.5, t, ha="center", fontsize=10, fontweight="bold", color=c(col))
    ax.set_ylim(170, 198)
    ax.set_xticks(range(4))
    ax.set_xticklabels(lab, fontsize=9, fontweight="bold", color=c(NAVY))
    ax.set_ylabel("Excess days per 100", fontsize=9, color=c(SLATE))
    ax.tick_params(axis="y", labelsize=8.5)
    ax.grid(axis="y", color=c(BORDER), lw=0.6, zorder=0)
    return save(fig, "kpi_impact.png")


FIG_SCEN, FIG_DRV, FIG_PAT, FIG_KPI = chart_scenarios(), chart_day1_drivers(), chart_patient_day1(), chart_kpi()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def pill(s, x, y, w, text, fill, fg, size=10.0, h=0.30):
    s.add_rect(x, y, w, h, fill=fill, border=None, border_w=0, rounded=True)
    s.add_text(x, y + (h - 0.24) / 2, w, 0.24, [(text, size, True, fg)], align="c")


def place_png(s, x, y, w, png):
    arr = D.imread(str(png))
    h = w * arr.shape[0] / arr.shape[1]
    s.ppt_slide.shapes.add_picture(str(png), D.Inches(x), D.Inches(y), D.Inches(w), D.Inches(h))
    s.ax.imshow(arr, extent=(x, x + w, y + h, y), aspect="auto", zorder=5, interpolation="none")
    return h


def stat_tile(s, x, y, w, h, big, label, col, big_size=26):
    s.add_rect(x, y, w, h, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
    s.add_rect(x, y + 0.10, 0.06, h - 0.20, fill=col, border=None, border_w=0, rounded=False)
    s.add_text(x + 0.24, y + 0.14, w - 0.36, 0.56, [(big, big_size, True, col, D.FONT_SERIF)])
    s.add_text(x + 0.24, y + 0.72, w - 0.36, h - 0.78, [(label, 11.2, False, SLATE)], line_mult=1.18)


def share_bar(s, x, y, w, label, a, b, col):
    s.add_text(x, y, w, 0.26, [(label, 12.5, True, NAVY)])
    for k, (v, lab, fc) in enumerate([(a, "of stays", BORDER_DK), (b, "of excess days", col)]):
        yy = y + 0.36 + k * 0.40
        s.add_text(x, yy + 0.02, 1.35, 0.26, [(lab, 10.5, False, SLATE)])
        bx, bw = x + 1.40, w - 1.40
        s.add_rect(bx, yy, bw, 0.30, fill=MUTED_CARD, border=None, border_w=0, rounded=True)
        s.add_rect(bx, yy, bw * v, 0.30, fill=fc, border=None, border_w=0, rounded=True)
        s.add_text(bx + bw * v - 0.80, yy + 0.03, 0.74, 0.24, [(f"{v * 100:.1f}%".replace(".0%", "%"), 11, True, CARD_BG if k else NAVY)], align="r")


def dark_card(s, x, y, w, h, kicker, paras, border=None):
    s.add_rect(x, y, w, h, fill=NAVY, border=border, border_w=1.3 if border else 0, rounded=True)
    s.add_text(x + 0.24, y + 0.14, w - 0.44, 0.26, [(kicker, 10.5, True, PEACH)])
    s.add_text(x + 0.24, y + 0.44, w - 0.44, h - 0.52, paras, line_mult=1.2)


# =============================================================================
deck = D.DualDeck()

# -----------------------------------------------------------------------------
# 0 · Cover: decision, value, what it needs
# -----------------------------------------------------------------------------
s = deck.new_slide(0, bg_color=NAVY, notes=NOTES.get(0, ""))
s.add_text(MX, 0.80, CW, 0.28, [("FINAL PRESENTATION · DATA ANALYSIS (UPM) · TEAM E", 12.0, True, PEACH)])
s.add_text(MX, 1.18, CW, 0.70, [("Day-1 discharge planning", 36.0, True, CREAM_BG, D.FONT_SERIF)])
s.add_text(MX, 1.98, CW, 0.40, [("Flag the patients likely to stay too long at 07:00, so case managers act on Day 1", 16.0, False, LIGHT_MUTED)])
s.add_text(MX, 2.46, CW, 0.32, [("Finger Lakes Health System · 17 hospitals around Rochester, New York", 13.0, False, LIGHT_MUTED)])
cw3 = (CW - 0.36) / 3
cards = [
    ("THE DECISION", "Top 30%", "of new admissions flagged every morning at **07:00**, so discharge planning starts on **Day 1**"),
    ("THE VALUE", f"+${LB_TOT:.1f}–{UB_TOT:.1f}M", f"a year in the base case: **{V_LO}–{V_HI}%** of the $17.5M WP1 promised, KPI **{G_LO}–{G_HI}%** of the way to its target"),
    ("WHAT IT NEEDS", "IMPROVE", "a **90-day pilot** in the 4 Rochester hubs to add the Day-1 data that closes the gap to the 65% goal"),
]
for i, (k, big, body) in enumerate(cards):
    x = MX + i * (cw3 + 0.18)
    s.add_rect(x, 3.30, cw3, 2.55, fill=NAVY_CARD, border=PEACH if i == 1 else NAVY_LINE, border_w=1.3, rounded=True)
    s.add_text(x + 0.26, 3.50, cw3 - 0.5, 0.26, [(k, 11.0, True, PEACH)])
    s.add_text(x + 0.26, 3.82, cw3 - 0.5, 0.70, [(big, 32, True, CREAM_BG, D.FONT_SERIF)])
    s.add_text(x + 0.26, 4.62, cw3 - 0.5, 1.15, [(body, 12.8, False, LIGHT_MUTED)], line_mult=1.25)
s.add_line(MX, 6.40, RX, 6.40, color=NAVY_LINE)
s.add_text(MX, 6.55, CW, 0.32, [("Team E · **Jin fa Zheng** · **Andrea Brugnera**", 13.5, False, CREAM_BG)])
s.add_text(MX, 6.55, CW, 0.32, [("December 2026", 12.0, False, LIGHT_MUTED)], align="r")
s.finish()

# -----------------------------------------------------------------------------
# 1 · Decision and money
# -----------------------------------------------------------------------------
s = deck.new_slide(1, notes=NOTES.get(1, ""))
s.add_wp_header(
    "1 · THE DECISION AND THE MONEY · WP1",
    f"Flag the top 30% at 07:00: worth +${LB_TOT:.1f}M–{UB_TOT:.1f}M a year",
    "KPI: **excess bed-days per 100 admissions**, days beyond the 2017 New York typical stay (P75) for the same diagnosis and severity.",
)
tw = (CW - 0.45) / 4
tiles = [
    (f"{BASE_KPI:.1f}", "**2023 baseline**, +78% since 2017, highest of 8 NY regions: **218 beds** blocked a day", TERRA),
    ("$0", "extra payment for an extra day: hospitals are **paid per admission**", TERRA),
    (f"{G_LO}–{G_HI}%", f"of the WP1 KPI goal reached: **{LB_KPI:.1f}–{UB_KPI:.1f}** vs target {TARGET_KPI:.1f}", NAVY),
    (f"{V_LO}–{V_HI}%", f"of the **$17.5M** WP1 promised (base case: 1 day saved, half of beds refilled)", NAVY),
]
for i, (big, lab, col) in enumerate(tiles):
    stat_tile(s, MX + i * (tw + 0.15), 1.90, tw, 1.46, big, lab, col)

lw_ = 5.55
s.add_rect(MX, 3.52, lw_, 2.28, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
s.add_text(MX + 0.24, 3.66, lw_ - 0.4, 0.26, [("WHERE THE EXCESS DAYS ARE", 10.5, True, TERRA)])
share_bar(s, MX + 0.24, 3.98, lw_ - 0.48, "Patients who need a nursing home, rehab or home care", 0.41, 0.748, TERRA)
s.add_text(MX + 0.24, 5.18, lw_ - 0.48, 0.56, [("Consistent with post-hospital care arranged **too late**: start it on Day 1.", 11.5, False, SLATE)])

rx = MX + lw_ + 0.20
rw = CW - lw_ - 0.20
s.add_rect(rx, 3.52, rw, 2.28, fill=NAVY, border=None, border_w=0, rounded=True)
s.add_text(rx + 0.26, 3.66, rw - 0.5, 0.26, [("DECISION · OWNERS · LEVERS", 10.5, True, PEACH)])
s.add_text(rx + 0.26, 3.94, rw - 0.5, 0.30, [("Owners: **Director of Patient Flow** · **Head of Case Management**", 11.5, False, LIGHT_MUTED)])
levers = [("When", "Day 1, not near discharge"), ("Who", "the top 30% by risk (~80 a day, fits 45 case managers)"),
          ("Where", "4 Rochester hubs first: 76% of stays, 89% of excess days"), ("What", "nursing-home / rehab referral, family meeting, home care")]
for i, (k, v) in enumerate(levers):
    yy = 4.34 + i * 0.35
    s.add_text(rx + 0.26, yy, 0.85, 0.28, [(k.upper(), 10.5, True, PEACH)])
    s.add_text(rx + 1.10, yy - 0.01, rw - 1.30, 0.28, [(v, 11.8, False, CREAM_BG)])

story = [("WP1", "Goal: catch 65% of long stays, $17.5M", SLATE), ("WP2", "Pipeline delivers the 07:00 list", BLUE),
         ("WP3", "Model catches 39–43%, $8.2–9.6M", TERRA), ("WP4", "Pilot adds the data to close the gap", GREEN)]
sw = (CW - 0.36) / 4
for i, (k, v, col) in enumerate(story):
    x = MX + i * (sw + 0.12)
    s.add_rect(x, 5.96, sw, 0.80, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
    pill(s, x + 0.14, 6.20, 0.62, k, col, CARD_BG, size=10, h=0.30)
    s.add_text(x + 0.86, 6.10, sw - 0.98, 0.56, [(v, 11.0, True, NAVY)], valign="m", line_mult=1.12)
s.add_wp_footer("Source: NY SPARCS (adult medical-surgical stays, 2017–2023). Deaths and acute transfers are left out of the KPI: no discharge to plan.")
s.finish()

# -----------------------------------------------------------------------------
# 2 · Data pipeline: one daily batch, one cost
# -----------------------------------------------------------------------------
s = deck.new_slide(2, notes=NOTES.get(2, ""))
s.add_wp_header(
    "2 · DATA ENGINEERING · WP2",
    "One daily batch, scored in milliseconds: no streaming needed",
    "Public data is written after discharge, so it cannot run a 07:00 list. This is the simple hospital pipeline that can.",
)
n = 5
gap = 0.20
bw = (CW - gap * (n - 1)) / n
ONS, CLD = ("ON-SITE", TERRA, TERRA_LT), ("CLOUD", BLUE, BLUE_LT)


def flow_box(x, y, w, h, zone, head, body):
    tag, col, lt = zone
    s.add_rect(x, y, w, h, fill=CARD_BG, border=BORDER_DK, border_w=1.0, rounded=True)
    pill(s, x + 0.12, y + 0.12, 0.86, tag, lt, col, size=8.5, h=0.24)
    s.add_text(x + 0.12, y + 0.42, w - 0.22, 0.30, [(head, 12.0, True, NAVY)], line_mult=1.1)
    s.add_text(x + 0.12, y + 0.72, w - 0.22, h - 0.76, [(body, 10.4, False, SLATE)], line_mult=1.18)


fast = [
    (ONS, "06:00 extract", "New admissions, emergency diagnosis, note flags"),
    (ONS, "Privacy gateway", "Names hashed; note text turned into yes/no flags"),
    (CLD, "Check + score", "4 quality checks, then the model scores ~275 patients in 18 ms"),
    (ONS, "Worklist database", "Scores back on-site; names re-attached (PostgreSQL)"),
    (ONS, "07:00 worklist", "A tab in the EHR case managers already use"),
]
slow = [
    (ONS, "Nightly batch", "Final coded stays, 5–14 days after discharge"),
    (CLD, "Storage (S3)", "Parquet in 3 layers: raw, clean, star schema"),
    (CLD, "Public feeds", "Nursing-home beds (daily), SPARCS + Census (yearly)"),
]
s.add_text(MX, 1.88, 6, 0.26, [("EVERY MORNING · ONE BATCH", 10.5, True, NAVY)])
for i, (z, h, b) in enumerate(fast):
    x = MX + i * (bw + gap)
    flow_box(x, 2.16, bw, 1.30, z, h, b)
    if i < n - 1:
        s.add_text(x + bw - 0.03, 2.64, gap + 0.06, 0.3, [("›", 17, True, MUTED)], align="c")
s.add_text(MX, 3.60, 6, 0.26, [("AFTER DISCHARGE · NIGHTLY AND MONTHLY", 10.5, True, NAVY)])
for i, (z, h, b) in enumerate(slow):
    x = MX + i * (bw + gap)
    flow_box(x, 3.88, bw, 1.18, z, h, b)
    s.add_text(x + bw - 0.03, 4.30, gap + 0.06, 0.3, [("›", 17, True, MUTED)], align="c")
x4 = MX + 3 * (bw + gap)
s.add_rect(x4, 3.88, 2 * bw + gap, 1.18, fill=NAVY, border=None, border_w=0, rounded=True)
s.add_text(x4 + 0.16, 4.00, 2 * bw + gap - 0.3, 0.28, [("Monthly KPI + yearly retraining", 12.5, True, CREAM_BG)])
s.add_text(x4 + 0.16, 4.32, 2 * bw + gap - 0.3, 0.70, [("KPI dashboard on the same small database; claims from the worklist flow back to measure adoption. Retraining: 6.6 s.", 10.5, False, LIGHT_MUTED)], line_mult=1.18)

why = [
    ("WHY NO STREAMING", "One snapshot a day is enough", "Decided once, at 07:00. A **06:00 extract** already holds the overnight admissions; scoring takes **18 ms.** Kafka and a warehouse add cost, not value.", BLUE),
    ("WHY HYBRID", "Identities stay on-site", "Names, record numbers and note text **never leave the hospital**. The cloud only sees hashed IDs, codes and yes/no flags.", TERRA),
    ("ONE COST", f"~${CLOUD_COST_MONTH} a month (~${CLOUD_COST_YEAR:,} a year)", "Storage, one small container, a small database + dashboard, the secure link. The real cost is **case-manager time: $5.65M a year**.", GREEN),
]
cw3 = (CW - 0.30) / 3
for i, (k, h, b, col) in enumerate(why):
    s.add_wp_card(MX + i * (cw3 + 0.15), 5.20, cw3, 1.58, k, h, [(b, 10.6, False, SLATE)], kicker_col=col, accent_left=col)
s.add_wp_footer("4 checks before scoring: unique IDs · no missing key fields · valid codes and nothing recorded after 06:00 · overnight data arrived. Cloud cost is an estimate (list prices).")
s.finish()

# -----------------------------------------------------------------------------
# 3 · The model that goes live
# -----------------------------------------------------------------------------
s = deck.new_slide(3, notes=NOTES.get(3, ""))
s.add_wp_header(
    "3 · THE MODEL · WP3",
    "Gradient boosting on Day-1 data: this is what goes live",
    "Target: will the stay be longer than the typical stay for its diagnosis and severity? (yes for **24.4%** of 2023 stays)",
)
lw_ = 5.75
s.add_rect(MX, 1.92, lw_, 1.98, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
s.add_text(MX + 0.24, 2.06, lw_ - 0.4, 0.26, [("VALIDATION · SPLIT BY YEAR, NEVER SHUFFLED", 10.5, True, TERRA)])
segs = [("2018", "Train", "111,559", SLATE), ("2019", "Choose model", "107,157", BLUE), ("2018+19", "Refit", "223,694", BLUE), ("2023", "Test once", "94,132", TERRA)]
sw = (lw_ - 0.48 - 0.24) / 4
for i, (yr, role, nn, col) in enumerate(segs):
    x = MX + 0.24 + i * (sw + 0.08)
    s.add_rect(x, 2.40, sw, 0.78, fill=col, border=None, border_w=0, rounded=True)
    s.add_text(x, 2.46, sw, 0.30, [(yr, 14, True, CARD_BG)], align="c")
    s.add_text(x, 2.78, sw, 0.30, [(role, 10.5, False, CARD_BG)], align="c")
    s.add_text(x, 3.22, sw, 0.24, [(f"{nn} stays", 9.8, False, MUTED)], align="c")
s.add_text(MX + 0.24, 3.52, lw_ - 0.48, 0.34, [("COVID years skipped; no k-fold, which would leak future outcomes into training.", 10.5, False, SLATE)])

s.add_rect(MX, 4.04, lw_, 2.74, fill=NAVY, border=None, border_w=0, rounded=True)
s.add_text(MX + 0.24, 4.18, lw_ - 0.44, 0.26, [("WHICH MODEL GOES LIVE", 10.5, True, PEACH)])
s.add_text(MX + 0.24, 4.48, lw_ - 0.44, 2.26, [
    ("**Live model: Day-1 only.** 8 fields known at admission: hospital, admission type, emergency arrival, insurance, age, sex, home area, missing-area flag. 2023 test: **0.60 AUC, 38.8% caught**.", 12.2, False, CREAM_BG),
    ("**Upgrade, only if it wins the silent run:** the same model plus the live emergency diagnosis. Its ceiling on public data: **0.64 AUC, 42.8%**, using the diagnosis coded at discharge as a stand-in.", 12.2, False, CREAM_BG),
    ("Never used: length of stay, discharge destination, costs (leakage).", 11.0, False, LIGHT_MUTED),
], line_mult=1.2)

rx = MX + lw_ + 0.20
rw = CW - lw_ - 0.20
s.add_image(rx, 1.92, rw, 3.95, WP3_FIGS / "slide4_val_candidates.png")
s.add_rect(rx, 5.98, rw, 0.80, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
s.add_text(rx + 0.22, 6.07, rw - 0.4, 0.66, [("**Why gradient boosting:** it ranks patients for a top-30% list, handles hospital and diagnosis codes natively, trains in seconds. Not clustering (cannot rank), not neural nets (not needed).", 11.0, False, SLATE)], line_mult=1.18)
s.add_wp_footer("Candidates compared on 2019 with diagnosis fields; the orange bar is the Day-1-only version. AUC: 0.5 = coin flip, 1.0 = perfect ranking.")
s.finish()

# -----------------------------------------------------------------------------
# 4 · Results and the gap to 65%
# -----------------------------------------------------------------------------
s = deck.new_slide(4, notes=NOTES.get(4, ""))
s.add_wp_header(
    "4 · VALIDATION & RESULTS · WP3",
    f"39–43% caught: better than random, {G_LO}–{G_HI}% of the way to the goal",
    "Tested once on **94,132** unseen post-COVID stays. Random flagging catches 30%; the WP1 goal is 65%.",
)
s.add_image(MX, 1.92, 5.15, 4.86, WP3_FIGS / "slide5_test_eval.png")
rx = MX + 5.35
rw = CW - 5.35
rows = [
    ["Top 30% list · 2023", "Random", "Day-1 (live)", "With diagnosis"],
    ["Ranking quality (AUC)", "0.50", f"{LB['auc']:.2f}", f"{UB['auc']:.2f}"],
    ["Prolonged stays caught", "30%", f"{LB['recall_at_30'] * 100:.1f}%", f"{UB['recall_at_30'] * 100:.1f}%"],
    ["Flags that are right", f"{RAND['precision'] * 100:.1f}%", f"{LB['precision_at_30'] * 100:.1f}%", f"{UB['precision_at_30'] * 100:.1f}%"],
    ["Excess days in the list", "30%", f"{LB['excess_capture_at_30'] * 100:.1f}%", f"{UB['excess_capture_at_30'] * 100:.1f}%"],
]
cols = [[None] * 4 for _ in rows]
for r in (2, 4):
    cols[r][2] = cols[r][3] = NAVY
s.add_table(rx, 1.92, [2.30, 1.08, 1.28, 1.54], [0.44, 0.42, 0.42, 0.42, 0.42], rows, font_size=11.2,
            cell_colors=cols, alignments=["l", "c", "c", "c"])
s.add_rect(rx, 4.22, rw, 2.56, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
s.add_rect(rx, 4.32, 0.06, 2.36, fill=TERRA, border=None, border_w=0, rounded=False)
s.add_text(rx + 0.24, 4.36, rw - 0.4, 0.26, [("THE GAP TO 65% (H1 NOT MET) · WHAT IS MISSING", 10.5, True, TERRA)])
gaps = [
    ("Emergency working diagnosis", "the diagnosis stand-in adds **+4 pts** (38.8% to 42.8%)"),
    ("Social factors from nursing notes", "lives alone, came from a nursing home"),
    ("Open nursing-home beds by insurance", "placement delays, mostly Medicaid"),
    ("Past admissions per patient", "frequent returners (needs the patient ID)"),
]
for i, (k, v) in enumerate(gaps):
    yy = 4.70 + i * 0.46
    s.add_text(rx + 0.24, yy, 2.55, 0.42, [(k, 11.0, True, NAVY)], line_mult=1.1)
    s.add_text(rx + 2.85, yy, rw - 3.05, 0.42, [(v, 10.6, False, SLATE)], line_mult=1.1)
s.add_wp_footer("Statistical noise is tiny (95% bootstrap AUC 0.597–0.606 and 0.636–0.645). How much each missing feed adds is measured in the pilot (slide 7).")
s.finish()

# -----------------------------------------------------------------------------
# 5 · Value, errors, uncertainty
# -----------------------------------------------------------------------------
s = deck.new_slide(5, notes=NOTES.get(5, ""))
s.add_wp_header(
    "5 · BUSINESS VALUE & UNCERTAINTY · WP3",
    f"Worth +${LB_TOT:.1f}M–${UB_TOT:.1f}M a year, about half of what WP1 promised",
    "Base case: 1 day saved per caught stay, half of freed beds refilled by another paid admission.",
)
lw_ = 4.75
dark_card(s, MX, 1.92, lw_, 1.92, "MODEL LIFT OVER A RANDOM 30% LIST", [
    (f"+${LB_LIFT:.1f}M – ${UB_LIFT:.1f}M", 30, True, CREAM_BG, D.FONT_SERIF),
    ("a year, on top of **+$5.05M** a random list already earns (24.4% of patients overstay; break-even needs only 12.9%).", 11.3, False, LIGHT_MUTED),
])
s.add_rect(MX, 3.98, lw_, 2.80, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
s.add_text(MX + 0.24, 4.12, lw_ - 0.4, 0.26, [("THE COST OF AN ERROR", 10.5, True, TERRA)])
bars = [("False alarm", "$200", 200, BORDER_DK, "~3 h of review, no harm"), ("Missed long stay", f"${FN_COST:,.0f}", FN_COST, TERRA, "cash + lost bed capacity")]
for i, (lab, val, v, col, sub) in enumerate(bars):
    yy = 4.48 + i * 0.68
    s.add_text(MX + 0.24, yy, 1.55, 0.26, [(lab, 11.5, True, NAVY)])
    s.add_text(MX + 0.24, yy + 0.28, 1.55, 0.24, [(sub, 9.3, False, MUTED)])
    bx, bwid = MX + 1.85, lw_ - 2.10
    wv = bwid * v / FN_COST
    s.add_rect(bx, yy + 0.04, max(wv, 0.10), 0.36, fill=col, border=None, border_w=0, rounded=True)
    s.add_text(bx + max(wv, 0.10) + 0.06 if i == 0 else bx + 0.10, yy + 0.08, 1.2, 0.28, [(val, 12.5, True, NAVY if i == 0 else CARD_BG)])
s.add_text(MX + 0.24, 5.88, lw_ - 0.48, 0.84, [(f"A miss costs **{RATIO:.1f}×** a false alarm, so we accept ~2 false alarms per right flag ({UB['tp']:,} caught, {UB['fp']:,} false alarms, {UB['fn']:,} missed a year).", 11.0, False, SLATE)], line_mult=1.2)
rx = MX + lw_ + 0.20
rw = CW - lw_ - 0.20
s.add_image(rx, 1.92, rw, 4.86, FIG_SCEN)
s.add_wp_footer("Biggest uncertainty is economic, not statistical: real days saved and bed refill are measured in the pilot (hypothesis H4).")
s.finish()

# -----------------------------------------------------------------------------
# 6 · What drives the live model + fairness
# -----------------------------------------------------------------------------
s = deck.new_slide(6, notes=NOTES.get(6, ""))
s.add_wp_header(
    "6 · WHAT DRIVES THE LIVE MODEL · WP3",
    "Without a diagnosis, the hospital and the arrival route drive the risk",
    "Explanations for the Day-1 model that goes live: overall drivers and an exact, additive breakdown for every flagged patient.",
)
lw_ = 5.45
s.add_image(MX, 1.92, lw_, 4.40, FIG_DRV)
hosp = next(r for r in X1["global_groups"] if r["group"] == "Hospital")["share_pct"]
s.add_rect(MX, 6.40, lw_, 0.40, fill=BLUE_LT, border=None, border_w=0, rounded=True)
s.add_text(MX + 0.16, 6.46, lw_ - 0.3, 0.30, [(f"**Hospital = {hosp:.0f}%:** consistent with H3, part of the delay is process, not patients.", 10.8, False, NAVY)])
rx = MX + lw_ + 0.20
rw = CW - lw_ - 0.20
s.add_rect(rx, 1.92, rw, 3.46, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
s.add_text(rx + 0.22, 2.04, rw - 0.4, 0.26, [("ONE REAL 2023 PATIENT · WHY THE LIVE MODEL FLAGS THEM", 10.5, True, TERRA)])
place_png(s, rx + 0.12, 2.32, rw - 0.24, FIG_PAT)
s.add_text(rx + 0.22, 4.82, rw - 0.4, 0.52, [(f"Stayed **{EX_UB['actual_los']} days** vs a typical **{EX_UB['p75_ruler']:.0f}**, then a nursing home. With the emergency diagnosis (spinal surgery) the risk rises to **{100 * EX_UB['pred_prob']:.0f}%**.", 11.0, False, SLATE)], line_mult=1.18)
md, mc = PAY1["Medicaid"], PAY1["Medicare"]
s.add_wp_card(
    rx, 5.52, rw, 1.26, "FAIRNESS CHECK · MUST BE FIXED IN THE PILOT", "",
    [(f"The live model catches **{md['recall_at_cutoff'] * 100:.0f}%** of Medicaid long stays vs **{mc['recall_at_cutoff'] * 100:.0f}%** for Medicare, though Medicaid has the most excess days (212 per 100). Social and bed feeds target this; the gate blocks rollout until fixed.", 10.6, False, SLATE)],
    kicker_col=AMBER, accent_left=AMBER,
)
s.add_wp_footer("Grouped permutation importance on 20,000 test stays; exact grouped Shapley values (factors add up to the score). Race and ethnicity are never model inputs.")
s.finish()

# -----------------------------------------------------------------------------
# 7 · Closing the gap: the pilot
# -----------------------------------------------------------------------------
s = deck.new_slide(7, notes=NOTES.get(7, ""))
s.add_wp_header(
    "7 · CLOSING THE GAP · 90-DAY PILOT · WP4",
    "The pilot turns the gap into a plan: add one data feed at a time",
    "4 Rochester hubs (~60 flags a day). Case managers see nothing until Day 46; scale to all 17 hospitals only if the gate passes.",
)
ph_w = (CW - 0.30) / 3
phases = [
    ("DAYS 1–45", "Connect & run silently", "Add each Day-1 feed, retrain, score every morning without showing it. Measure what each feed adds.", SLATE),
    ("DAYS 46–90", "Live test vs control wards", "The best silent-run model goes live on intervention wards; matched control wards work as today.", BLUE),
    ("DAY 90", "Go / no-go gate", "All checks pass: scale to 17 hospitals. Otherwise improve (more data) or stop, never scale.", GREEN),
]
for i, (k, h, b, col) in enumerate(phases):
    x = MX + i * (ph_w + 0.15)
    s.add_rect(x, 1.90, ph_w, 1.36, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
    s.add_rect(x, 1.90, ph_w, 0.07, fill=col, border=None, border_w=0, rounded=False)
    s.add_text(x + 0.22, 2.06, ph_w - 0.4, 0.26, [(k, 10.5, True, col)])
    s.add_text(x + 0.22, 2.32, ph_w - 0.4, 0.28, [(h, 13, True, NAVY)])
    s.add_text(x + 0.22, 2.64, ph_w - 0.4, 0.60, [(b, 10.6, False, SLATE)], line_mult=1.16)

frows = [
    ["Feed added in the silent run", "Gap it targets", "Measured by"],
    ["Emergency working diagnosis", "diagnosis signal (+4 pts in WP3)", "catch rate vs Day-1 model"],
    ["Nursing notes: lives alone, from nursing home", "need for post-hospital care (H2)", "catch rate, post-acute share"],
    ["Open nursing-home beds by insurance", "Medicaid placement delays", "Medicaid catch rate"],
    ["Past admissions (patient ID)", "frequent returners", "catch rate"],
]
s.add_table(MX, 3.42, [3.30, 2.55, 2.10], [0.40, 0.40, 0.40, 0.40, 0.40], frows, font_size=10.4, alignments=["l", "l", "l"])
s.add_rect(MX, 5.52, 7.95, 1.26, fill=AMBER_BG, border=None, border_w=0, rounded=True)
s.add_text(MX + 0.22, 5.62, 7.55, 0.26, [("LIMITS THE PILOT CANNOT REMOVE", 10.5, True, AMBER)])
s.add_text(MX + 0.22, 5.90, 7.55, 0.84, [("Value depends on bed refill (**−$2.3M** a year if freed beds stay empty). The KPI cannot see when a patient was medically ready to leave, so success is judged on **days saved vs control wards**.", 10.8, False, SLATE)], line_mult=1.18)

gx = MX + 8.15
gw = CW - 8.15
s.add_rect(gx, 3.42, gw, 3.36, fill=NAVY, border=None, border_w=0, rounded=True)
s.add_text(gx + 0.22, 3.56, gw - 0.4, 0.26, [("DAY-90 GATE · ALL MUST PASS", 10.5, True, PEACH)])
gate = [("Silent-run AUC", "≥ 0.68"), ("Claimed by 08:00", "≥ 75%"), ("Flags that are right", "≥ 42%"), ("Days saved per catch", "≥ 0.5"),
        ("Freed beds reused", "≥ 40%"), ("Medicaid caught", "≈ Medicare")]
for i, (k, v) in enumerate(gate):
    y0 = 3.92 + i * 0.44
    s.add_text(gx + 0.22, y0, gw - 1.3, 0.28, [(k, 11.2, False, CREAM_BG)])
    s.add_text(gx + gw - 1.15, y0, 0.95, 0.28, [(v, 11.2, True, PEACH)], align="r")
s.add_wp_footer("≥ 42% right flags means ≈ 52% of long stays caught at the 30% cap, on the way to 65%. Data on time ≥ 99% of mornings before go-live.")
s.finish()

# -----------------------------------------------------------------------------
# 8 · Use, success, monitoring
# -----------------------------------------------------------------------------
s = deck.new_slide(8, notes=NOTES.get(8, ""))
s.add_wp_header(
    "8 · USE, SUCCESS & MONITORING · WP4",
    "How case managers use the list, and how we know it works",
    "The model ranks; the case manager decides. Every claim is written back, so adoption and outcome are measured.",
)
lw_ = 6.55
shot_h = lw_ * 1300 / 3000
s.add_image(MX, 1.90, lw_, shot_h + 0.16, WORKLIST_PNG)
steps = [("06:00", "Data cut-off"), ("07:00", "Open the list"), ("07:30", "Ward huddle"), ("08:00", "Claim"), ("Day 1–2", "Referral starts")]
yy = 1.90 + shot_h + 0.30
sw = (lw_ - 0.10 * 4) / 5
for i, (t, lab) in enumerate(steps):
    x = MX + i * (sw + 0.10)
    col = [SLATE, BLUE, BLUE, GREEN, TERRA][i]
    pill(s, x, yy, sw, t, col, CARD_BG, size=10.5, h=0.32)
    s.add_text(x, yy + 0.38, sw, 0.26, [(lab, 10.5, True, NAVY)], align="c")
s.add_text(MX, yy + 0.72, lw_, 0.50, [("Illustrative screen, with the emergency diagnosis connected (from Day 46). **Not relevant** reasons are reviewed monthly; 1-hour training and one champion per hub.", 10.0, False, MUTED)], line_mult=1.15)

rx = MX + lw_ + 0.20
rw = CW - lw_ - 0.20
s.add_rect(rx, 1.90, rw, 2.48, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
s.add_text(rx + 0.22, 2.02, rw - 0.4, 0.26, [("SUCCESS = THE WP1 KPI (excess days per 100)", 10.5, True, TERRA)])
place_png(s, rx + 0.12, 2.30, rw - 0.24, FIG_KPI)
mrows = [
    ["Monitored", "Indicator", "When"],
    ["Data health", "feeds on time, missing notes", "daily"],
    ["Adoption", "claimed by 08:00, not relevant", "weekly"],
    ["Model", "right flags, catch rate, drift", "monthly"],
    ["Fairness", "catch rate by insurance", "monthly"],
    ["Outcome", "KPI, days saved vs control", "monthly"],
]
s.add_table(rx, 4.50, [1.20, rw - 2.10, 0.90], [0.30, 0.29, 0.29, 0.29, 0.29, 0.29], mrows, font_size=9.8, alignments=["l", "l", "l"])
s.add_rect(MX, 6.40, CW, 0.40, fill=NAVY, border=None, border_w=0, rounded=True)
s.add_text(MX + 0.20, 6.46, CW - 0.4, 0.30, [("**Recommendation: IMPROVE.** Run the 90-day pilot in the 4 hubs; scale to all 17 hospitals only if every gate check passes.", 11.5, False, CREAM_BG)])
s.add_wp_footer(f"Retraining yearly or on drift. The 2017 ruler never changes, so the KPI stays comparable with the {BASE_KPI:.1f} baseline.")
s.finish()

deck.close()
print("Saved", D.OUT_PPTX)
print("Saved", D.OUT_PDF)
