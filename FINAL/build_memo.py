#!/usr/bin/env python3
"""
Builds the executive memo FINAL/TEAM-MEMO.pdf (HTML/CSS + vector charts, printed by headless Chrome).

Model numbers are read from WP3/results/wp3_metrics.json and FINAL/results/*.json, so text, tables and charts agree.
Run after memo_checks.py, day1_model_explainability.py and pilot_power_check.py:
    python FINAL/build_memo.py        (needs matplotlib and Google Chrome)
"""
import base64
import io
import json
import re
import subprocess
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "TEAM-MEMO.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

M = json.loads((ROOT / "WP3/results/wp3_metrics.json").read_text())
C = json.loads((HERE / "results/memo_checks.json").read_text())
X = json.loads((HERE / "results/day1_model_explainability.json").read_text())
P = json.loads((HERE / "results/pilot_power.json").read_text())
T, V = C["test_2023"], C["validation_2019"]
LIVE, DIAG, RULE = T["day1_model"], T["with_diagnosis"], T["simple_rule"]
LH, L1 = LIVE["per_hospital"], LIVE["one_list"]
DH, D1 = DIAG["per_hospital"], DIAG["one_list"]
RH, R1 = RULE["per_hospital"], RULE["one_list"]
HUB, DHUB = LIVE["per_hospital_hubs_only"], DIAG["per_hospital_hubs_only"]
RAND, GOAL = M["random_30_benchmark"], M["wp1_h1_benchmark"]
E = M["econ"]
KPI0, KPIG = E["baseline_kpi_per_100"], E["wp1_year1_target_kpi_per_100"]
BASE, CASH, CONS, OPT = "Base (1.0d, 50%)", "Cash-Only (0% refill)", "Conservative (0.5d, 25%)", "Optimistic (1.5d, 75%)"

# ---------------------------------------------------------------- formatting
MINUS = "\u2212"
pct = lambda v, d=0: f"{100 * v:.{d}f}%"
num = lambda v: f"{v:,.0f}"


def musd(v, d=1, sign=True):
    v = v / 1e6
    s = f"{abs(v):.{d}f}"
    return (MINUS if v < 0 else "+" if sign else "") + f"${s}M"


rng = lambda a, b: f"{100 * a:.0f}–{100 * b:.0f}%"
plain = lambda v: musd(v, sign=False)
goal_kpi = lambda d: (KPI0 - d["kpi_after"]) / (KPI0 - KPIG)
goal_val = lambda d: d[f"net_{BASE}"] / GOAL["net"][BASE]
gross = lambda days, refill: days * (E["cash_per_day"] + refill * E["cap_per_refilled_day"])
per_caught = LH["flagged"] * 200 / LH["tp"]                                  # flag cost per stay caught
be_refill = (per_caught - E["cash_per_day"]) / E["cap_per_refilled_day"]      # break-even refill at 1 day saved
be_days = per_caught / gross(1, 0.5)                                         # break-even days at 50% refill
gate_flag_value = 0.42 * gross(0.5, 0.40)                                    # value per flag if every gate is just met
hub_prev = 18873 / 71754
gate_recall = 0.42 * 0.30 / hub_prev
hub_flags_day = HUB["flagged"] / 365
pilot_live_cost = hub_flags_day * 0.5 * 45 * 200
mc = lambda d: d["recall_by_payer"]["Medicare"]
md = lambda d: d["recall_by_payer"]["Medicaid"]
days_1 = P["day1_model"]["live_days_needed_for_1.0_day"]
days_05 = P["day1_model"]["live_days_needed_for_0.5_day"]
net400 = LH[f"net_{BASE}"] - LH["flagged"] * 200
share_goal = rng(goal_kpi(LH), goal_kpi(L1))
proof_cost = hub_flags_day * 0.5 * days_1 * 200
assert abs(hub_prev - M["pilot_4_hospitals"]["eval_lower_30"]["n_prolonged"] / M["pilot_4_hospitals"]["eval_lower_30"]["n"]) < 1e-9

# ---------------------------------------------------------------- charts
INK, MUTED, GRID, NEUT = "#17233F", "#5B6475", "#E3E1DA", "#B9B5A8"
RED, BLUE, NAVY = "#B8442A", "#1B6FB0", "#17233F"
plt.rcParams.update({"font.family": "Helvetica Neue", "font.size": 8.2, "svg.fonttype": "none", "text.color": INK,
                     "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8, "figure.facecolor": "none",
                     "axes.facecolor": "none", "xtick.major.size": 0, "ytick.major.size": 0})
esc = lambda s: s.replace("$", r"\$")


def svg(fig):
    b = io.StringIO()
    fig.savefig(b, format="svg", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    s = b.getvalue()
    s = s[s.index("<svg"):]
    tag = f"i{abs(hash(s)) % 10**8}"
    s = re.sub(r'id="([^"]+)"', lambda m: f'id="{tag}{m.group(1)}"', s)
    s = re.sub(r'url\(#([^)]+)\)', lambda m: f"url(#{tag}{m.group(1)})", s)
    s = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{tag}{m.group(1)}"', s)
    w = re.search(r'<svg[^>]*? width="([^"]+)"', s).group(1)
    return re.sub(r'(<svg[^>]*?) width="[^"]+"', r'\1 width="' + w + '" style="max-width:100%;height:auto"', re.sub(r'(<svg[^>]*?) height="[^"]+"', r"\1", s, count=1), count=1)


def fig_trend():
    fig, ax = plt.subplots(figsize=(3.75, 2.15))
    yr = [2016, 2017, 2018, 2019, 2020, 2021, 2023]
    fl = [103.4, 108.1, 112.1, 113.1, 127.3, 158.7, 192.5]
    ny = [104.3, 105.6, 98.4, 94.4, 116.0, 120.6, 128.9]
    ax.axvspan(2019.6, 2021.4, color="#F1EFE8", lw=0)
    ax.text(2020.5, 206, "COVID", ha="center", color=MUTED, fontsize=7.4)
    for v, c in [(ny, NEUT), (fl, RED)]:
        ax.plot(yr[:6], v[:6], color=c, lw=2, solid_capstyle="round")
        ax.plot(yr[5:], v[5:], color=c, lw=2, ls=(0, (1, 1.6)))
        ax.plot(yr, v, "o", ms=5, color=c, mec="white", mew=1.1)
    ax.text(2023.15, 192.5, "Finger Lakes\n192.5", va="center", fontweight="bold")
    ax.text(2023.15, 128.9, "Rest of NY\n128.9", va="center", color=MUTED)
    ax.text(2017, 117, "108.1", ha="center", fontweight="bold")
    ax.set_ylim(0, 215); ax.set_xlim(2015.7, 2023.2); ax.set_xticks([2016, 2017, 2019, 2021, 2023])
    ax.set_yticks([0, 50, 100, 150, 200]); ax.grid(axis="y", color=GRID, lw=0.7); ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    return svg(fig)


def hbars(ax, labels, vals, cols, fmt, bold=(), h=0.56, pad=0.0):
    y = list(range(len(vals)))[::-1]
    ax.barh(y, vals, height=h, color=cols, lw=0)
    for yy, v, i in zip(y, vals, range(len(vals))):
        ax.text(v + pad, yy, fmt(v), va="center", ha="left", fontweight="bold" if i in bold else "normal")
    ax.set_yticks(y, labels); ax.tick_params(axis="y", colors=INK); ax.set_xticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def fig_shares():
    fig, axes = plt.subplots(2, 1, figsize=(3.0, 2.15), gridspec_kw={"hspace": 0.62})
    for ax, t, a, b in [(axes[0], "Patients who need care after the hospital", 41, 74.8), (axes[1], "The 4 Rochester hub hospitals", 76, 89)]:
        hbars(ax, ["of stays", "of excess days"], [a, b], [NEUT, RED], lambda v: f"{v:.0f}%", bold=(1,), pad=1.5)
        ax.set_xlim(0, 112); ax.set_title(t, loc="left", fontsize=8.4, fontweight="bold", x=-0.34, pad=5)
    return svg(fig)


def fig_hubs():
    fig, ax = plt.subplots(figsize=(6.7, 2.05))
    order = [("Highland Hospital", "Highland"), ("The Unity Hospital of Rochester", "Unity"),
             ("Strong Memorial Hospital", "Strong Memorial"), ("Rochester General Hospital", "Rochester General")]
    w = 0.30
    for i, (k, n) in enumerate(order):
        r = P["hub_prolonged_rate"][k]
        ax.bar(i - w / 2 - 0.012, 100 * r["2023"], w, color=NEUT, lw=0)
        ax.bar(i + w / 2 + 0.012, 100 * r["one_list_flag_rate"], w, color=RED, lw=0)
        ax.text(i - w / 2, 100 * r["2023"] + 1.5, f"{100 * r['2023']:.0f}%", ha="center", bbox=dict(fc="white", ec="none", pad=0.8))
        ax.text(i + w / 2, 100 * r["one_list_flag_rate"] + 1.5, f"{100 * r['one_list_flag_rate']:.0f}%", ha="center", fontweight="bold")
    ax.axhline(30, color=MUTED, lw=1.1, ls=(0, (6, 4)), zorder=0)
    ax.text(3.52, 31.2, "30%: one list\nper hospital", color=MUTED, fontsize=7.6, va="bottom")
    ax.set_xticks(range(4), [n for _, n in order]); ax.tick_params(axis="x", colors=INK)
    ax.set_ylim(0, 74); ax.set_yticks([]); ax.spines["left"].set_visible(False); ax.set_xlim(-0.5, 4.1)
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=NEUT), plt.Rectangle((0, 0), 1, 1, color=RED)],
              ["Stays that were really long, 2023", "Patients flagged when all 17 hospitals share one list"],
              frameon=False, loc="upper right", bbox_to_anchor=(1.0, 1.12), fontsize=7.8, handlelength=0.9, handleheight=0.9)
    return svg(fig)


