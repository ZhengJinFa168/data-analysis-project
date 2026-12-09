#!/usr/bin/env python3
"""
Build the final 10-minute presentation (cover + 8 slides):

  0 Cover
  1 Business case (WP1)          5 Value, errors, uncertainty (WP3)
  2 Data engineering (WP2)       6 What drives the predictions (WP3)
  3 Model (WP3)                  7 Exploitation: consumption + adoption (WP4)
  4 Results vs baselines (WP3)   8 Impact on the KPI + recommendation

Reuses the WP3 deck engine (same style, PPTX + PDF), the WP3 slide charts and the
WP4 worklist screen. Every model / money number is read from WP3/results/wp3_metrics.json.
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
NOTES = D.parse_speaker_notes(FINAL_DIR / "Final_Presentation_Notes.md")

NAVY, NAVY_CARD, NAVY_LINE = D.NAVY, D.NAVY_CARD, D.NAVY_LINE
CARD_BG, CREAM_BG, BORDER, BORDER_DK, MUTED_CARD = D.CARD_BG, D.CREAM_BG, D.BORDER, D.BORDER_DK, D.MUTED_CARD
TERRA, TERRA_LT, PEACH, BLUE, BLUE_LT = D.TERRA, D.TERRA_LT, D.PEACH, D.BLUE, D.BLUE_LT
GREEN, GREEN_BG, AMBER, AMBER_BG = D.GREEN, D.GREEN_BG, D.AMBER, D.AMBER_BG
SLATE, MUTED, LIGHT_MUTED = D.SLATE, D.MUTED, D.LIGHT_MUTED
MX, CW = D.MARGIN_X, D.CONTENT_W
RX = MX + CW  # right edge
c = D.hex_to_mpl

# ---------------------------------------------------------------------------
# Numbers (from the metrics file)
# ---------------------------------------------------------------------------
E = M["econ"]
UBM, LBM = M["models"]["HistGradientBoosting"], M["lower_bound_admin"]
UB, LB = UBM["test"], LBM["test"]
UB_KPI, LB_KPI = UBM["test_post_kpi_base"], LBM["test_post_kpi_base"]
UB_LIFT, LB_LIFT = UBM["test_lift_net_Base (1.0d, 50%)"] / 1e6, LBM["test_lift_net_Base (1.0d, 50%)"] / 1e6
PA_TOP, PA_BOTTOM = UB["post_acute_rate_flagged"], M["deciles_compact"][-1]["post_acute_rate"]
BASE_KPI = E["baseline_kpi_per_100"]
TARGET_KPI = E["wp1_year1_target_kpi_per_100"]
RAND = M["random_30_benchmark"]
EX = M["explainability"]["local_high_risk"]
PAY = {r["group"]: r for r in M["fairness"]["payer"]}
FN_COST = E["scenarios"]["Base (1.0d, 50%)"]["fn_missed_gross"]
RATIO = E["scenarios"]["Base (1.0d, 50%)"]["fn_to_fp_ratio"]


def scen_total(tp, s):
    """Total yearly net for a scenario: value of caught stays minus $200 per flag."""
    sc = E["scenarios"][s]
    return (tp * sc["gross_value_per_tp"] - 28240 * E["cost_per_flag"]) / 1e6


def money(v):
    return f"{'−' if v < 0 else '+'}\\${abs(v):.1f}M"


# ---------------------------------------------------------------------------
# New charts
# ---------------------------------------------------------------------------
plt.rcParams["font.family"] = "Helvetica Neue"


def style(ax):
    ax.set_facecolor(c(CARD_BG))
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_color(c(BORDER_DK))
    ax.spines["bottom"].set_color(c(BORDER_DK))


def chart_scenarios():
    order = [
        ("Cash only\n(1 day, 0% refilled)", "Cash-Only (0% refill)"),
        ("Conservative\n(0.5 day, 25%)", "Conservative (0.5d, 25%)"),
        ("Base case\n(1 day, 50%)", "Base (1.0d, 50%)"),
        ("Optimistic\n(1.5 days, 75%)", "Optimistic (1.5d, 75%)"),
    ]
    tp_lo, tp_hi = LB["tp"], UB["tp"]
    fig, ax = plt.subplots(figsize=(6.6, 4.6), dpi=220)
    fig.patch.set_facecolor(c(CARD_BG))
    style(ax)
    for i, (lab, key) in enumerate(order):
        lo, hi = scen_total(tp_lo, key), scen_total(tp_hi, key)
        col = c(TERRA) if hi < 0 else (c(NAVY) if "Base" in key else c(BLUE))
        ax.barh(i, hi - lo, left=lo, height=0.46, color=col, zorder=3)
        ax.plot([0, lo], [i, i], color=col, alpha=0.25, lw=8, solid_capstyle="butt", zorder=2)
        txt = f"{money(lo)} to {money(hi)}"
        if hi < 0:
            ax.text(0.6, i, txt, ha="left", va="center", fontsize=10, fontweight="bold", color=c(TERRA))
        else:
            ax.text(hi + 0.6, i, txt, ha="left", va="center", fontsize=10, fontweight="bold", color=col)
    ax.axvline(0, color=c(SLATE), lw=1.0, zorder=4)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([o[0] for o in order], fontsize=10, fontweight="bold", color=c(NAVY))
    ax.invert_yaxis()
    ax.set_xlim(-9, 33)
    ax.set_xlabel("Total programme value per year ($M) · range from Day-1 only to with diagnosis", fontsize=9.5, color=c(SLATE))
    ax.grid(axis="x", color=c(BORDER), lw=0.6, zorder=0)
    ax.set_title("Value depends on days saved and beds refilled", fontsize=12, fontweight="bold", color=c(NAVY), pad=10)
    plt.tight_layout()
    p = FIG_DIR / "scenario_range.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def chart_patient():
    names = {
        "Discharge-Coded DRG & Severity (Proxy)": "Spinal surgery, severity 3",
        "Arrival Channel (ED / Admission Type)": "Emergency arrival",
        "3-Digit ZIP & Sex": "Home area & sex",
        "Hospital Identity (Site / Process Effect)": "Strong Memorial",
        "Insurance / Payer": "Medicare",
        "Patient Age Group": "Age 70+",
    }
    contrib = [(names[x["group"]], x["delta_pp"]) for x in EX["contributions"]]
    base = EX["baseline_prob"] * 100
    fig, ax = plt.subplots(figsize=(6.3, 2.75), dpi=220)
    fig.patch.set_facecolor(c(CARD_BG))
    style(ax)
    labels = ["Average patient"] + [n for n, _ in contrib] + ["This patient"]
    cur = base
    ax.barh(0, base, color=c(BORDER_DK), height=0.58, zorder=3)
    ax.text(base + 0.8, 0, f"{base:.0f}%", va="center", fontsize=9.5, fontweight="bold", color=c(SLATE))
    for i, (_, d) in enumerate(contrib, start=1):
        ax.barh(i, d, left=cur, color=c(TERRA), height=0.58, zorder=3)
        ax.text(cur + d + 0.8, i, f"+{d:.1f} pts", va="center", fontsize=9.5, fontweight="bold", color=c(TERRA))
        cur += d
    k = len(labels) - 1
    ax.barh(k, cur, color=c(NAVY), height=0.58, zorder=3)
    ax.text(cur + 0.8, k, f"{cur:.0f}% risk", va="center", fontsize=10, fontweight="bold", color=c(NAVY))
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=9.5, color=c(NAVY), fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(0, 66)
    ax.set_xlabel("Risk of a long stay (%)", fontsize=9.5, color=c(SLATE))
    ax.grid(axis="x", color=c(BORDER), lw=0.6, zorder=0)
    plt.tight_layout()
    p = FIG_DIR / "patient_explanation.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def chart_kpi():
    fig, ax = plt.subplots(figsize=(5.6, 4.9), dpi=220)
    fig.patch.set_facecolor(c(CARD_BG))
    style(ax)
    lab = ["2023\nbaseline", "Random\n30% list", "Our model\n(range)", "WP1\ntarget"]
    model_lo, model_hi = UB_KPI, LB_KPI
    vals = [BASE_KPI, RAND["post_kpi_base"], model_hi, TARGET_KPI]
    cols = [c(SLATE), c(BORDER_DK), c(TERRA), c(GREEN)]
    bars = ax.bar(range(4), vals, color=cols, width=0.58, zorder=3)
    ax.bar(2, model_hi - model_lo, bottom=model_lo, color=c(PEACH), width=0.58, zorder=4)
    txts = [f"{BASE_KPI:.1f}", f"{RAND['post_kpi_base']:.1f}", f"{model_hi:.1f}–{model_lo:.1f}", f"{TARGET_KPI:.1f}"]
    for b, t, col in zip(bars, txts, [SLATE, SLATE, TERRA, GREEN]):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.6, t, ha="center", fontsize=11.5, fontweight="bold", color=c(col))
    ax.set_ylim(170, 197)
    ax.set_xticks(range(4))
    ax.set_xticklabels(lab, fontsize=10, fontweight="bold", color=c(NAVY))
    ax.set_ylabel("Excess bed-days per 100 admissions", fontsize=10, color=c(SLATE))
    ax.grid(axis="y", color=c(BORDER), lw=0.6, zorder=0)
    ax.set_title("WP1 KPI: lower is better (axis starts at 170)", fontsize=12, fontweight="bold", color=c(NAVY), pad=10)
    plt.tight_layout()
    p = FIG_DIR / "kpi_impact.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


FIG_SCEN, FIG_PAT, FIG_KPI = chart_scenarios(), chart_patient(), chart_kpi()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def pill(s, x, y, w, text, fill, fg, size=10.0, h=0.30):
    s.add_rect(x, y, w, h, fill=fill, border=None, border_w=0, rounded=True)
    s.add_text(x, y + (h - 0.24) / 2, w, 0.24, [(text, size, True, fg)], align="c")


def place_png(s, x, y, w, png):
    """Place a chart without an extra frame; height follows the image aspect."""
    arr = D.imread(str(png))
    h = w * arr.shape[0] / arr.shape[1]
    s.ppt_slide.shapes.add_picture(str(png), D.Inches(x), D.Inches(y), D.Inches(w), D.Inches(h))
    s.ax.imshow(arr, extent=(x, x + w, y + h, y), aspect="auto", zorder=5, interpolation="none")
    return h


def stat_tile(s, x, y, w, h, big, label, col):
    s.add_rect(x, y, w, h, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
    s.add_rect(x, y + 0.10, 0.06, h - 0.20, fill=col, border=None, border_w=0, rounded=False)
    s.add_text(x + 0.24, y + 0.14, w - 0.36, 0.56, [(big, 27, True, col, D.FONT_SERIF)])
    s.add_text(x + 0.24, y + 0.74, w - 0.36, h - 0.80, [(label, 11.5, False, SLATE)], line_mult=1.2)


def share_bar(s, x, y, w, label, a, b, a_lab, b_lab, col):
    """Two stacked bars: share of stays vs share of excess days."""
    s.add_text(x, y, w, 0.26, [(label, 12.5, True, NAVY)])
    for k, (v, lab, fc) in enumerate([(a, a_lab, BORDER_DK), (b, b_lab, col)]):
        yy = y + 0.36 + k * 0.40
        s.add_text(x, yy + 0.02, 1.35, 0.26, [(lab, 10.5, False, SLATE)])
        bx, bw = x + 1.40, w - 1.40
        s.add_rect(bx, yy, bw, 0.30, fill=MUTED_CARD, border=None, border_w=0, rounded=True)
        s.add_rect(bx, yy, bw * v, 0.30, fill=fc, border=None, border_w=0, rounded=True)
        s.add_text(bx + bw * v - 0.80, yy + 0.03, 0.74, 0.24, [(f"{v * 100:.1f}%".replace(".0%", "%"), 11, True, CARD_BG if k else NAVY)], align="r")


# =============================================================================
deck = D.DualDeck()

# -----------------------------------------------------------------------------
# 0 · Cover
# -----------------------------------------------------------------------------
s = deck.new_slide(0, bg_color=NAVY, notes=NOTES.get(0, ""))
s.add_text(MX, 0.80, CW, 0.28, [("FINAL PRESENTATION · DATA ANALYSIS (UPM) · TEAM E", 12.0, True, PEACH)])
s.add_text(MX, 1.18, CW, 0.70, [("Day-1 discharge planning", 36.0, True, CREAM_BG, D.FONT_SERIF)])
s.add_text(MX, 1.98, CW, 0.40, [("Predicting prolonged hospital stays at admission, so case managers can act on Day 1", 16.0, False, LIGHT_MUTED)])
s.add_text(MX, 2.46, CW, 0.32, [("Finger Lakes Health System · 17 hospitals around Rochester, New York", 13.0, False, LIGHT_MUTED)])

cw3 = (CW - 0.36) / 3
cards = [
    ("THE PROBLEM", "192.8", "excess bed-days per 100 admissions in 2023, **+78%** since 2017: about **218 beds** blocked every day"),
    ("THE MODEL", "39–43%", "of prolonged stays caught in the top 30% (random list: 30%), worth **+$3.1M–$4.6M a year** over random"),
    ("THE DECISION", "IMPROVE", "a **90-day pilot** in the 4 Rochester hub hospitals before scaling to all 17"),
]
for i, (k, big, body) in enumerate(cards):
    x = MX + i * (cw3 + 0.18)
    s.add_rect(x, 3.30, cw3, 2.55, fill=NAVY_CARD, border=PEACH if i == 2 else NAVY_LINE, border_w=1.3, rounded=True)
    s.add_text(x + 0.26, 3.50, cw3 - 0.5, 0.26, [(k, 11.0, True, PEACH)])
    s.add_text(x + 0.26, 3.82, cw3 - 0.5, 0.70, [(big, 34, True, CREAM_BG, D.FONT_SERIF)])
    s.add_text(x + 0.26, 4.62, cw3 - 0.5, 1.15, [(body, 13.0, False, LIGHT_MUTED)], line_mult=1.25)
s.add_line(MX, 6.40, RX, 6.40, color=NAVY_LINE)
s.add_text(MX, 6.55, CW, 0.32, [("Team E · **Jin fa Zheng** · **Andrea Brugnera**", 13.5, False, CREAM_BG)])
s.add_text(MX, 6.55, CW, 0.32, [("December 2026", 12.0, False, LIGHT_MUTED)], align="r")
s.finish()

# -----------------------------------------------------------------------------
# 1 · Business case
# -----------------------------------------------------------------------------
s = deck.new_slide(1, notes=NOTES.get(1, ""))
s.add_wp_header(
    "1 · BUSINESS CASE · WP1",
    "Patients stay too long, and most are waiting for care after discharge",
    "KPI: **excess bed-days per 100 admissions**, days beyond the 2017 New York typical stay (P75) for the same diagnosis and severity.",
)
tw = (CW - 0.45) / 4
tiles = [
    (f"{BASE_KPI:.1f}", "**2023 baseline** (181,460 excess days on 94,132 stays)", TERRA),
    ("+78%", "since 2017, like for like: **highest** of the 8 New York regions", TERRA),
    ("218 beds", "blocked every day by the avoidable gap (**79,700 days** a year)", NAVY),
    ("$0", "extra payment for an extra day: hospitals are **paid per admission**", NAVY),
]
for i, (big, lab, col) in enumerate(tiles):
    stat_tile(s, MX + i * (tw + 0.15), 1.92, tw, 1.42, big, lab, col)

lw_ = 6.15
s.add_rect(MX, 3.52, lw_, 3.24, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
s.add_text(MX + 0.24, 3.68, lw_ - 0.4, 0.26, [("WHERE THE EXCESS DAYS ARE", 10.5, True, TERRA)])
share_bar(s, MX + 0.24, 4.00, lw_ - 0.48, "Patients who need a nursing home, rehab or home care", 0.41, 0.748, "of stays", "of excess days", TERRA)
share_bar(s, MX + 0.24, 5.26, lw_ - 0.48, "The 4 Rochester hub hospitals", 0.762, 0.893, "of stays", "of excess days", BLUE)

rx = MX + lw_ + 0.20
rw = CW - lw_ - 0.20
s.add_rect(rx, 3.52, rw, 3.24, fill=NAVY, border=None, border_w=0, rounded=True)
s.add_text(rx + 0.26, 3.68, rw - 0.5, 0.26, [("THE DECISION", 10.5, True, PEACH)])
s.add_text(rx + 0.26, 3.98, rw - 0.5, 0.80, [("At **07:00**, flag the **top 30%** of new admissions so case managers start post-hospital care planning on **Day 1**.", 14.0, False, CREAM_BG)], line_mult=1.22)
s.add_text(rx + 0.26, 4.88, rw - 0.5, 0.26, [("Owners: **Director of Patient Flow** · **Head of Case Management**", 11.5, False, LIGHT_MUTED)])
levers = [("When", "Day 1, not near discharge"), ("Who", "top 30% (~80 a day)"), ("Where", "4 hubs first"), ("What", "nursing-home / rehab referral, family meeting")]
for i, (k, v) in enumerate(levers):
    yy = 5.26 + i * 0.36
    s.add_text(rx + 0.26, yy, 0.85, 0.28, [(k.upper(), 10.5, True, PEACH)])
    s.add_text(rx + 1.10, yy - 0.01, rw - 1.30, 0.28, [(v, 12.0, False, CREAM_BG)])
s.add_wp_footer("Source: NY SPARCS 2017–2023 (adult medical-surgical stays). Deaths and acute transfers are left out of the KPI: no discharge to plan.")
s.finish()

# -----------------------------------------------------------------------------
# 2 · Data engineering
# -----------------------------------------------------------------------------
s = deck.new_slide(2, notes=NOTES.get(2, ""))
s.add_wp_header(
    "2 · DATA ENGINEERING · WP2",
    "Two speeds: a morning list, and a monthly KPI",
    "Public data is written after discharge, so it cannot run a 07:00 list. We designed the hospital pipeline that can.",
)
n = 6
gap = 0.17
bw = (CW - gap * (n - 1)) / n
ONS, CLD = ("ON-SITE", TERRA, TERRA_LT), ("CLOUD", BLUE, BLUE_LT)


def flow_box(x, y, w, h, zone, head, body):
    tag, col, lt = zone
    s.add_rect(x, y, w, h, fill=CARD_BG, border=BORDER_DK, border_w=1.0, rounded=True)
    pill(s, x + 0.12, y + 0.12, 0.86, tag, lt, col, size=8.5, h=0.24)
    s.add_text(x + 0.12, y + 0.42, w - 0.22, 0.30, [(head, 12.0, True, NAVY)], line_mult=1.1)
    s.add_text(x + 0.12, y + 0.72, w - 0.22, h - 0.76, [(body, 10.3, False, SLATE)], line_mult=1.18)


fast = [
    (ONS, "Live sources", "Admissions, emergency diagnosis, nursing notes"),
    (ONS, "Privacy gateway", "Names hashed; notes turned into yes/no flags"),
    (CLD, "Stream + store", "Kafka into S3: raw, clean, star schema"),
    (CLD, "Day-1 table", "Nothing recorded after **06:00**; 4 checks"),
    (CLD, "06:30 scoring", "Model ranks every new admission"),
    (ONS, "07:00 worklist", "Inside the EHR; names re-attached"),
]
slow = [
    (ONS, "Coding & billing", "Final diagnosis, 5–14 days after discharge"),
    (ONS, "Privacy gateway", "Same hashing; nightly batch"),
    (CLD, "Airflow batch", "+ nursing-home beds, SPARCS, Census"),
    (CLD, "Completed stays", "Joined to the frozen 2017 ruler"),
]
s.add_text(MX, 1.88, 6, 0.26, [("FAST PATH · EVERY MORNING", 10.5, True, NAVY)])
for i, (z, h, b) in enumerate(fast):
    x = MX + i * (bw + gap)
    flow_box(x, 2.16, bw, 1.32, z, h, b)
    if i < n - 1:
        s.add_text(x + bw - 0.03, 2.66, gap + 0.06, 0.3, [("›", 17, True, MUTED)], align="c")
s.add_text(MX, 3.62, 6, 0.26, [("SLOW PATH · AFTER DISCHARGE", 10.5, True, NAVY)])
for i, (z, h, b) in enumerate(slow):
    x = MX + i * (bw + gap)
    flow_box(x, 3.90, bw, 1.18, z, h, b)
    s.add_text(x + bw - 0.03, 4.34, gap + 0.06, 0.3, [("›", 17, True, MUTED)], align="c")
x5 = MX + 4 * (bw + gap)
s.add_rect(x5, 3.90, 2 * bw + gap, 1.18, fill=NAVY, border=None, border_w=0, rounded=True)
s.add_text(x5 + 0.16, 4.04, 2 * bw + gap - 0.3, 0.28, [("Monthly KPI + yearly retraining", 12.5, True, CREAM_BG)])
s.add_text(x5 + 0.16, 4.36, 2 * bw + gap - 0.3, 0.66, [("Redshift dashboard for the Director of Patient Flow; claims from the worklist flow back to measure adoption.", 10.5, False, LIGHT_MUTED)], line_mult=1.18)

why = [
    ("WHY ONE MORNING BATCH", "Not real-time alerts", "Case managers plan at shift start; alerts every few minutes cause **alert fatigue** and add nothing to a Day-1 decision.", BLUE),
    ("WHY HYBRID", "Identities stay on-site", "Names, record numbers and note text **never leave the hospital**. The cloud sees hashed IDs only, with cheap, elastic compute.", TERRA),
    ("WHY IT IS SAFE TO SCORE", "No leakage, checked daily", "4 automatic checks before 06:30: unique IDs, no missing fields, on-time data, valid codes and **nothing after 06:00.**", GREEN),
]
cw3 = (CW - 0.30) / 3
for i, (k, h, b, col) in enumerate(why):
    s.add_wp_card(MX + i * (cw3 + 0.15), 5.24, cw3, 1.54, k, h, [(b, 11.0, False, SLATE)], kicker_col=col, accent_left=col)
s.add_wp_footer("~275 adult admissions a day · cloud cost ~$600–900 a month (~$10k a year, ~0.1% of the base-case value) · scales 15× to all of New York.")
s.finish()

# -----------------------------------------------------------------------------
# 3 · Model
# -----------------------------------------------------------------------------
s = deck.new_slide(3, notes=NOTES.get(3, ""))
s.add_wp_header(
    "3 · MODEL · WP3",
    "Gradient boosting, tested the way it will be used",
    "Target: will the stay be longer than the typical stay for its diagnosis and severity? (yes for **24.4%** of 2023 stays)",
)
lw_ = 5.75
s.add_rect(MX, 1.92, lw_, 2.02, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
s.add_text(MX + 0.24, 2.06, lw_ - 0.4, 0.26, [("VALIDATION · SPLIT BY YEAR, NEVER SHUFFLED", 10.5, True, TERRA)])
segs = [("2018", "Train", "111,559", SLATE), ("2019", "Choose model", "107,157", BLUE), ("2018+19", "Refit", "223,694", BLUE), ("2023", "Test once", "94,132", TERRA)]
sw = (lw_ - 0.48 - 0.24) / 4
for i, (yr, role, nn, col) in enumerate(segs):
    x = MX + 0.24 + i * (sw + 0.08)
    s.add_rect(x, 2.42, sw, 0.80, fill=col, border=None, border_w=0, rounded=True)
    s.add_text(x, 2.48, sw, 0.30, [(yr, 14, True, CARD_BG)], align="c")
    s.add_text(x, 2.80, sw, 0.30, [(role, 10.5, False, CARD_BG)], align="c")
    s.add_text(x, 3.26, sw, 0.24, [(f"{nn} stays", 9.8, False, MUTED)], align="c")
s.add_text(MX + 0.24, 3.56, lw_ - 0.48, 0.34, [("COVID years skipped; no k-fold, which would leak future outcomes into training.", 10.5, False, SLATE)])

s.add_wp_card(
    MX, 4.08, lw_, 2.70, "KEY FEATURE DECISION", "Two honest bounds, because diagnosis is coded after discharge",
    [
        ("**Day-1 only (8 fields):** hospital, admission type, emergency arrival, insurance, age, sex, home area, missing-area flag.", 11.5, False, SLATE),
        ("**With diagnosis (13 fields):** + diagnosis group, severity, typical stay. Stands in for the working diagnosis the live system will have.", 11.5, False, SLATE),
        ("**Excluded (leakage):** length of stay, discharge destination, costs.", 11.5, False, SLATE),
    ],
    kicker_col=TERRA, accent_left=TERRA,
)
rx = MX + lw_ + 0.20
rw = CW - lw_ - 0.20
s.add_image(rx, 1.92, rw, 3.95, WP3_FIGS / "slide4_val_candidates.png")
s.add_rect(rx, 5.98, rw, 0.80, fill=NAVY, border=None, border_w=0, rounded=True)
s.add_text(rx + 0.22, 6.07, rw - 0.4, 0.66, [("**Why gradient boosting:** it ranks patients for a top-30% list, handles hospital and diagnosis codes natively, trains in ~3 s. Not clustering (cannot rank), not neural nets (not needed).", 11.0, False, CREAM_BG)], line_mult=1.18)
s.add_wp_footer("AUC = how well the model ranks a prolonged stay above a normal one (0.5 = coin flip, 1.0 = perfect). All numbers: WP3/results/wp3_metrics.json.")
s.finish()

# -----------------------------------------------------------------------------
# 4 · Results vs baselines
# -----------------------------------------------------------------------------
s = deck.new_slide(4, notes=NOTES.get(4, ""))
s.add_wp_header(
    "4 · VALIDATION & RESULTS · WP3",
    "On unseen 2023 stays: clearly better than random, short of the 65% goal",
    "Tested once on **94,132** post-COVID stays, reported as a range from Day-1 only to with diagnosis.",
)
s.add_image(MX, 1.92, 5.15, 4.86, WP3_FIGS / "slide5_test_eval.png")
rx = MX + 5.35
rw = CW - 5.35
rows = [
    ["Top 30% list · 2023", "Random", "Day-1 only", "With diagnosis"],
    ["Ranking quality (AUC)", "0.50", f"{LB['auc']:.2f}", f"{UB['auc']:.2f}"],
    ["Prolonged stays caught", "30%", f"{LB['recall_at_30'] * 100:.1f}%", f"{UB['recall_at_30'] * 100:.1f}%"],
    ["Flags that are right", f"{RAND['precision'] * 100:.1f}%", f"{LB['precision_at_30'] * 100:.1f}%", f"{UB['precision_at_30'] * 100:.1f}%"],
    ["Excess days in the list", "30%", f"{LB['excess_capture_at_30'] * 100:.1f}%", f"{UB['excess_capture_at_30'] * 100:.1f}%"],
]
fills = [[None] * 4 for _ in rows]
cols = [[None] * 4 for _ in rows]
for r in (2, 4):
    cols[r][2] = cols[r][3] = NAVY
s.add_table(rx, 1.92, [2.30, 1.08, 1.28, 1.54], [0.46, 0.44, 0.44, 0.44, 0.44], rows, font_size=11.4,
            cell_fills=fills, cell_colors=cols, alignments=["l", "c", "c", "c"])
half = (rw - 0.15) / 2
s.add_wp_card(
    rx, 4.40, half, 2.38, "WHY BELOW 65% (H1 NOT MET)", "Public data lacks Day-1 inputs",
    [("No live emergency diagnosis, no social flags (lives alone), no nursing-home beds. The **pilot** connects them.", 11.3, False, SLATE)],
    kicker_col=TERRA, accent_left=TERRA,
)
s.add_wp_card(
    rx + half + 0.15, 4.40, half, 2.38, "WHAT STILL WORKS (H2)", "The right patients are on the list",
    [(f"**{PA_TOP * 100:.1f}%** of flagged patients need care after discharge vs **{PA_BOTTOM * 100:.1f}%** in the lowest-risk 30%.", 11.3, False, SLATE)],
    kicker_col=GREEN, accent_left=GREEN,
)
s.add_wp_footer("Statistical noise is tiny: 95% bootstrap range for AUC 0.597–0.606 (Day-1 only) and 0.636–0.645 (with diagnosis).")
s.finish()

# -----------------------------------------------------------------------------
# 5 · Value, errors, uncertainty
# -----------------------------------------------------------------------------
s = deck.new_slide(5, notes=NOTES.get(5, ""))
s.add_wp_header(
    "5 · BUSINESS VALUE & UNCERTAINTY · WP3",
    "Worth +$8.2M–$9.6M a year, if freed beds are refilled",
    "Base case: 1 day saved per caught stay, half of freed beds refilled by another paid admission.",
)
lw_ = 4.75
s.add_rect(MX, 1.92, lw_, 1.92, fill=NAVY, border=None, border_w=0, rounded=True)
s.add_text(MX + 0.24, 2.06, lw_ - 0.4, 0.26, [("MODEL LIFT OVER A RANDOM 30% LIST", 10.5, True, PEACH)])
s.add_text(MX + 0.24, 2.36, lw_ - 0.4, 0.62, [(f"+${LB_LIFT:.1f}M – ${UB_LIFT:.1f}M", 30, True, CREAM_BG, D.FONT_SERIF)])
s.add_text(MX + 0.24, 3.06, lw_ - 0.4, 0.70, [("a year, on top of **+$5.05M** a random list already earns (24.4% of patients overstay; break-even needs only 12.9%).", 11.3, False, LIGHT_MUTED)], line_mult=1.2)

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
s.add_wp_footer("Biggest uncertainty is economic, not statistical: bed refill and real days saved must be measured in the pilot (hypothesis H4).")
s.finish()

# -----------------------------------------------------------------------------
# 6 · Drivers
# -----------------------------------------------------------------------------
s = deck.new_slide(6, notes=NOTES.get(6, ""))
s.add_wp_header(
    "6 · WHAT DRIVES THE PREDICTIONS · WP3",
    "Diagnosis, arrival route and hospital drive the risk",
    "Overall drivers (permutation importance) and an exact, additive explanation for every flagged patient.",
)
lw_ = 5.45
s.add_image(MX, 1.92, lw_, 4.40, WP3_FIGS / "slide7_drivers.png")
s.add_rect(MX, 6.40, lw_, 0.40, fill=BLUE_LT, border=None, border_w=0, rounded=True)
s.add_text(MX + 0.16, 6.46, lw_ - 0.3, 0.30, [("**Hospital = 18%:** consistent with H3, part of the delay is process, not patients.", 10.8, False, NAVY)])
rx = MX + lw_ + 0.20
rw = CW - lw_ - 0.20
s.add_rect(rx, 1.92, rw, 3.36, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
s.add_text(rx + 0.22, 2.04, rw - 0.4, 0.26, [("ONE REAL 2023 PATIENT · WHY THEY ARE FLAGGED", 10.5, True, TERRA)])
place_png(s, rx + 0.12, 2.32, rw - 0.24, FIG_PAT)
s.add_text(rx + 0.22, 4.80, rw - 0.4, 0.42, [(f"In reality: stayed **{EX['actual_los']} days** vs a typical **{EX['p75_ruler']:.0f}**, then went to a **nursing home**.", 11.5, False, SLATE)])
md, mc = PAY["Medicaid"], PAY["Medicare"]
s.add_wp_card(
    rx, 5.42, rw, 1.36, "FAIRNESS CHECK BY INSURANCE", "",
    [(f"Medicaid has the most excess days (**{md['excess_per_100']:.0f}** per 100) but is caught less (**{md['recall_at_cutoff'] * 100:.1f}%** vs **{mc['recall_at_cutoff'] * 100:.1f}%** Medicare): half are under 50. Fix: nursing-home beds by insurance; checked monthly.", 11.0, False, SLATE)],
    kicker_col=AMBER, accent_left=AMBER,
)
s.add_wp_footer("Patient example: exact grouped Shapley values; the factors add up to the patient's score. Race and ethnicity are never model inputs.")
s.finish()

# -----------------------------------------------------------------------------
# 7 · Exploitation
# -----------------------------------------------------------------------------
s = deck.new_slide(7, notes=NOTES.get(7, ""))
s.add_wp_header(
    "7 · EXPLOITATION · WP4",
    "A 07:00 worklist inside the hospital record, tested in a 90-day pilot",
    "The model ranks; the case manager decides. Each claim is written back, so adoption is measured.",
)
lw_ = 7.45
shot_h = lw_ * 1300 / 3000
s.add_image(MX, 1.92, lw_, shot_h + 0.16, WORKLIST_PNG)
steps = [("06:00", "Data cut-off"), ("06:30", "Scoring"), ("07:00", "Worklist"), ("08:00", "Claim"), ("Monthly", "KPI report")]
yy = 1.92 + shot_h + 0.34
sw = (lw_ - 0.12 * 4) / 5
for i, (t, lab) in enumerate(steps):
    x = MX + i * (sw + 0.12)
    col = [SLATE, SLATE, BLUE, GREEN, TERRA][i]
    pill(s, x, yy, sw, t, col, CARD_BG, size=11, h=0.34)
    s.add_text(x, yy + 0.40, sw, 0.26, [(lab, 11, True, NAVY)], align="c")
s.add_text(MX, yy + 0.74, lw_, 0.30, [("Illustrative screen. No new app or login: a tab in the EHR case managers already use.", 10, False, MUTED)])

rx = MX + lw_ + 0.20
rw = CW - lw_ - 0.20
s.add_rect(rx, 1.92, rw, 4.86, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
s.add_text(rx + 0.22, 2.04, rw - 0.4, 0.26, [("ADOPTION · 90-DAY PILOT · 4 HUBS", 10.5, True, TERRA)])
ph = [("Days 1–45", "Connect & run silently", "Live diagnosis, note flags, bed feed. Data on time ≥ 99%, AUC ≥ 0.68", SLATE),
      ("Days 46–90", "Live vs control wards", "Measure days saved and bed reuse", BLUE)]
for i, (d, h, b, col) in enumerate(ph):
    y0 = 2.38 + i * 0.92
    pill(s, rx + 0.22, y0, 1.12, d, col, CARD_BG, size=9.5, h=0.28)
    s.add_text(rx + 1.44, y0 + 0.01, rw - 1.6, 0.26, [(h, 11.5, True, NAVY)])
    s.add_text(rx + 1.44, y0 + 0.30, rw - 1.6, 0.56, [(b, 10.0, False, SLATE)], line_mult=1.15)
s.add_line(rx + 0.22, 4.24, rx + rw - 0.22, 4.24, color=BORDER)
s.add_text(rx + 0.22, 4.34, rw - 0.4, 0.26, [("DAY-90 GATE · SCALE ONLY IF ALL PASS", 10.5, True, GREEN)])
gate = [("Claimed by 08:00", "≥ 75%"), ("Flags that are right", "≥ 42%"), ("Days saved per catch", "≥ 0.5"), ("Freed beds reused", "≥ 40%"), ("No insurance group under-flagged", "monthly")]
for i, (k, v) in enumerate(gate):
    y0 = 4.66 + i * 0.34
    s.add_text(rx + 0.22, y0, rw - 1.2, 0.28, [(k, 11.0, False, SLATE)])
    s.add_text(rx + rw - 1.0, y0, 0.78, 0.28, [(v, 11.0, True, NAVY)], align="r")
s.add_text(rx + 0.22, 6.42, rw - 0.4, 0.30, [("If it fails: improve or stop, never scale.", 10.5, True, TERRA)])
s.add_wp_footer("People side: 1-hour training, one champion per hub, “Not relevant” reasons reviewed monthly. Monitoring: data daily, adoption weekly, model, fairness & KPI monthly.")
s.finish()

# -----------------------------------------------------------------------------
# 8 · Impact & recommendation
# -----------------------------------------------------------------------------
s = deck.new_slide(8, notes=NOTES.get(8, ""))
s.add_wp_header(
    "8 · IMPACT & RECOMMENDATION",
    f"KPI from {BASE_KPI:.1f} to about 183: we recommend IMPROVE, not scale",
    "Impact measured on the WP1 KPI against its 2023 baseline (base case: 1 day saved per caught stay).",
)
lw_ = 5.20
s.add_image(MX, 1.92, lw_, 4.86, FIG_KPI)
rx = MX + lw_ + 0.20
rw = CW - lw_ - 0.20
s.add_rect(rx, 1.92, rw, 1.70, fill=NAVY, border=None, border_w=0, rounded=True)
s.add_text(rx + 0.24, 2.04, rw - 0.4, 0.26, [("RECOMMENDATION · IMPROVE", 10.5, True, PEACH)])
s.add_text(rx + 0.24, 2.34, rw - 0.4, 1.24, [
    ("Run the **90-day pilot in the 4 hubs** (76% of stays, 89% of excess days; model lift **+$2.1M–$3.3M** a year there), then scale to all 17 only if the gate passes.", 12.5, False, CREAM_BG),
    ("System-wide value if it works: **+$8.2M–$9.6M a year** (base case).", 12.5, False, PEACH)], line_mult=1.22)
hrows = [
    ["WP1 hypothesis", "Result"],
    ["H1 · ≥ 65% caught in the top 30%", "Not met: 39–43%"],
    ["H2 · post-hospital need is visible on Day 1", "Supported: 52.5% vs 29%"],
    ["H3 · hospital matters beyond patient mix", "Consistent: 18% of signal"],
    ["H4 · early planning saves enough days", "Open: the pilot measures it"],
]
hc = [[None, None] for _ in hrows]
hc[1][1], hc[2][1], hc[3][1], hc[4][1] = TERRA, GREEN, BLUE, AMBER
s.add_table(rx, 3.76, [rw - 2.55, 2.55], [0.38, 0.37, 0.37, 0.37, 0.37], hrows, font_size=10.8, cell_colors=hc, alignments=["l", "l"])
s.add_wp_card(
    rx, 5.74, rw, 1.04, "LIMITATIONS", "",
    [("Public data lacks Day-1 inputs · value depends on bed refill (**−$2.3M** if beds stay empty) · the KPI cannot see when a patient was medically ready to leave.", 10.8, False, SLATE)],
    kicker_col=TERRA, accent_left=TERRA,
)
s.add_wp_footer("Random 30% list: KPI 185.5 (+$5.05M). Model: 183.3–182.3 (+$8.2M–$9.6M a year). WP1 target 176.9 needs 65% caught.")
s.finish()

deck.close()
print("Saved", D.OUT_PPTX)
print("Saved", D.OUT_PDF)