def fig_drivers():
    fig, ax = plt.subplots(figsize=(2.75, 1.95))
    g = X["global_groups"]
    lab = {"Hospital": "Hospital", "Arrival (emergency vs planned)": "Emergency or planned", "Insurance": "Insurance",
           "Age": "Age", "Home area & sex": "Home area and sex"}
    hbars(ax, [lab[r["group"]] for r in g], [r["share_pct"] for r in g], [RED, RED] + [NEUT] * 3, lambda v: f"{v:.0f}%", bold=(0, 1), pad=1)
    ax.set_xlim(0, 47)
    return svg(fig)


def fig_patient():
    fig, ax = plt.subplots(figsize=(3.1, 1.95))
    e = X["wp3_example_patient"]
    lab = {"Hospital": "Strong Memorial", "Home area & sex": "Home area and sex", "Age": "Age 70+", "Insurance": "Medicare",
           "Arrival (emergency vs planned)": "Emergency arrival"}
    rows = [("Average patient", 0, 100 * e["baseline_prob"], NEUT, f"{100 * e['baseline_prob']:.0f}%")]
    left = 100 * e["baseline_prob"]
    for c in e["contributions"]:
        rows.append((lab[c["group"]], left, c["delta_pp"], RED, f"+{c['delta_pp']:.1f}")); left += c["delta_pp"]
    rows.append(("This patient", 0, 100 * e["pred_prob"], NAVY, f"{100 * e['pred_prob']:.0f}%"))
    y = list(range(len(rows)))[::-1]
    for yy, (n, l, w, c, t) in zip(y, rows):
        ax.barh(yy, w, left=l, height=0.6, color=c, lw=0)
        ax.text(l + w + 0.6, yy, t, va="center", fontweight="bold" if c != RED else "normal")
    ax.set_yticks(y, [r[0] for r in rows]); ax.tick_params(axis="y", colors=INK); ax.set_xticks([]); ax.set_xlim(0, 33)
    for s in ax.spines.values():
        s.set_visible(False)
    return svg(fig)


def fig_scenarios():
    fig, ax = plt.subplots(figsize=(3.55, 1.6))
    rows = [("Cash only", CASH), ("Conservative", CONS), ("Base case", BASE), ("Optimistic", OPT)]
    y = [3, 2, 1, 0]
    for yy, (n, k) in zip(y, rows):
        v = LH[f"net_{k}"] / 1e6
        ax.barh(yy, v, height=0.56, color=RED if v < 0 else NAVY if k == BASE else NEUT, lw=0)
        ax.text(max(v, 0) + 0.5, yy, musd(v * 1e6).replace("$", r"\$"), va="center", fontweight="bold" if k == BASE else "normal")
    ax.axvline(0, color=MUTED, lw=0.8); ax.set_yticks(y, [r[0] for r in rows]); ax.tick_params(axis="y", colors=INK, pad=2)
    ax.set_xticks([]); ax.set_xlim(-3.2, 27)
    for s in ax.spines.values():
        s.set_visible(False)
    return svg(fig)


def fig_fair():
    fig, ax = plt.subplots(figsize=(3.0, 1.75))
    w = 0.32
    for i, (n, d) in enumerate([("Simple rule", RH), ("Live model", LH), ("With diagnosis", DH)]):
        for off, v, c in [(-w / 2 - 0.012, mc(d), NEUT), (w / 2 + 0.012, md(d), RED)]:
            ax.bar(i + off, 100 * v, w, color=c, lw=0)
            ax.text(i + off, 100 * v + 1.2, f"{100 * v:.0f}%", ha="center", fontweight="bold" if c == RED else "normal")
    ax.set_xticks(range(3), ["Simple rule", "Live model", "With diagnosis"]); ax.tick_params(axis="x", colors=INK)
    ax.set_yticks([]); ax.set_ylim(0, 70); ax.spines["left"].set_visible(False)
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=NEUT), plt.Rectangle((0, 0), 1, 1, color=RED)], ["Medicare", "Medicaid"],
              frameon=False, loc="upper left", ncol=2, fontsize=7.8, handlelength=0.9, handleheight=0.9, bbox_to_anchor=(-0.03, 1.1))
    return svg(fig)


def fig_kpi():
    fig, ax = plt.subplots(figsize=(6.7, 1.55))
    rows = [("Random 30% list", RAND["post_kpi_base"], NEUT), ("Live model, one list per hospital", LH["kpi_after"], RED),
            ("Live model, one list for all 17", L1["kpi_after"], RED), ("With diagnosis, one list per hospital", DH["kpi_after"], BLUE),
            ("WP1 goal (65% caught)", KPIG, NAVY)]
    y = list(range(5))[::-1]
    for yy, (n, k, c) in zip(y, rows):
        ax.barh(yy, KPI0 - k, height=0.58, color=c, lw=0)
        ax.text(KPI0 - k + 0.2, yy, f"{MINUS}{KPI0 - k:.1f}", va="center", fontweight="bold")
        ax.text(19.4, yy, f"{k:.1f}", va="center", ha="right")
    ax.text(19.4, 4.75, "KPI after", ha="right", color=MUTED, fontsize=7.6)
    ax.set_yticks(y, [r[0] for r in rows]); ax.tick_params(axis="y", colors=INK); ax.set_xticks([]); ax.set_xlim(0, 19.5)
    for s in ax.spines.values():
        s.set_visible(False)
    return svg(fig)


def img(path, alt):
    return f'<img alt="{alt}" src="data:image/png;base64,{base64.b64encode(Path(path).read_bytes()).decode()}">'


def table(head, rows, cls="", align=None):
    al = align or ["l"] * len(head)
    h = "".join(f'<th class="{a}">{c}</th>' for c, a in zip(head, al))
    b = ""
    for r in rows:
        k = ""
        if isinstance(r, tuple):
            k, r = r
        if k == "sub":
            b += f'<tr><td class="grp" colspan="{len(head)}">{r[0]}</td></tr>'
            continue
        b += f'<tr class="{k}">' + "".join(f'<td class="{a}">{c}</td>' for c, a in zip(r, al)) + "</tr>"
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def fig(body, cap, cls=""):
    fig.n += 1
    return f'<figure class="{cls}">{body}<figcaption><b>Figure {fig.n}.</b> {cap}</figcaption></figure>'


fig.n = 0

CSS = """
@page { size: A4; margin: 19mm 19mm 18mm 19mm;
  @top-left { content: "Day-1 discharge planning · Executive memo"; font: 7.6pt "Helvetica Neue"; color: #5B6475; }
  @top-right { content: "Team E"; font: 7.6pt "Helvetica Neue"; color: #5B6475; }
  @bottom-right { content: counter(page); font: 8pt "Helvetica Neue"; color: #5B6475; } }
@page cover { margin: 0; @top-left { content: none } @top-right { content: none } @bottom-right { content: none } }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font: 9.7pt/1.46 "Helvetica Neue", Arial, sans-serif; color: #17233F; }
p { margin: 0 0 2.5mm; } ul, ol { margin: 0 0 2.8mm; padding-left: 5mm; } li { margin-bottom: 1mm; }
h1 { font: 700 20pt/1.18 Georgia, serif; margin: 0 0 1.5mm; break-before: page; }
h1 + .lead { font-size: 11pt; line-height: 1.42; color: #3E4860; margin-bottom: 4.5mm; }
h2 { font: 700 12.4pt/1.25 Georgia, serif; margin: 5mm 0 1.8mm; break-after: avoid; }
.kick { color: #B8442A; font-weight: 700; font-size: 8.4pt; }
table { width: 100%; border-collapse: collapse; font-size: 8.5pt; line-height: 1.34; margin: 0.8mm 0 3.6mm; break-inside: avoid; }
th { text-align: left; font-weight: 700; border-bottom: 1.1pt solid #17233F; padding: 1.1mm 2mm 1.1mm 0; vertical-align: bottom; }
td { border-bottom: .5pt solid #DAD7CD; padding: 1.15mm 2mm 1.15mm 0; vertical-align: top; }
th.r, td.r { text-align: right; white-space: nowrap; } td.nw { white-space: nowrap; }
td.grp { padding-top: 2.4mm; } table.res th:first-child { width: 27%; } table.res th.r { white-space: normal; } table.tl td:first-child { white-space: nowrap; } table.long th:first-child { width: 28%; } tr.hi td { background: #F9ECE7; font-weight: 700; } tr.hi td:first-child, tr.tot td:first-child { padding-left: 1.4mm; } tr.tot td { font-weight: 700; border-top: 1pt solid #17233F; }
figure { margin: 1.2mm 0 3.8mm; break-inside: avoid; } figcaption { font-size: 8.1pt; line-height: 1.36; color: #5B6475; margin-top: 1.2mm; } figcaption b { color: #17233F; }
figure img { width: 100%; display: block; border: .5pt solid #DAD7CD; }
figure svg { display: block; }
.two { display: grid; grid-template-columns: 1.22fr 1fr; gap: 7mm; align-items: end; } .two.eq { grid-template-columns: 1fr 1.12fr; }
.two h3 { font-size: 8.8pt; margin: 0 0 1mm; } .side { display: grid; grid-template-columns: 1fr 1fr; gap: 7mm; align-items: start; }
.note { background: #F4F2EB; padding: 2.8mm 3.6mm; margin: 1mm 0 4mm; break-inside: avoid; } .note p:last-child { margin: 0; }
.nums { display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1.1pt solid #17233F; border-bottom: .5pt solid #DAD7CD; margin: 1mm 0 4.2mm; }
.nums div { padding: 2.2mm 3mm 2.4mm 0; font-size: 8.3pt; line-height: 1.34; color: #3E4860; } .nums b { display: block; font: 700 17pt/1.15 Georgia, serif; color: #17233F; margin-bottom: .8mm; }
.cover { page: cover; height: 297mm; overflow: hidden; padding: 34mm 24mm 22mm; background: #17233F; color: #fff; display: flex; flex-direction: column; }
.cover .t { font: 700 33pt/1.13 Georgia, serif; margin: 46mm 0 6mm; } .cover .s { font-size: 13.5pt; line-height: 1.45; color: #D5DAE6; max-width: 140mm; }
.cover .b { margin-top: auto; font-size: 10.5pt; line-height: 1.6; color: #D5DAE6; } .cover .n { font: 700 18pt/1.4 Georgia, serif; color: #fff; margin: 1.5mm 0 9mm; }
.arch { display: grid; grid-template-columns: 1fr 15mm 1fr; font-size: 8.1pt; line-height: 1.34; }
.zone { border: .8pt solid #17233F; padding: 2.4mm 3mm; } .zone h3 { margin: 0 0 1.4mm; font-size: 8.8pt; } .zone.c { border-color: #1B6FB0; }
.st { display: grid; grid-template-columns: 10mm 1fr; padding: 1.15mm 0; border-top: .5pt solid #DAD7CD; } .st b { font-variant-numeric: tabular-nums; }
.wall { display: flex; flex-direction: column; justify-content: space-evenly; text-align: center; font-size: 7.4pt; line-height: 1.25; color: #5B6475; } .wall i { font-style: normal; display: block; font-size: 13pt; line-height: 1; color: #17233F; }
.star { display: grid; grid-template-columns: 1fr 1.7fr 1.7fr 1fr; gap: 2.4mm; font-size: 7.9pt; line-height: 1.34; }
.star div { border: .6pt solid #B9B5A8; padding: 1.8mm 2.2mm; } .star .f { border: 1.1pt solid #B8442A; grid-row: span 2; } .star b { display: block; font-size: 8.3pt; } 
.annex h2 { margin-top: 4.4mm; } .annex table { font-size: 7.9pt; } .annex tr { break-inside: avoid; } .annex table.long { break-inside: auto; }
code { font: 8.1pt Menlo, monospace; } td code { font-size: 7.3pt; } a { color: inherit; text-decoration: none; border-bottom: .5pt solid #B9B5A8; overflow-wrap: anywhere; }
"""

# ================================================================= content
cover = """<section class="cover"><div>Data Analysis · Universidad Politécnica de Madrid<br>Executive memo</div>
<div class="t">Plan the discharge<br>on Day 1</div>
<div class="s">How a daily risk list can shorten long hospital stays in the 17 Finger Lakes hospitals, what it is worth, and what must be proved before it is rolled out</div>
<div class="b">Team E<div class="n">Andrea Brugnera<br>Jin fa Zheng</div>For the Director of Patient Flow and the Head of Case Management<br>December 2026</div></section>"""

summary = f"""
<h1>Executive summary</h1>
<p class="lead">Fund a pilot in four Rochester hospitals. Do not roll out to all 17 yet. A daily risk list pays for itself if freed beds are used again, but our model reaches a little over half of its goal, and the days it saves are still an assumption.</p>

<h2>The problem</h2>
<p>US hospitals are paid a fixed amount per admission, not per day. A patient who stays longer than normal for their illness brings no extra payment, uses staff time and holds a bed that someone else needs. In older patients, more days in bed also bring risks such as infection, confusion and loss of strength. In 2023 the 17 Finger Lakes hospitals had <b>181,460 excess bed-days</b>, or <b>192.8 per 100 admissions</b>. That is 78% more than in 2017 and the highest of New York's eight regions.</p>
<p>Three quarters of those days belong to patients who leave for a nursing home, rehab, home care or hospice. This care takes days to arrange. The pattern suggests that arranging it starts too late.</p>

<h2>What we propose</h2>
<p>Every morning at 07:00, each hospital's case managers open a list of the <b>30% of new patients most likely to stay too long</b>, with the reasons and a suggested first step. They start the nursing-home request, the family meeting or the home-care set-up on Day 1 instead of near discharge.</p>

<h2>What we did</h2>
<p>We measured the problem on 6.2 million public hospital records, designed the data pipeline that would deliver the list, trained a model on 2018–2019 and tested it on 94,132 stays from 2023. We then designed the screens, the pilot and the monitoring.</p>

<h2>What we found</h2>
<div class="nums">
<div><b>{rng(LH['recall'], L1['recall'])}</b>of long stays are on the list. A random list catches 30%. Our goal was 65%.</div>
<div><b>{LH['kpi_after']:.1f}</b>excess days per 100 admissions, down from 192.8. The goal was 176.9.</div>
<div><b>{musd(LH[f'net_{BASE}'])}</b>net value a year in the base case, with one list per hospital.</div>
<div><b>{musd(LH[f'net_{CASH}'])}</b>a year if the freed beds stay empty.</div>
</div>
<ul>
<li><b>We reach {share_goal} of the KPI goal.</b> The lower figure is for one list per hospital, which is how the list would be used. The higher one is for a single list across all 17 hospitals, the figure we presented on 17 December ({plain(L1[f'net_{BASE}'])} a year).</li>
<li><b>Missing data explains part of the gap.</b> Public records do not contain what the hospital knows on the first morning: the emergency diagnosis, whether the patient lives alone, or whether they have been admitted before. Adding a diagnosis raises the catch rate from {pct(LH['recall'])} to {pct(DH['recall'])}.</li>
<li><b>The model is not yet fair enough.</b> With one list per hospital it catches {pct(md(LH))} of long stays among Medicaid patients and {pct(mc(LH))} among Medicare patients. With a diagnosis these become {pct(md(DH))} and {pct(mc(DH))}.</li>
</ul>

<h2 style="break-before:page; margin-top:0">What it is worth</h2>
<p>The value depends on two numbers that nobody has measured in these hospitals: how many days early planning saves, and how many freed beds are used again. The table uses one list per hospital.</p>
{table(["Net value a year", "Days saved per<br>long stay caught", "Freed beds<br>refilled", "Live<br>model", "With a<br>diagnosis"], [
    ["Cash only", "1.0", "0%", musd(LH[f"net_{CASH}"]), musd(DH[f"net_{CASH}"])],
    ["Conservative", "0.5", "25%", musd(LH[f"net_{CONS}"]), musd(DH[f"net_{CONS}"])],
    ("hi", ["Base case", "1.0", "50%", musd(LH[f"net_{BASE}"]), musd(DH[f"net_{BASE}"])]),
    ["Optimistic", "1.5", "75%", musd(LH[f"net_{OPT}"]), musd(DH[f"net_{OPT}"])],
], align=["l", "r", "r", "r", "r"])}
<p>With one day saved, the programme pays for itself when {pct(be_refill)} of the freed days are used again. Most of the value comes from planning early at all: even a random list would earn {plain(RAND['net'][BASE])} in the base case. The model adds {plain(LH[f'lift_{BASE}'])}.</p>

<h2>What we recommend</h2>
<p>Improve the model, then prove the value, in that order:</p>
<ol>
<li><b>Days 1–45, silent test in four hospitals.</b> Connect the missing data, starting with the emergency diagnosis. Retrain on recent years. Nobody sees the scores.</li>
<li><b>Days 46–90, live test.</b> Half of the wards use the list and half work as today. On Day 90 the owners decide whether to continue, using checks on data, use, accuracy, fairness and safety.</li>
<li><b>About nine months of live use.</b> This is how long it takes to show reliably that one day per stay is saved. Only then decide on all 17 hospitals.</li>
</ol>

<h2>What we ask for</h2>
<p>We need a decision from both owners on three things: access to the Day-1 data in the four hospitals; about <b>${pilot_live_cost / 1e3:.0f},000 of case-manager time</b> for the 45 live days ({hub_flags_day:.0f} flags a day, half of them acted on, $200 each); and an agreement that the list stops if a check fails. If the pilot passes on Day 90, the nine months of proof bring the total to about <b>${proof_cost / 1e6:.1f}M</b> of case-manager time. Cloud running costs are small, about $100 a month. Connecting to the hospital record system is a separate one-off cost that must be quoted before the start.</p>
"""

ch1 = f"""
<div class="kick" style="break-before:page">Chapter 1 · Business case (WP1)</div>
<h1 style="break-before:avoid">Long stays block beds, and planning seems to start too late</h1>
<p class="lead">One decision, one KPI, and a clear place to start.</p>

<h2>Who has the problem and how they work today</h2>
<p>Case managers are nurses and social workers who arrange what happens after the hospital: a nursing-home place, rehab, home care, the insurance approval and the talk with the family. They cannot follow every patient closely, so attention goes to the patients whose discharge is near. If a nursing-home place is needed, the search starts when the patient is almost ready to leave, and the patient waits in a hospital bed.</p>
<p>We infer this from the pattern of the data. Public records do not show when planning starts, so the pilot must confirm it.</p>

<h2>The decision, its owners and its levers</h2>
{table(["", ""], [
    ["<b>Question</b>", "Which new patients will probably stay too long, and can we act early enough to shorten the stay?"],
    ["<b>Decision</b>", "At 07:00 on the first morning, flag the 30% of new patients at highest risk and start discharge planning that day."],
    ["<b>Owners</b>", "The <b>Director of Patient Flow</b> owns the beds and the KPI. The <b>Head of Case Management</b> owns the team that acts."],
    ["<b>Levers</b>", "<b>When</b> planning starts, <b>who</b> is flagged, <b>where</b> we begin, and <b>what</b> is done: nursing-home or rehab request, family meeting, home-care set-up."],
], "noh")}
<p><b>Why 30%?</b> It gives about 77 patients a day, or fewer than two per case manager if the 17 hospitals have about 45 of them (our assumption). It is also slightly more than the 24.4% of stays that run long, so a perfect list would have room for all of them. A 10% list catches only 18% of long stays even with a diagnosis. A 50% list means about 129 patients a day.</p>

<h2>One KPI: excess bed-days per 100 admissions</h2>
<p>An excess day is a day beyond the <b>75th percentile of stays in New York in 2017 for the same diagnosis group and severity</b>. If that limit is 3 days and a patient stays 5, there are 2 excess days. If the limit is 10 and the patient stays 9, there are none.</p>
<ul>
<li><b>The 2017 ruler never changes</b> (1,020 combinations of diagnosis and severity), so each year is measured in the same way.</li>
<li><b>Baseline 2023: 192.8.</b> That is 181,460 excess days over 94,132 admissions. The average long stay runs 7.9 days over its limit.</li>
<li><b>Not counted:</b> patients who died or moved to another acute hospital, because there was no discharge to plan. The model still scores them, since nobody knows this on Day 1.</li>
</ul>

<h2>What the data shows</h2>
<ul>
<li><b>Care after the hospital drives it.</b> Patients who go to a nursing home have 515 excess days per 100 stays, 6.6 times those who go home without help.</li>
<li><b>Four hospitals hold most of it.</b> Strong Memorial, Rochester General, Unity and Highland have 76% of stays and 89% of excess days.</li>
<li><b>Thirty of 272 diagnosis groups hold 53% of it.</b> Severe infections, heart failure, major lung infections, dementia and stroke lead the list.</li>
<li><b>Part of the risk is visible on arrival.</b> Emergency and urgent admissions have 207–258 excess days per 100, against 81 for planned ones. Medicaid (212) and Medicare (205) are far above private insurance (114).</li>
</ul>
{fig(f'<div class="two"><div><h3>Excess bed-days per 100 admissions</h3>{fig_trend()}</div><div>{fig_shares()}</div></div>',
     "The problem grew after COVID (left; stays whose diagnosis code existed in 2017; 2022 was not downloaded). It is concentrated in patients who need care after the hospital and in four hospitals (right; 2023).")}
<p><b>Not every excess day can be avoided.</b> Even at its own 2017 rate, the system would have about 101,700 excess days a year. The part above that level is about 79,700 days, or <b>218 beds every day</b>. Our list would free about {LH['tp'] / 365:.0f} of these beds in the base case. It is a first step and does not solve the whole problem.</p>

<h2>What a saved day is worth</h2>
<ul>
<li><b>$375 in cash.</b> Only the variable part of a $2,344 hospital day disappears when a day is avoided. We use 16%, because a well-known study found that 84% of hospital costs are fixed [1].</li>
<li><b>$2,359 in capacity,</b> but only if another paying patient uses the bed.</li>
<li><b>$200 per flagged patient,</b> about three hours of case-manager time (our assumption). For 28,240 flags a year this is <b>$5.65M</b>, the main cost of the programme.</li>
</ul>
<p>In WP1 we assumed that the list would catch 65% of long stays. That gave the target KPI of 176.9 and a base-case value of {plain(GOAL['net'][BASE])} a year. The 65% was a target we set to size the opportunity. It was not derived from data, and the model does not reach it.</p>

<h2>Our four hypotheses, updated</h2>
{table(["Hypothesis", "Result"], [
    ["<b>H1.</b> Day-1 data catches at least 65% of long stays in the top 30%", f"<b>Not met.</b> {rng(LH['recall'], L1['recall'])} with Day-1 data, {rng(DH['recall'], D1['recall'])} with a diagnosis"],
    ["<b>H2.</b> The need for care after the hospital can be seen on Day 1", f"<b>Partly supported.</b> {pct(M['lower_bound_admin']['test']['post_acute_rate_flagged'])} of flagged patients need it, against {pct(M['lower_bound_admin']['test']['post_acute_rate_unflagged'])} of the others"],
    ["<b>H3.</b> Hospitals differ because of how they work, beyond their patient mix", "<b>Consistent, not proved.</b> The hospital is the strongest driver of the live model, but it can also reflect harder cases"],
    ["<b>H4.</b> Early planning saves enough days to pay for itself", f"<b>Open.</b> Break-even needs {be_days:.2f} days per long stay caught if half of the beds are refilled. The pilot measures it"],
])}
"""

arch = """<div class="arch"><div class="zone"><h3>Inside the hospitals: names stay here</h3>
<div class="st"><b>06:00</b><span><b>Extract.</b> Admissions, emergency department, nursing notes</span></div>
<div class="st"><b>06:05</b><span><b>Hide identity.</b> Names become a keyed code; notes become yes/no flags</span></div>
<div class="st"><b>07:00</b><span><b>Show the list.</b> PostgreSQL adds names again; a tab in the record system</span></div>
<div class="st"><b>08:00</b><span><b>Claim.</b> Each click is saved and sent back at night</span></div>
<div class="st"><b>Night</b><span><b>Final codes.</b> Diagnosis, length of stay and cost of finished stays</span></div></div>
<div class="wall"><span>codes and flags<i>→</i></span><span>risk scores<i>←</i></span><span>final stays, clicks<i>→</i></span></div>
<div class="zone c"><h3>Cloud (AWS): coded data only</h3>
<div class="st"><b>06:15</b><span><b>Store and clean.</b> S3 files: raw, clean, star schema</span></div>
<div class="st"><b>06:25</b><span><b>Four checks.</b> If one fails, no new list is published</span></div>
<div class="st"><b>06:30</b><span><b>Score.</b> About 275 patients in 18 ms, ranked per hospital</span></div>
<div class="st"><b>Month</b><span><b>KPI report.</b> Small database and dashboard</span></div>
<div class="st"><b>Year</b><span><b>Retrain.</b> 224,000 stays in 7 seconds</span></div></div></div>"""

star = """<div class="star"><div><b>DIM_FACILITY</b>hospital, region</div>
<div class="f"><b>FCT_DAY1_WORKLIST</b>One row per new admission.<br>Arrival, insurance, working diagnosis, lives alone, came from a nursing home, open beds, <b style="display:inline;font-size:inherit">risk score, rank in the hospital, claim status</b></div>
<div class="f"><b>FCT_COMPLETED_STAY</b>One row per finished stay.<br>Final diagnosis, days, 2017 limit, <b style="display:inline;font-size:inherit">excess days</b>, destination, cost, planned on Day 1 or not</div>
<div><b>DIM_DRG_RULER</b>frozen 2017 limits (1,020)</div><div><b>DIM_PATIENT</b>coded ID, age group, sex, area</div><div><b>DIM_DATE</b>calendar</div></div>"""

ch2 = f"""
<div class="kick" style="break-before:page">Chapter 2 · Data engineering (WP2)</div>
<h1 style="break-before:avoid">One batch each morning is enough</h1>
<p class="lead">The decision is made once a day, so the pipeline runs once a day. Names never leave the hospital.</p>

<h2>Why public data cannot run the list</h2>
<p>We used <b>SPARCS</b>, New York State's public record of hospital stays, to measure the problem and train a first model. It cannot produce a morning list, because it is written after discharge. It has no patient identifier, no dates, no first diagnosis and no social information. The live system must read the hospitals' own data.</p>
{table(["Source", "What it gives us", "When"], [
    ["Admissions system (ADT)", "Age, insurance, hospital, ward, admission type and time", "06:00"],
    ["Emergency department system", "Arrival, urgency, <b>working diagnosis</b>", "06:00"],
    ["Nursing intake notes", "<b>Lives alone; came from a nursing home</b>", "06:00"],
    ["Patient index", "<b>Past admissions</b> in the 17 hospitals", "06:00"],
    ["Nursing homes", "<b>Open beds</b>, and the insurance they accept", "Daily, agreed directly"],
    ["Coding and billing", "Final diagnosis, severity, days, cost. Never used to score", "Nightly"],
    ["SPARCS and Census", "2017 ruler, history, area deprivation", "Yearly"],
])}
<p><b>A correction on nursing-home beds.</b> We had planned to read open beds every day from the state's public census. That file holds weekly counts, is published monthly and says nothing about insurance [4]. It can show trends but not today's places. The hubs' placement teams must collect the list directly from the nursing homes they work with.</p>

<h2>Architecture</h2>
{fig(arch, "The daily pipeline. The morning path produces the list. The nightly path brings back the final result of each stay, which feeds the KPI and the next training.")}

<h2>From raw messages to a table we can trust (ETL)</h2>
<ol>
<li><b>One patient, one code.</b> Records of the same person in different hospitals are linked, then the identity is replaced by a code.</li>
<li><b>Two snapshots of each stay.</b> We keep what was known at 06:00 on Day 1 and, separately, the final state. The model only ever sees the first.</li>
<li><b>Same words everywhere.</b> Insurance names are mapped to ten categories, and notes become flags. "Does <u>not</u> live alone" must give "no".</li>
<li><b>WP1 scope.</b> Adult medical and surgical stays. Newborns, maternity, psychiatry, substance use and rehab are out.</li>
<li><b>Missing values stay visible.</b> An unknown insurance is marked "pending". Dropping the row would remove a real patient from the list.</li>
</ol>
{table(["Field", "Raw", "Clean"], [
    ["Patient", "record number SMH-8841", "patient code pat_4c12"],
    ["Insurance", "\"&nbsp;excellus medicaid pending&nbsp;\"", "Medicaid"],
    ["Nursing note", "\"lives alone on 2nd fl, denies prior SNF\"", "lives alone: yes; came from a nursing home: no"],
    ["Length of stay", "\"120 +\", limit 6 days", "120 days, capped: yes, 114 excess days"],
])}

<h2>Data model</h2>
{fig(star, "The curated tables. Both fact tables (red) share the stay identifier, so we can compare what we predicted, what the case manager did and how long the patient really stayed. The data dictionary is in Annex B.")}

<h2>Quality: four checks before each list</h2>
{table(["Check", "Rule"], [
    ["Unique", "One row per stay; one limit per diagnosis and severity"],
    ["Complete", "Hospital, admission time, age and admission type are present; an alert if a hospital sends no admissions"],
    ["Valid", "Only known codes, and <b>nothing recorded after 06:00</b>"],
    ["Fresh", "The latest admission from the main emergency departments is no older than 05:30"],
])}
<p>If a check fails, the previous day's list stays visible with a warning and the data team is called. Case managers then work as they do today.</p>

<h2>Governance</h2>
{table(["Topic", "Rule"], [
    ["Ownership", "The two decision owners own the list and its use. The data team owns the pipeline. Any change of model needs their joint approval."],
    ["Privacy", "Names, record numbers and note text stay on-site. The code is made with a secret key (HMAC) that only the hospitals hold, because a plain hash of a record number can be guessed."],
    ["Law", "Coded data with admission times can still be protected health information under HIPAA. The cloud is therefore covered by a <b>business associate agreement</b> with AWS, encryption and access logs [2]."],
    ["Access", "Case managers see their own hospital. Analysts see coded data. Race and ethnicity are used only to check fairness, never to score."],
    ["Traceability", "Each score is stored with its model version and data snapshot, so any flag can be explained later."],
    ["Retention", "Raw data moves to low-cost archive storage after 90 days and is kept for seven years. New York requires at least six for medical records [3]."],
])}

<h2>Choices and the alternatives we rejected</h2>
{table(["We chose", "Instead of", "Because"], [
    ["One 06:00 batch", "Streaming with Kafka, live alerts", "The batch already contains the night's admissions. Streaming would add cost and change no decision. Alerts tire people"],
    ["Hospital + cloud", "All in the cloud", "Identities need not leave the hospital"],
    ["Hospital + cloud", "All on-site", "The hospitals need one shared place for the KPI and training. A central on-site server would also work, but one hospital would have to run it for all"],
    ["One small container (Polars, scikit-learn)", "A Spark cluster", "A day scores in 18 ms. All of New York retrains in 96 seconds on one processor"],
    ["Small PostgreSQL database", "Redshift warehouse", "About 100,000 stays a year do not need a warehouse"],
    ["A simple scheduler", "Airflow", "There are only three jobs: morning, night and month"],
])}
<p>Our WP2 design included Kafka, Redshift and Airflow at $600–900 a month. We removed them once WP3 showed how light the daily job is.</p>

<div class="side"><div>
<h2>Running cost</h2>
{table(["Item (estimate, list prices)", "A month"], [
    ["Storage", "&lt; $5"], ["Container, about 15 minutes a day", "$5"], ["Small database and dashboard", "$45"],
    ["Secure link to the hospitals", "$36"], ["Logs and alerts", "$10"], ("tot", ["Cloud total", "about $100"])], align=["l", "r"])}
</div><div>
<h2>What this does not include</h2>
<p>The connection to the record system, the legal agreements, the hospitals' own servers and the people who maintain the pipeline. These are likely to cost far more than the cloud and must be quoted before the pilot. Case-manager time, at $5.65M a year for all 17 hospitals, remains the main cost.</p>
</div></div>

<h2>Limits</h2>
<ul>
<li>We assume that 15–20% of first diagnoses change later. Patients are scored again on Day 3 if the diagnosis changes or they move to intensive care.</li>
<li>Notes for patients admitted just before 06:00 may be missing. The model must accept gaps.</li>
<li>The 17 hospitals are not one organisation. Strong Memorial and Highland belong to UR Medicine; Rochester General and Unity belong to Rochester Regional Health. We treat them as one system to have one owner and one KPI. In practice each group must sign its own data agreement.</li>
</ul>
"""

r = lambda n, d, s="": (s, [n, pct(d["recall"], 1), pct(d["precision"], 1), pct(d["excess_capture"], 1), f"{d['kpi_after']:.1f}", musd(d[f"lift_{BASE}"]), musd(d[f"net_{BASE}"])])
sub = lambda t: ("sub", [f"<b>{t}</b>"])
ci1, ciH = C["model_minus_rule_95ci_2023"]["one_list"], C["model_minus_rule_95ci_2023"]["per_hospital"]
ex = X["wp3_example_patient"]

ch3 = f"""
<div class="kick" style="break-before:page">Chapter 3 · Data science (WP3)</div>
<h1 style="break-before:avoid">A useful ranking, limited by what we know on Day 1</h1>
<p class="lead">The live model beats a random list clearly and a simple rule narrowly. It does not reach our 65% goal. Better Day-1 data matters more than a better algorithm.</p>

<h2>What the model predicts, and how we tested it</h2>
<p>The model answers a yes/no question: will this stay run past its 2017 limit? In 2023 the answer was yes for 24.4% of stays. It then ranks patients by risk, and the top 30% go on the list. We always tested on a later year than we trained on, as in real use.</p>
{table(["Step", "Year", "Stays"], [
    ["Train the candidates", "2018", "111,559"], ["Choose the model", "2019", "107,157"],
    ["Train the chosen model again", "2018 + 2019", "223,694"], ("hi", ["Final test", "2023", "94,132"])], align=["l", "l", "r"])}
<p>We left out 2020–2022 because of COVID. We did not use random cross-validation, because mixing years would let the model learn from the future.</p>

<h2>Features: only what is known at admission</h2>
<ul>
<li><b>The live model uses eight fields:</b> hospital, admission type, arrival through the emergency department, insurance, age group, sex, home area (3-digit zip) and a flag for a missing zip.</li>
<li><b>Left out because they are known too late:</b> length of stay, destination, cost, procedures. Using them would give a good score in the test and a useless model on the ward.</li>
<li><b>A second version adds diagnosis and severity</b> (13 fields). Public data only has the diagnosis coded after discharge, which includes complications during the stay. We therefore read this version as a <b>ceiling</b> for what an emergency diagnosis could add.</li>
</ul>

<h2>Choosing the technique</h2>
{table(["Candidate, 2019 validation, one list", "Ranking quality (AUC)", "Long stays caught"], [
    ["Random list", "0.500", "30.0%"], ["Simple rule from WP1", "0.593", "38.7%"], ["Logistic regression, with diagnosis", "0.649", "46.1%"],
    ["Random forest, with diagnosis", "0.661", "46.6%"], ("hi", ["Gradient boosting, with diagnosis", "0.680", "48.9%"]),
    ["Gradient boosting, Day-1 data only", f"{V['auc']['day1_model']:.3f}", pct(V["day1_model"]["one_list"]["recall"], 1)]], align=["l", "r", "r"])}
<p>AUC is the chance that the model ranks a long stay above a normal one: 0.5 is a coin flip and 1.0 is perfect. <b>Gradient boosting</b> ranked best on 2019, handles hospital and diagnosis codes directly and trains in seconds. We rejected <b>predicting the number of days</b>, because a few 100-day stays dominate the error, and <b>clustering</b>, because it does not rank risk. On 2023, random forest and gradient boosting tied at 0.641. This suggests that the limit is the data and not the algorithm.</p>

<h2>Results on 2023</h2>
{table(["Top 30% of patients", "Long stays caught", "Flags that are right", "Excess days covered", "KPI after", "Gain over random", "Net value a year"], [
    ["Random list", "30.0%", "24.4%", "30.0%", f"{RAND['post_kpi_base']:.1f}", "–", musd(RAND["net"][BASE])],
    sub("One list per hospital (how it would run)"),
    r("Simple rule", RH), r("Live model", LH, "hi"), r("With diagnosis (ceiling)", DH),
    sub("One list for all 17 hospitals (as presented)"),
    r("Simple rule", R1), r("Live model", L1), r("With diagnosis (ceiling)", D1),
    ("tot", ["WP1 goal", "65.0%", pct(GOAL["precision"], 1), "–", f"{KPIG:.1f}", musd(GOAL["lift_over_random"][BASE]), musd(GOAL["net"][BASE])])],
    "res", ["l"] + ["r"] * 6)}
<p>Value uses the base case: one day saved per long stay caught and half of the freed beds refilled.</p>

<h2>One list per hospital, or one for all?</h2>
<p>We first tested one list for the 17 hospitals together. While preparing this memo we looked at where those flags go. <b>{pct(L1['hub_share_of_flags'], 1)} of them fall in the four hubs</b>, and even there they are uneven.</p>
{fig(fig_hubs(), "Long stays are as common at Rochester General as at Strong Memorial, but a single list would flag only 4% of its patients. The model learned hospital differences from 2018–2019, when Rochester General had the lowest rate of the four hubs (18%). By 2023 it was 26%.")}
<p><b>We therefore recommend one list per hospital.</b> Each team gets a steady workload, and an old hospital effect can no longer hide a whole hospital. This lowers the catch rate from {pct(L1['recall'], 1)} to {pct(LH['recall'], 1)} and the value from {plain(L1[f'net_{BASE}'])} to {plain(LH[f'net_{BASE}'])}. The 2019 data shows the same direction ({pct(V["day1_model"]["one_list"]["recall"])} against {pct(V["day1_model"]["per_hospital"]["recall"])}). Inside the four hubs the loss disappears: separate lists catch {num(HUB['tp'])} long stays, against {num(M['pilot_4_hospitals']['eval_lower_30']['tp'])} for one shared hub list.</p>

<h2>Is the model better than a simple rule?</h2>
<p>The rule is a hand-made score from WP1: points for a hub hospital, an emergency, Medicare or Medicaid, and age over 50. It is a serious competitor.</p>
<ul>
<li><b>With one shared list, the two catch about the same number of long stays</b> ({pct(R1['recall'], 1)} for the rule, {pct(L1['recall'], 1)} for the model; the difference is within noise). The rule is worth slightly more in our base case ({plain(R1[f'net_{BASE}'])} against {plain(L1[f'net_{BASE}'])}). The model covers more excess days.</li>
<li><b>With one list per hospital, the model is better on both:</b> {pct(LH['recall'], 1)} against {pct(RH['recall'], 1)} of long stays, and {pct(LH['excess_capture'], 1)} against {pct(RH['excess_capture'], 1)} of excess days. The gain in long stays is small, between {100 * ciH['recall'][0]:.1f} and {100 * ciH['recall'][1]:.1f} points (95% interval).</li>
<li><b>The rule is less fair.</b> It catches {pct(md(RH))} of Medicaid long stays, against {pct(md(LH))} for the model.</li>
<li><b>The model can learn from new data.</b> With a diagnosis it reaches {pct(DH['recall'], 1)}. A rule would need new points set by hand for each new field.</li>
</ul>
<p>The model earns its place mainly through what the pilot can add to it. If the new data brings no gain, the hospitals should use the rule, which is simpler.</p>

<h2>What drives the score</h2>
{fig(f'<div class="two eq"><div><h3>Weight of each input</h3>{fig_drivers()}</div><div><h3>Why one real patient was flagged</h3>{fig_patient()}</div></div>',
     f"Live model. Left: permutation importance, as a share of the total. Right: Shapley values in percentage points for a real 2023 patient, who then stayed {ex['actual_los']} days against a limit of {ex['p75_ruler']:.0f} and left for a nursing home. The average is 18% and not 24% because the model learned from 2018–2019, when long stays were rarer.")}
<p>The hospital carries 41% of the signal. Part of this may be how each hospital works, and part may be harder cases, which public data cannot separate. It is also the input that ages fastest, as Rochester General shows. <b>The pilot must therefore retrain on recent years.</b></p>

<h2>Is it fair?</h2>
<div class="side"><div>{fig(fig_fair(), "Share of long stays caught, by insurance. One list per hospital, 2023.")}</div><div>
<p>Medicaid covers people with low income and has one of the highest rates of excess days (212 per 100). Yet the live model misses most of them. More than half of these patients are under 50, and without a diagnosis the model relies on age and insurance.</p>
<p>A diagnosis closes most of the gap: Medicaid reaches {pct(md(DH) / mc(DH))} of the Medicare rate. By race the gap is small: {pct(LH['recall_by_race']['White'])} of long stays are caught for White patients and {pct(LH['recall_by_race']['Black/African American'])} for Black patients.</p></div></div>

<h2>What an error costs, and how sure we are</h2>
<div class="side"><div>
<ul>
<li><b>False alarm: $200.</b> A review that was not needed, with no harm to the patient. With one list per hospital there are {num(LH['flagged'] - LH['tp'])} a year, about seven in ten flags.</li>
<li><b>Missed long stay: about $1,554</b> in the base case. There are {num(E['n_prolonged'] - LH['tp'])} a year.</li>
</ul>
<p>A miss costs 7.8 times a false alarm, so a list with many false alarms can still pay. In the base case a flag pays off if 13% of flagged patients stay too long. The live model reaches {pct(LH['precision'])}.</p></div>
<div>{fig(fig_scenarios(), "Net value a year, one list per hospital. Days saved and beds refilled: 1 and 0%; 0.5 and 25%; 1 and 50%; 1.5 and 75%.")}</div></div>
<p><b>The economic assumptions matter far more than statistical error.</b> The AUC of the live model has a 95% range of only 0.597–0.606. The value, in contrast, runs from {musd(LH[f'net_{CASH}'])} to {musd(LH[f'net_{OPT}'])}. At one day saved, the programme breaks even when {pct(be_refill)} of the freed days are refilled. If a flag costs $400 instead of $200, the base case falls to {plain(net400)}.</p>

<h2>What would close the gap to 65%</h2>
<p>As a rough guide, catching 65% of long stays in a 30% list needs an AUC of about 0.82. We are at 0.60. Four pieces of Day-1 information are missing from public data:</p>
{table(["Missing information", "Why it should help", "Evidence so far"], [
    ["Emergency diagnosis", "It says how ill the patient is", f"Discharge diagnosis raises the catch rate from {pct(LH['recall'])} to {pct(DH['recall'])}, and Medicaid from {pct(md(LH))} to {pct(md(DH))}"],
    ["Lives alone; came from a nursing home", "It predicts the need for care after the hospital", "Patients who need that care hold 75% of excess days"],
    ["Past admissions", "Frequent patients are often frail", "Not testable: no patient identifier"],
    ["Open nursing-home beds, by insurance", "A place may not exist", "Not testable: no daily source"],
])}
<p>We do not promise 65%. Even the diagnosis taken from the final record leaves us at {rng(DH['recall'], D1['recall'])}. The pilot will show what each source adds.</p>
"""

ch4 = f"""
<div class="kick" style="break-before:page">Chapter 4 · Exploitation (WP4)</div>
<h1 style="break-before:avoid">From a score to an action on the first morning</h1>
<p class="lead">The list fits into the case managers' day. The pilot tests whether it changes the patients' stay.</p>

<h2>How the list is used</h2>
{table(["Time", "What happens", "Who"], [
    ["06:00–06:30", "Data is extracted, checked and scored", "Automatic"],
    ("hi", ["07:00", "The list opens: top 30% of the hospital's new patients, with reasons and a suggested step", "Case manager"]),
    ["07:30", "Flagged patients are discussed at the ward meeting", "Case manager, nurse in charge"],
    ["08:00", "Each patient is marked <b>Claim</b> or <b>Not relevant</b>, with a reason", "Case manager"],
    ["Day 1–2", "Nursing-home request, family meeting, home care", "Case manager, social worker"],
    ["Monthly", "KPI, accuracy and fairness report", "Director of Patient Flow"],
], "tl")}
{fig(img(HERE / "figures/team_final/worklist_day1.png", "Morning worklist prototype with five invented patients, their risk, reasons, suggested action and claim buttons"),
     "Prototype of the morning list, with invented patients. Notes and nursing-home beds are shown as they would look once connected. The patient page and the director's dashboard are in a separate mockup file.")}
<ul>
<li><b>One list and no alerts.</b> Case managers plan at the start of the shift. Alerts during the day would be ignored.</li>
<li><b>Inside the system they already use.</b> There is no new application and no second password.</li>
<li><b>The model ranks and the case manager decides.</b> The list never discharges anyone. "Not relevant" is a valid answer, and the reasons help us improve the model.</li>
</ul>

<h2>The pilot</h2>
<p>We start in the four hubs, with about {hub_flags_day:.0f} flags a day. They hold 89% of excess days and, in our test, {pct(HUB[f'net_{BASE}'] / LH[f'net_{BASE}'])} of the value of the full programme ({plain(HUB[f'net_{BASE}'])} of {plain(LH[f'net_{BASE}'])}). Adding the other 13 hospitals later brings little extra value.</p>
{table(["Phase", "What happens", "Ends with"], [
    ["<b>Silent test</b><br>Days 1–45", "Connect the data one source at a time: diagnosis, notes, past admissions, nursing-home beds. Retrain on recent years. Compare each version with the live model and with the simple rule. Record when planning starts today", "The best version is chosen"],
    ["<b>Live test</b><br>Days 46–90", "Half of the wards use the list. Similar wards work as today. One hour of training for each case manager and one champion per hospital", "<b>Decision 1:</b> continue in the hubs?"],
    ["<b>Proof of value</b><br>9 months live", "The same comparison continues until the days saved are clear", "<b>Decision 2:</b> extend to other hospitals?"],
], "tl")}
<div class="note"><p><b>Why Day 90 is too early to judge the value.</b> In our presentation, the Day-90 checks included days saved. We have since tested whether 45 live days are enough. Stays vary so much that they can only reveal a saving of about {P['day1_model']['smallest_detectable_days']:.1f} days per long stay. Showing <b>one day</b> takes about <b>{days_1 / 30.4:.0f} months</b> of live use in the four hubs, and showing half a day takes about {days_05 / 365:.0f} years. Day 90 can tell us whether the list works in practice. It cannot tell us what it is worth.</p></div>

<div class="side"><div>
<h2>Decision 1, on Day 90</h2>
{table(["Check", "Pass if"], [
    ["Data arrives on time", "≥ 99% of mornings"], ["Ranking quality (AUC), silent test", "≥ 0.68"],
    ["Flagged patients claimed by 08:00", "≥ 75%"], ["Flags that are right", f"≥ 42%<br>(hubs today: {pct(HUB['precision'])})"],
    ["Medicaid catch rate", "≥ 80% of the Medicare rate"], ["Returns within 30 days, deaths", "no worse than control wards"]])}
</div><div>
<h2>Decision 2, after about nine months</h2>
{table(["Check", "Pass if"], [
    ["Days saved per long stay caught", "≥ 0.5, and clearly above zero (95% interval)"],
    ["Freed bed-days used again", "≥ 40%"], ["Time per flagged patient", "about 3 hours or less"], ["All checks of Decision 1", "still pass"]])}
<p>If a check fails, we improve the model or stop. We do not extend.</p></div></div>
<ul>
<li><b>Why 42%?</b> In the hubs it means catching about {pct(gate_recall)} of long stays. If the other thresholds are only just met, each $200 flag then returns about ${gate_flag_value:.0f}.</li>
<li><b>Why 0.68?</b> It is what the version with a diagnosis reached on 2019 data.</li>
<li><b>Why 80%?</b> It is a common reference for equal treatment, and the version with a diagnosis already reaches it ({pct(md(DHUB) / mc(DHUB))} in the hubs). Today the live model is at {pct(md(HUB) / mc(HUB))}.</li>
<li><b>Why safety?</b> A shorter stay only helps if the patient does not come back.</li>
</ul>

<h2>Monitoring after go-live</h2>
{table(["What", "Indicator", "How often", "If it goes wrong"], [
    ["Data", "Sources on time, share of missing notes", "Daily", "Warning on the list; data team called"],
    ["Use", "Claimed by 08:00; \"Not relevant\" and why", "Weekly", "Champion talks to the ward"],
    ["Model", "Right flags, long stays caught, drift by hospital", "Monthly", "Retrain early, or return to the rule"],
    ["Fairness", "Catch rate by insurance and race", "Monthly", "Review inputs; owners informed"],
    ["Safety", "Returns within 30 days, deaths", "Monthly", "Stop the list on that ward"],
    ["<b>Outcome</b>", "<b>Excess days per 100 admissions</b>, days saved, beds reused", "Monthly", "Owners decide"],
])}
<p>The model is retrained every year, or earlier if a hospital drifts. The 2017 ruler does not change, so the KPI remains comparable with 192.8.</p>

<h2>Impact on the WP1 KPI</h2>
{fig(fig_kpi(), "Fall in excess bed-days per 100 admissions from the 2023 baseline of 192.8, if each long stay caught is shortened by one day.")}
<p>The live model takes us <b>{share_goal} of the way</b> to the goal. With a diagnosis this becomes {rng(goal_kpi(DH), goal_kpi(D1))}. In money, the live model delivers {rng(goal_val(LH), goal_val(L1))} of the {musd(GOAL['net'][BASE], sign=False)} promised in WP1.</p>

<h2>Main risks</h2>
{table(["Risk", "Our answer"], [
    ["No days are saved, because the delay lies outside the hospital (no nursing-home place)", "Control wards show it. The claim reasons record it. We stop before extending"],
    ["Freed beds stay empty, and the programme loses about $2.5M a year", "Bed reuse is a condition for Decision 2"],
    ["Too many false alarms; case managers stop trusting the list", "The list is capped at 30%, shows reasons and is reviewed monthly"],
    ["Medicaid patients are missed", "The diagnosis is connected first. A fixed threshold applies on Day 90"],
    ["Staff follow the score blindly", "Training. The case manager can always add a patient who is not on the list"],
    ["The KPI cannot see when a patient was medically ready to leave", "We judge the pilot by comparing wards, not by the KPI alone"],
])}

<h2>Recommendation</h2>
<p><b>Improve, then prove.</b> We advise against a rollout now, because the goal is not met and Medicaid patients are missed too often. We also advise against stopping: the list already beats random choice, the missing data exists inside the hospitals, and the first 90 days cost about ${pilot_live_cost / 1e3:.0f},000 of staff time against $5.65M a year for a full rollout. The next step is a yes from the two owners to the silent test in the four Rochester hubs.</p>
"""

annex = f"""
<div class="annex">
<div class="kick" style="break-before:page">Annexes (not counted in the page limit)</div>
<h1 style="break-before:avoid; font-size:17pt">Annex A · Assumptions and changes</h1>
<h2>Numbers that are assumptions, not measurements</h2>
{table(["Assumption", "Value", "Basis", "If it is wrong"], [
    ["Long stays caught (goal)", "65%", "A target set in WP1", "The goal changes; the measured results do not"],
    ["Days saved per long stay caught", "1.0", "None in these hospitals", f"Break-even at {be_days:.2f} days with 50% of beds refilled"],
    ["Freed beds refilled", "50%", "None in these hospitals", f"Break-even at {pct(be_refill)} with one day saved"],
    ["Cost per flagged patient", "$200", "About 3 hours of staff time", f"At $400 the base case is {musd(net400)}"],
    ["Variable share of hospital cost", "16%", "Published study [1]", "A higher share raises the cash part and lowers the capacity part"],
    ["Case managers", "about 45", "Our estimate", "The workload per person changes"],
    ["First diagnoses that change", "15–20%", "Our estimate", "More re-scoring on Day 3"],
    ["Cloud cost", "$100 a month", "List prices", "Minor effect"],
])}
<h2>What changed since the presentation of 17 December</h2>
{table(["Topic", "Presentation", "This memo", "Reason"], [
    ["List", "One list for 17 hospitals", "One list per hospital", "A single list puts 99.5% of flags in four hospitals and misses Rochester General"],
    ["Result", f"39% caught, {musd(L1[f'net_{BASE}'])}", f"{rng(LH['recall'], L1['recall'])}, {musd(LH[f'net_{BASE}'])} to {musd(L1[f'net_{BASE}'])}", "Effect of one list per hospital"],
    ["Value check", "On Day 90", "After about nine months live", "45 days cannot show a saving of one day"],
    ["Accuracy check", "More than 39% caught", f"At least 42% right flags (≈ {pct(gate_recall)} caught in the hubs)", "A pilot must improve on today's result"],
    ["Fairness check", "Medicaid close to Medicare", "At least 80% of the Medicare rate", "A check needs a number"],
    ["Nursing-home beds", "Daily public source", "Agreed directly with nursing homes", "The public file is weekly, published monthly, with no insurance data"],
])}

<p><b>How to read the pilot-length estimate.</b> It compares two equal groups of long stays in the four hubs, with a 5% error rate and an 80% chance of finding a real effect. Stays are capped at 60 days, which gives a standard deviation of {P['sd_los_long_stays_cap60']:.1f} days. It ignores differences between wards, so the real pilot may need somewhat longer.</p>

<h1 style="font-size:17pt">Annex B · Data dictionary (curated tables)</h1>
{table(["Field", "Table", "Type", "Known on Day 1", "Meaning and rule"], [
    ["<code>encounter_id</code>", "Both facts", "text", "Yes", "Identifier of the stay. Unique, never empty"],
    ["<code>master_patient_id</code>", "Facts, patient", "text", "Yes", "Coded patient identifier across the 17 hospitals"],
    ["<code>permanent_facility_id</code>", "Facts, facility", "text", "Yes", "Six-digit New York hospital code"],
    ["<code>admit_ts</code>", "Worklist", "time", "Yes", "Admission time. Must be before 06:00 on Day 1"],
    ["<code>type_of_admission</code>", "Worklist", "text", "Yes", "Emergency, urgent, elective or trauma. <b>Model input</b>"],
    ["<code>emergency_department_indicator</code>", "Worklist", "Y/N", "Yes", "Arrived through the emergency department. <b>Model input</b>"],
    ["<code>payment_typology_1</code>", "Worklist", "text", "Yes", "Main insurance. <b>Model input</b>"],
    ["<code>age_group</code>, <code>gender</code>", "Patient", "text", "Yes", "Four adult age groups; sex. <b>Model inputs</b>"],
    ["<code>zip_code_3_digits</code>, <code>is_missing_zip</code>", "Patient", "text, Y/N", "Yes", "Home area and a flag when it is missing. <b>Model inputs</b>"],
    ["<code>provisional_drg_sev_key</code>", "Worklist", "text", "Yes", "Working diagnosis and severity. Added in the pilot"],
    ["<code>lives_alone_flag</code>, <code>prior_nursing_home_flag</code>", "Worklist", "Y/N", "Yes", "From the nursing note, read on-site. Added in the pilot"],
    ["<code>open_snf_beds_nearby</code>", "Worklist", "number", "Yes", "Open nursing-home beds that accept the patient's insurance. Added in the pilot"],
    ["<code>prolonged_risk_score</code>, <code>daily_hospital_rank</code>", "Worklist", "number", "Yes", "Model output, and position in the hospital's list"],
    ["<code>case_manager_status</code>", "Worklist", "text", "From 07:00", "Claimed, or not relevant with a reason"],
    ["<code>los</code>, <code>los_capped</code>", "Completed stay", "number, Y/N", "No", "Days in hospital; the flag marks 120 days or more"],
    ["<code>final_drg_sev_key</code>", "Completed stay", "text", "No", "Final diagnosis group and severity (1–4)"],
    ["<code>p75_used</code>", "Ruler", "number", "Fixed", "2017 limit. Uses the diagnosis group alone if fewer than 30 stays; for codes created after 2017 (7.8% of stays), the limit of the severity level"],
    ["<code>excess_bed_days</code>", "Completed stay", "number", "No", "Days above the limit, never below zero. <b>Basis of the KPI</b>"],
    ["<code>patient_disposition</code>, <code>kpi_eligible</code>", "Completed stay", "text, Y/N", "No", "Destination; \"no\" for deaths and acute transfers. Never a model input"],
    ["<code>had_day1_planning</code>", "Completed stay", "Y/N", "No", "Planning started on Day 1. Comes from the claim"],
    ["<code>total_costs</code>", "Completed stay", "number", "No", "Estimated cost of the stay. Never a model input"],
    ["<code>census_deprivation_decile</code>", "Patient", "1–10", "Yes", "Deprivation of the home area. Not used by the model"],
    ["<code>race</code>, <code>ethnicity</code>", "Patient", "text", "Yes", "Fairness checks only. Never a model input"],
], "long")}

<h1 style="font-size:17pt">Annex C · References</h1>
<ol>
<li>Roberts RR, et al. Distribution of variable vs fixed costs of hospital care. <i>JAMA</i>. 1999;281(7):644–649. <a href="https://jamanetwork.com/journals/jama/fullarticle/188795">jamanetwork.com/journals/jama/fullarticle/188795</a></li>
<li>US Department of Health and Human Services. HIPAA Privacy Rule, 45 CFR 164.504(e) (business associate agreements) and 164.514 (de-identification).</li>
<li>New York State. 10 NYCRR 405.10, Medical records.</li>
<li>Health Data NY. Nursing Home Weekly Bed Census: Beginning 2009. <a href="https://health.data.ny.gov/d/uhyy-xp9s">health.data.ny.gov/d/uhyy-xp9s</a> (description checked December 2026)</li>
<li>Health Data NY. Hospital Inpatient Discharges (SPARCS De-Identified), 2016–2021 and 2023. The 2023 file: <a href="https://health.data.ny.gov/d/46xm-urtu">health.data.ny.gov/d/46xm-urtu</a></li>
<li>New York State Department of Health. SPARCS overview. <a href="https://www.health.ny.gov/statistics/sparcs/">health.ny.gov/statistics/sparcs</a></li>
</ol>
</div>
"""

html = f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Plan the discharge on Day 1 · Executive memo · Team E</title><style>{CSS}</style></head><body>{cover}{summary}{ch1}{ch2}{ch3}{ch4}{annex}</body></html>'
html = re.sub(r"(?<=[A-Za-z])'(?=[a-z ])", "’", html[:html.index("<style>")]) + html[html.index("<style>"):html.index("</style>")] + "".join(
    x if x.startswith("<svg") else re.sub(r"(?<=[A-Za-z])'(?=[a-z ])", "’", x) for x in re.split(r"(<svg.*?</svg>)", html[html.index("</style>"):], flags=re.S))
html = re.sub(r"<code>(.*?)</code>", lambda m: "<code>" + m.group(1).replace("_", "_<wbr>").replace("/", "/<wbr>") + "</code>", html)
body = html.index("</style>")
html = html[:body] + "".join(
    x if x.startswith("<") else re.sub(r'"(?=[\w&])', "“", x).replace('"', "”") for x in re.split(r"(<svg.*?</svg>|<[^>]+>)", html[body:], flags=re.S))
html = html.replace('<table class="noh"><thead><tr><th class="l"></th><th class="l"></th></tr></thead>', '<table class="noh">')

with tempfile.TemporaryDirectory() as tmp:
    page = Path(tmp) / "memo.html"
    page.write_text(html)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--generate-pdf-document-outline",
                    f"--user-data-dir={tmp}/profile", f"--print-to-pdf={OUT}", page.as_uri()], check=True, capture_output=True, timeout=90)
print("Wrote", OUT, f"{OUT.stat().st_size / 1e6:.1f} MB")
