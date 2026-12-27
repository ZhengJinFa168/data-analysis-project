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
INK, GREY, LIGHT = "#191919", "#666666", "#c2c2c2"
BLUE, ORANGE, DARK = "#257de0", "#f47230", "#0f4a96"
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.6, "text.color": INK, "svg.fonttype": "path",
                     "axes.edgecolor": LIGHT, "axes.labelcolor": GREY, "xtick.color": GREY, "ytick.color": GREY,
                     "axes.grid": True, "grid.color": "#e7e7e7", "grid.linewidth": 0.8, "axes.axisbelow": True,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "legend.fontsize": 7.6, "lines.linewidth": 1.8, "lines.markersize": 4.5})


def svg(fig):
    b = io.StringIO()
    fig.savefig(b, format="svg", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    s = b.getvalue()
    s = s[s.index("<svg"):]
    svg.n += 1
    tag = f"v{svg.n}"
    s = re.sub(r'id="([^"]+)"', lambda m: f'id="{tag}{m.group(1)}"', s)
    s = re.sub(r'url\(#([^)]+)\)', lambda m: f"url(#{tag}{m.group(1)})", s)
    s = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{tag}{m.group(1)}"', s)
    s = re.sub(r"<metadata>.*?</metadata>", "", s, flags=re.S)
    return re.sub(r"(<svg[^>]*?)>", r'\1 style="max-width:100%;height:auto">', s, count=1)


svg.n = 0


def bar_labels(ax, bars, texts, **kw):
    for b, t in zip(bars, texts):
        ax.annotate(t, (b.get_x() + b.get_width() / 2, b.get_height()), xytext=(0, 2.5), textcoords="offset points",
                    ha="center", va="bottom", fontsize=7.6, color=INK, bbox=dict(facecolor="white", edgecolor="none", pad=0.6), **kw)


def grouped(ax, names, a, b, la, lb, ylim, w=0.34):
    x = range(len(names))
    p = ax.bar([i - w / 2 - 0.01 for i in x], a, w, color=BLUE, label=la)
    q = ax.bar([i + w / 2 + 0.01 for i in x], b, w, color=ORANGE, label=lb)
    bar_labels(ax, p, [f"{v:.0f}%" for v in a]); bar_labels(ax, q, [f"{v:.0f}%" for v in b])
    ax.set_xticks(list(x), names); ax.tick_params(axis="x", length=0, colors=INK); ax.grid(axis="x", visible=False); ax.set_ylim(0, ylim)


def fig_trend():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(6.9, 2.45), gridspec_kw={"width_ratios": [1.45, 1], "wspace": 0.24})
    yr = [2016, 2017, 2018, 2019, 2020, 2021, 2023]
    for v, c, st, lab in [([103.4, 108.1, 112.1, 113.1, 127.3, 158.7, 192.5], BLUE, "o", "Finger Lakes"),
                          ([104.3, 105.6, 98.4, 94.4, 116.0, 120.6, 128.9], ORANGE, "s", "rest of New York")]:
        ax.plot(yr[:6], v[:6], "-" + st, color=c, label=lab)
        ax.plot(yr[5:], v[5:], ":" + st, color=c)
        ax.annotate(f"{v[-1]}", (2023, v[-1]), xytext=(0, 5), textcoords="offset points", ha="center")
    ax.set_ylim(0, 220); ax.set_xticks([2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023]); ax.legend(loc="lower right")
    ax.set_ylabel("excess bed-days per 100 admissions"); ax.set_title("Trend, 2016–2023")
    grouped(bx, ["need care after\nthe hospital", "4 Rochester\nhospitals"], [41, 76], [74.8, 89], "share of stays", "share of excess days", 122)
    bx.set_title("Concentration, 2023"); bx.set_ylabel("%"); bx.legend(loc="upper left", ncol=1)
    return svg(fig)


def fig_gains():
    fig, ax = plt.subplots(figsize=(5.0, 2.55))
    x = list(range(0, 101, 10))
    ax.plot(x, x, "--", color=LIGHT, lw=1.5, label="random list")
    for k, c, st, lab in [("deciles_10_lower_bound", BLUE, "-o", "live model"), ("deciles_10", ORANGE, "-s", "with diagnosis")]:
        ax.plot(x, [0] + [100 * d["cum_recall"] for d in M[k]], st, color=c, label=lab)
    ax.axvline(30, color=LIGHT, lw=1, ls=":")
    ax.plot([30], [65], "D", color=DARK, label="WP1 goal: 65% at 30%")
    ax.annotate("our list: 30%", (30, 2), xytext=(4, 0), textcoords="offset points", color=GREY, fontsize=7.6)
    ax.set_xlabel("size of the list (% of new patients flagged)"); ax.set_ylabel("long stays caught (%)")
    ax.set_xticks(x); ax.set_xlim(0, 101); ax.set_ylim(0, 103); ax.legend(loc="lower right")
    ax.set_title("Long stays caught against list size, 2023")
    return svg(fig)


def fig_hubs():
    fig, ax = plt.subplots(figsize=(5.4, 2.35))
    order = [("Highland Hospital", "Highland"), ("The Unity Hospital of Rochester", "Unity"),
             ("Strong Memorial Hospital", "Strong Memorial"), ("Rochester General Hospital", "Rochester General")]
    H = [P["hub_prolonged_rate"][k] for k, _ in order]
    grouped(ax, [n for _, n in order], [100 * h["2023"] for h in H], [100 * h["one_list_flag_rate"] for h in H],
            "stays that were really long", "patients flagged by one shared list", 92)
    ax.axhline(30, color=GREY, ls="--", lw=1.2, zorder=0.5, label="one list per hospital: 30% flagged")
    ax.set_ylabel("% of the hospital's patients"); ax.legend(loc="upper right")
    ax.set_title("What one shared list does in the four hubs, 2023")
    return svg(fig)


def barh(ax, labels, vals, cols, texts, xmax, left=None):
    y = list(range(len(vals)))[::-1]
    left = left or [0] * len(vals)
    ax.barh(y, vals, left=left, height=0.58, color=cols)
    for yy, v, l, t in zip(y, vals, left, texts):
        ax.annotate(t, (max(l + v, 0 if v < 0 else l + v), yy), xytext=(3, 0), textcoords="offset points", va="center", fontsize=7.6)
    ax.set_yticks(y, labels); ax.tick_params(axis="y", length=0, colors=INK); ax.grid(axis="y", visible=False); ax.set_xlim(*xmax)


def fig_drivers():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(6.9, 2.3), gridspec_kw={"wspace": 0.62})
    g = X["global_groups"]
    lab = {"Hospital": "hospital", "Arrival (emergency vs planned)": "emergency or planned", "Insurance": "insurance",
           "Age": "age", "Home area & sex": "home area and sex"}
    barh(ax, [lab[r["group"]] for r in g], [r["share_pct"] for r in g], BLUE, [f"{r['share_pct']:.0f}%" for r in g], (0, 48))
    ax.set_title("Weight of each input"); ax.set_xlabel("% of the total permutation importance")
    e = X["wp3_example_patient"]
    lab2 = {"Hospital": "Strong Memorial", "Home area & sex": "home area and sex", "Age": "age 70+", "Insurance": "Medicare",
            "Arrival (emergency vs planned)": "emergency arrival"}
    c = e["contributions"]
    left, run = [0], 100 * e["baseline_prob"]
    for r in c:
        left.append(run); run += r["delta_pp"]
    barh(bx, ["average patient"] + [lab2[r["group"]] for r in c] + ["this patient"],
         [100 * e["baseline_prob"]] + [r["delta_pp"] for r in c] + [100 * e["pred_prob"]],
         [LIGHT] + [ORANGE] * len(c) + [BLUE],
         [f"{100 * e['baseline_prob']:.0f}%"] + [f"+{r['delta_pp']:.1f}" for r in c] + [f"{100 * e['pred_prob']:.0f}%"], (0, 33), left + [0])
    bx.set_title("Why one real patient was flagged"); bx.set_xlabel("risk of a long stay (%)")
    return svg(fig)


def fig_fair():
    fig, ax = plt.subplots(figsize=(4.6, 2.2))
    grouped(ax, ["simple rule", "live model", "with diagnosis"], [100 * mc(d) for d in (RH, LH, DH)], [100 * md(d) for d in (RH, LH, DH)],
            "Medicare", "Medicaid", 68)
    ax.set_ylabel("long stays caught (%)"); ax.legend(loc="upper right", ncol=2); ax.set_title("Catch rate by insurance, 2023")
    return svg(fig)


def fig_kpi():
    fig, ax = plt.subplots(figsize=(5.6, 2.1))
    rows = [("random list", RAND["post_kpi_base"], LIGHT), ("live model, one list per hospital", LH["kpi_after"], BLUE),
            ("live model, one shared list", L1["kpi_after"], BLUE), ("with diagnosis, one list per hospital", DH["kpi_after"], ORANGE),
            ("WP1 goal", KPIG, DARK)]
    barh(ax, [r[0] for r in rows], [KPI0 - r[1] for r in rows], [r[2] for r in rows],
         [f"{MINUS}{KPI0 - r[1]:.1f}  (KPI {r[1]:.1f})" for r in rows], (0, 21))
    ax.set_xticks([0, 5, 10, 15, 20]); ax.set_xlabel("fall in excess bed-days per 100 admissions"); ax.set_title("Impact on the KPI, base case")
    return svg(fig)


# ---------------------------------------------------------------- html helpers
def img(path, alt, width):
    return f'<img alt="{alt}" style="width:{width}" src="data:image/png;base64,{base64.b64encode(Path(path).read_bytes()).decode()}">'


LABEL = {}


def number(kind, key):
    n = 1 + sum(k.startswith(kind) for k in LABEL)
    LABEL[f"{kind}:{key}"] = n
    return n


def tab(key, cap, head, rows, cls="left", align=None):
    al = align or [""] * len(head)
    h = "".join(f'<th class="{a}">{c}</th>' for c, a in zip(head, al))
    b = ""
    for r in rows:
        if isinstance(r, str):
            b += f'<tr><td class="grp" colspan="{len(head)}">{r}</td></tr>'
        else:
            b += "<tr>" + "".join(f'<td class="{a}">{c}</td>' for c, a in zip(r, al)) + "</tr>"
    return (f'<table class="{cls}"><caption><strong>Table {number("T", key)}.</strong> {cap}</caption>'
            f"<thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>")


def fig(key, body, cap):
    return f'<figure>{body}<figcaption><strong>Figure {number("F", key)}.</strong> {cap}</figcaption></figure>'


bold = lambda row: [f"<strong>{c}</strong>" for c in row]

CSS = """
@page { size: A4; margin: 17mm 18mm 17mm 18mm; @bottom-center { content: counter(page); font-size: 9pt; color: #666; } }
@page cover { @bottom-center { content: none; } }
body { margin: 0 2mm; font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; font-size: 10.3pt; line-height: 1.42; color: #191919;
       -webkit-print-color-adjust: exact; print-color-adjust: exact; }
h1 { font-size: 19pt; margin: 0 0 4pt; line-height: 1.2; }
.subtitle { color: #555; font-size: 11pt; margin-bottom: 2pt; } .authors { color: #333; font-size: 10.5pt; margin-bottom: 14pt; }
h2 { font-size: 13.5pt; margin: 18pt 0 6pt; border-bottom: 1px solid #ddd; padding-bottom: 2pt; break-after: avoid; }
h3 { font-size: 11.2pt; margin: 12pt 0 4pt; break-after: avoid; }
p { margin: 0 0 7pt; text-align: justify; } ul, ol { margin: 0 0 7pt; padding-left: 18pt; } li { margin-bottom: 2pt; }
code { font-family: Menlo, Consolas, monospace; font-size: 8.9pt; background: #f4f4f4; padding: 0 2pt; border-radius: 2pt; }
td code { font-size: 7.8pt; }
table { border-collapse: collapse; margin: 4pt 0 9pt; font-size: 9.2pt; line-height: 1.36; break-inside: avoid; }
th, td { border-bottom: 1px solid #e2e2e2; padding: 2.5pt 7pt; text-align: right; vertical-align: top; }
th { border-bottom: 1.5px solid #999; font-weight: 600; vertical-align: bottom; }
td:first-child, th:first-child, table.left td, table.left th { text-align: left; }
table.left td:first-child { white-space: nowrap; } table.wrap td:first-child { white-space: normal; } td.grp { padding-top: 6pt; font-style: italic; color: #555; }
table.long { break-inside: auto; font-size: 8.3pt; line-height: 1.3; } table.long th, table.long td { padding: 2pt 5pt; } table.long td code { font-size: 7.2pt; padding: 0 1pt; } table.long th:last-child { width: 45%; } table.long tr { break-inside: avoid; }
caption { caption-side: bottom; font-size: 8.8pt; color: #555; text-align: left; padding-top: 3pt; }
figure { margin: 6pt 0 10pt; break-inside: avoid; text-align: center; } figure img { max-width: 100%; }
figcaption { font-size: 8.8pt; color: #555; text-align: left; margin-top: 2pt; }
.pb { break-before: page; margin-top: 0; }
.cover { page: cover; break-after: page; } .cover .names { font-size: 12.5pt; font-weight: 600; color: #191919; margin: 12pt 0 2pt; }
.toc { width: 100%; font-size: 10.3pt; margin-top: 4pt; } .toc td { border: none; padding: 1.8pt 0; } .toc td:first-child { white-space: normal; } .toc .top td { font-weight: 600; padding-top: 7pt; } .toc .sub td:first-child { padding-left: 16pt; }
.arch { display: grid; grid-template-columns: 1fr 17mm 1fr; font-size: 8.5pt; line-height: 1.34; text-align: left; }
.zone { border: 1px solid #c2c2c2; border-radius: 3pt; padding: 6pt 8pt; background: #fafafa; } .zone b.t { display: block; font-size: 9.2pt; margin-bottom: 3pt; }
.st { display: grid; grid-template-columns: 11mm 1fr; padding: 2.6pt 0; border-top: 1px solid #e2e2e2; } .st span:first-child { color: #257de0; font-weight: 600; }
.wall { display: flex; flex-direction: column; justify-content: space-evenly; text-align: center; font-size: 7.8pt; line-height: 1.2; color: #555; } .wall i { font-style: normal; display: block; font-size: 13pt; line-height: 1; color: #257de0; }
.star { display: grid; grid-template-columns: 1fr 1.75fr 1.75fr 1fr; gap: 6pt; font-size: 8.2pt; line-height: 1.34; text-align: left; }
.star div { border: 1px solid #c2c2c2; border-radius: 3pt; padding: 4pt 6pt; background: #fafafa; } .star .f { border: 1.4px solid #257de0; background: #f5f8fc; grid-row: span 2; } .star b { display: block; font-family: Menlo, monospace; font-size: 7.4pt; }
a { color: inherit; }
"""

# ================================================================= content
summary = f"""
<h2 class="pb">Executive summary</h2>
<p><strong>The problem.</strong> US hospitals are paid a fixed amount per admission, not per day. A patient who stays longer than is normal for their illness brings no extra payment, uses staff time and holds a bed that another patient needs. For older patients, more days in bed also mean more risk of infection, confusion and loss of strength. In 2023 the 17 hospitals of the Finger Lakes region had 181,460 excess bed-days, or <strong>192.8 per 100 admissions</strong>. This is 78% more than in 2017 and the highest value of the eight New York regions. Three quarters of these days belong to patients who leave for a nursing home, rehabilitation, home care or a hospice. This care takes days to arrange, and the pattern suggests that arranging it starts too late.</p>
<p><strong>What we propose.</strong> Every morning at 07:00, the case managers of each hospital open a list of the 30% of new patients who are most likely to stay too long, with the reasons and a suggested first step. They request the nursing-home place, call the family or set up home care on Day 1, and not when the patient is almost ready to leave.</p>
<p><strong>What we did.</strong> We measured the problem on 6.2 million public hospital records, designed the data pipeline that would deliver the list, trained a model on 2018–2019 and tested it on 94,132 stays of 2023. We then designed the screen, the pilot and the monitoring.</p>
<p><strong>What we found.</strong> The model is useful, but it does not reach the goal we set at the start of the project:</p>
<ul>
<li><strong>It catches {rng(LH['recall'], L1['recall'])} of the long stays.</strong> A random list of the same size catches 30%, and our goal was 65%. The lower figure is for one list per hospital, which is how the list would be used. The higher one is for a single list shared by the 17 hospitals, the figure we presented on 17 December.</li>
<li><strong>It takes the KPI from 192.8 to {LH['kpi_after']:.1f}</strong> if each long stay caught is shortened by one day. The goal was 176.9, so this is {share_goal} of the way.</li>
<li><strong>Missing data explains part of the gap.</strong> Public records do not contain what a hospital knows on the first morning: the emergency diagnosis, whether the patient lives alone, or earlier admissions. Adding a diagnosis raises the catch rate from {pct(LH['recall'])} to {pct(DH['recall'])}.</li>
<li><strong>The model is not yet fair enough.</strong> It catches {pct(md(LH))} of the long stays of Medicaid patients and {pct(mc(LH))} of those of Medicare patients. With a diagnosis these values become {pct(md(DH))} and {pct(mc(DH))}.</li>
</ul>
<p><strong>What it is worth.</strong> In the base case the programme is worth <strong>{plain(LH[f'net_{BASE}'])} a year</strong> with one list per hospital, after paying $5.65M of case-manager time ({plain(L1[f'net_{BASE}'])} with a shared list). This value depends on two numbers that nobody has measured in these hospitals: how many days early planning saves, and how many of the freed beds are used again (@T:sumvalue@).</p>
{tab("sumvalue", "Net value a year with one list per hospital. The base case is in bold.", ["scenario", "days saved per long stay caught", "freed beds refilled", "live model", "with diagnosis"], [
    ["cash only", "1.0", "0%", musd(LH[f"net_{CASH}"]), musd(DH[f"net_{CASH}"])],
    ["conservative", "0.5", "25%", musd(LH[f"net_{CONS}"]), musd(DH[f"net_{CONS}"])],
    bold(["base", "1.0", "50%", musd(LH[f"net_{BASE}"]), musd(DH[f"net_{BASE}"])]),
    ["optimistic", "1.5", "75%", musd(LH[f"net_{OPT}"]), musd(DH[f"net_{OPT}"])]], "")}
<p>With one day saved, the programme pays for itself when {pct(be_refill)} of the freed days are used again. Most of the value comes from planning early at all: even a random list would earn {plain(RAND['net'][BASE])} in the base case, and the model adds {plain(LH[f'lift_{BASE}'])}.</p>
<p><strong>What we recommend.</strong> Fund a pilot in four Rochester hospitals, and do not roll out to all 17 yet. The order matters: first improve the model, then prove its value.</p>
<ol>
<li><strong>Days 1–45, silent test.</strong> Connect the missing data, starting with the emergency diagnosis, and retrain on recent years. Nobody sees the scores.</li>
<li><strong>Days 46–90, live test.</strong> Half of the wards use the list and half work as today. On Day 90 the owners decide whether to continue, with checks on data, use, accuracy, fairness and safety.</li>
<li><strong>About nine months of live use.</strong> This is the time needed to show reliably that one day per stay is saved. Only then can the other hospitals be considered.</li>
</ol>
<p><strong>What we ask for.</strong> We need three things from the Director of Patient Flow and the Head of Case Management: access to the Day-1 data of the four hospitals; about <strong>${pilot_live_cost / 1e3:.0f},000 of case-manager time</strong> for the 45 live days ({hub_flags_day:.0f} flags a day, half of them acted on, $200 each); and an agreement that the list stops if a check fails. If the pilot passes on Day 90, the nine months of proof bring the total to about ${proof_cost / 1e6:.1f}M of case-manager time. The cloud costs about $100 a month. The connection to the hospital record system is a separate one-off cost that must be quoted before the start.</p>
"""

ch1 = f"""
<h2 class="pb">1. Business case (WP1)</h2>
<h3>1.1 Who has the problem</h3>
<p>Case managers are nurses and social workers who arrange what happens after the hospital: a nursing-home place, rehabilitation, home care, the insurance approval and the talk with the family. They cannot follow every patient closely, so their attention goes to the patients whose discharge is near. If one of them needs a nursing home, the search starts when the patient is almost ready to leave, and the patient waits in a hospital bed. We infer this from the pattern of the data in Section 1.4. Public records do not show when planning starts, so the pilot must confirm it.</p>

<h3>1.2 The decision, its owners and its levers</h3>
<p>The question is which new patients will probably stay too long, and whether we can act early enough to shorten their stay. This leads to one decision: <strong>at 07:00 on the first morning, flag the 30% of new patients at highest risk and start discharge planning that day.</strong></p>
<ul>
<li><strong>Owners.</strong> The Director of Patient Flow owns the beds and the KPI. The Head of Case Management owns the team that acts.</li>
<li><strong>Levers.</strong> <em>When</em> planning starts, <em>who</em> is flagged, <em>where</em> we begin, and <em>what</em> is done: a nursing-home or rehabilitation request, a family meeting, or a home-care set-up.</li>
<li><strong>Why 30%.</strong> It gives about 77 patients a day, fewer than two per case manager if the 17 hospitals have about 45 of them (our assumption). It is also slightly more than the 24.4% of stays that run long, so a perfect list would have room for all of them. A 10% list would catch only 18% of the long stays even with a diagnosis, and a 50% list would mean about 129 patients a day.</li>
</ul>

<h3>1.3 The KPI and its baseline</h3>
<p>The KPI is the number of <strong>excess bed-days per 100 admissions</strong>. An excess day is a day beyond the 75th percentile of the stays in New York State in 2017 for the same diagnosis group and severity. If this limit is 3 days and a patient stays 5, there are 2 excess days. If the limit is 10 and the patient stays 9, there are none.</p>
<ul>
<li><strong>Fixed ruler.</strong> The 2017 limits (1,020 combinations of diagnosis and severity) never change, so every year is measured in the same way.</li>
<li><strong>Baseline.</strong> In 2023 the KPI is <strong>192.8</strong>: 181,460 excess days over 94,132 admissions. A long stay runs 7.9 days over its limit on average.</li>
<li><strong>Who is not counted.</strong> Patients who died or moved to another acute hospital are left out, because there was no discharge to plan. The model still scores them, since nobody knows this on Day 1.</li>
</ul>

<h3>1.4 What the data shows</h3>
<p><strong>The problem grew after COVID</strong> (@F:trend@, left). Until 2019 the Finger Lakes region was close to the rest of the state. By 2023 it had reached 192.5 on a like-for-like basis, against 108.1 in 2017 and 128.9 in the rest of the state.</p>
{fig("trend", fig_trend(), "Left: the KPI from 2016 to 2023, on stays whose diagnosis code existed in 2017 (2022 was not downloaded, hence the dotted line). Right: patients who need care after the hospital, and the four Rochester hospitals, as a share of stays and of excess days.")}
<p><strong>It is concentrated in few places</strong> (@F:trend@, right). Patients who need care after the hospital are 41% of the stays and 75% of the excess days. Those who go to a nursing home have 515 excess days per 100 stays, 6.6 times those who go home without help. Four hospitals (Strong Memorial, Rochester General, Unity and Highland, the “hubs” in this memo) hold 76% of the stays and 89% of the excess days. Thirty of the 272 diagnosis groups hold 53% of them, led by severe infections, heart failure, major lung infections, dementia and stroke.</p>
<p><strong>Part of the risk is visible on arrival.</strong> Emergency and urgent admissions have 207–258 excess days per 100, against 81 for planned ones. Medicaid (212) and Medicare (205) are far above private insurance (114).</p>
<p><strong>Not every excess day can be avoided.</strong> Even at its own 2017 rate, the region would have about 101,700 excess days a year. The part above that level is about 79,700 days, or <strong>218 beds every day</strong>. In the base case our list would free about {LH['tp'] / 365:.0f} of these beds. It is a first step and does not solve the whole problem.</p>

<h3>1.5 What a saved day is worth</h3>
<ul>
<li><strong>$375 in cash.</strong> Only the variable part of a $2,344 hospital day disappears when a day is avoided. We use 16%, because a well-known study found that 84% of hospital costs are fixed [1].</li>
<li><strong>$2,359 in capacity,</strong> but only if another paying patient uses the bed.</li>
<li><strong>$200 per flagged patient,</strong> about three hours of case-manager time (our assumption). For 28,240 flags a year this makes $5.65M, the main cost of the programme.</li>
</ul>
<p>In WP1 we assumed that the list would catch 65% of the long stays. This gave a target KPI of 176.9 and a value of {plain(GOAL['net'][BASE])} a year in the base case. The 65% was a target we set to size the opportunity. It was not derived from data, and the model does not reach it.</p>

<h3>1.6 The four hypotheses, updated</h3>
{tab("hyp", "The hypotheses set in WP1 and what we know now.", ["hypothesis", "result"], [
    ["<strong>H1.</strong> Day-1 data catches at least 65% of the long stays in a 30% list", f"<strong>Not met.</strong> {rng(LH['recall'], L1['recall'])} with Day-1 data, {rng(DH['recall'], D1['recall'])} with a diagnosis"],
    ["<strong>H2.</strong> The need for care after the hospital can be seen on Day 1", f"<strong>Partly supported.</strong> {pct(M['lower_bound_admin']['test']['post_acute_rate_flagged'])} of the flagged patients need it, against {pct(M['lower_bound_admin']['test']['post_acute_rate_unflagged'])} of the others"],
    ["<strong>H3.</strong> Hospitals differ because of how they work, beyond their patient mix", "<strong>Consistent, not proved.</strong> The hospital is the strongest input of the live model, but it can also reflect harder cases"],
    ["<strong>H4.</strong> Early planning saves enough days to pay for itself", f"<strong>Open.</strong> It needs {be_days:.2f} days per long stay caught if half of the beds are refilled. The pilot measures it"]], "left wrap")}
"""

arch = """<div class="arch"><div class="zone"><b class="t">Inside the hospitals: names stay here</b>
<div class="st"><span>06:00</span><span><strong>Extract.</strong> Admissions, emergency department, nursing notes</span></div>
<div class="st"><span>06:05</span><span><strong>Hide identity.</strong> Names become a keyed code, notes become yes/no flags</span></div>
<div class="st"><span>07:00</span><span><strong>Show the list.</strong> PostgreSQL adds the names again, in a tab of the record system</span></div>
<div class="st"><span>08:00</span><span><strong>Claim.</strong> Each click is saved and sent back at night</span></div>
<div class="st"><span>Night</span><span><strong>Final codes.</strong> Diagnosis, days and cost of the finished stays</span></div></div>
<div class="wall"><span>codes, flags<i>→</i></span><span>risk scores<i>←</i></span><span>final stays, clicks<i>→</i></span></div>
<div class="zone"><b class="t">Cloud (AWS): coded data only</b>
<div class="st"><span>06:15</span><span><strong>Store and clean.</strong> S3 files in three layers: raw, clean, star schema</span></div>
<div class="st"><span>06:25</span><span><strong>Four checks.</strong> If one fails, no new list is published</span></div>
<div class="st"><span>06:30</span><span><strong>Score.</strong> About 275 patients in 18 ms, ranked per hospital</span></div>
<div class="st"><span>Month</span><span><strong>KPI report.</strong> Small database and dashboard</span></div>
<div class="st"><span>Year</span><span><strong>Retrain.</strong> 224,000 stays in 7 seconds</span></div></div></div>"""

star = """<div class="star"><div><b>DIM_FACILITY</b>hospital, region</div>
<div class="f"><b>FCT_DAY1_WORKLIST</b>One row per new admission: arrival, insurance, working diagnosis, lives alone, came from a nursing home, open beds, risk score, rank in the hospital, claim status</div>
<div class="f"><b>FCT_COMPLETED_STAY</b>One row per finished stay: final diagnosis, days, 2017 limit, excess days, destination, cost, planned on Day 1 or not</div>
<div><b>DIM_DRG_RULER</b>frozen 2017 limits</div><div><b>DIM_PATIENT</b>coded ID, age, sex, area</div><div><b>DIM_DATE</b>calendar</div></div>"""

ch2 = f"""
<h2>2. Data engineering (WP2)</h2>
<p>The decision is made once a day, so the pipeline runs once a day. It has two jobs: to put the right list in front of the case managers at 07:00, and to bring back what happened to each patient, so that the KPI and the model stay up to date.</p>

<h3>2.1 Why public data cannot run the list</h3>
<p>We used <strong>SPARCS</strong>, New York State's public record of hospital stays, to measure the problem and to train a first model. It cannot produce a morning list, because it is written after discharge. It has no patient identifier, no dates, no first diagnosis and no social information. The live system must therefore read the hospitals' own data (@T:sources@).</p>
{tab("sources", "Data sources of the live system. In bold, the information that public data does not have.", ["source", "what it gives us", "when"], [
    ["admissions system (ADT)", "age, insurance, hospital, ward, admission type and time", "06:00"],
    ["emergency department system", "arrival, urgency, <strong>working diagnosis</strong>", "06:00"],
    ["nursing intake notes", "<strong>lives alone, came from a nursing home</strong>", "06:00"],
    ["patient index", "<strong>past admissions</strong> in the 17 hospitals", "06:00"],
    ["nursing homes", "<strong>open beds</strong> and the insurance they accept", "daily, agreed directly"],
    ["coding and billing", "final diagnosis, severity, days, cost; never used to score", "nightly"],
    ["SPARCS and Census", "2017 ruler, history, deprivation of the area", "yearly"]])}
<p><strong>A correction on nursing-home beds.</strong> We had planned to read the open beds every day from the state's public census. That file holds weekly counts, is published monthly and says nothing about insurance [4]. It can show trends, but not today's places. The placement teams of the hubs must collect the list directly from the nursing homes they work with.</p>

<h3>2.2 Architecture</h3>
{fig("arch", arch, "The daily pipeline. The morning path (06:00–07:00) produces the list. The nightly path brings back the final result of each stay.")}
<p><strong>Two zones.</strong> Names, record numbers and the text of the notes never leave the hospital (@F:arch@, left). A gateway replaces them with a code before anything goes to the cloud. The scores come back with the same code, and the names are added again inside the hospital when the list is shown.</p>
<p><strong>Why the cloud at all.</strong> The hospitals need one shared place to compute the KPI and to train one model on all their stays. Scoring alone would run on any hospital server.</p>

<h3>2.3 From raw messages to clean tables (ETL)</h3>
<ol>
<li><strong>One patient, one code.</strong> The records of the same person in different hospitals are linked, then the identity is replaced by a code.</li>
<li><strong>Two snapshots of each stay.</strong> We keep what was known at 06:00 on Day 1 and, separately, the final state. The model only ever sees the first. This is what prevents it from learning from the future.</li>
<li><strong>The same words everywhere.</strong> Insurance names are mapped to ten categories, and notes become flags. A note that says “does <em>not</em> live alone” must give “no”.</li>
<li><strong>WP1 scope.</strong> We keep adult medical and surgical stays. Newborns, maternity, psychiatry, substance use and rehabilitation are out.</li>
<li><strong>Missing values stay visible.</strong> An unknown insurance is marked “pending”. Dropping the row would remove a real patient from the list.</li>
</ol>
{tab("raw", "Four fields before and after cleaning (invented values).", ["field", "raw", "clean"], [
    ["patient", "record number <code>SMH-8841</code>", "<code>pat_4c12</code>"],
    ["insurance", "<code>&nbsp;excellus medicaid pending&nbsp;</code>", "<code>Medicaid</code>"],
    ["nursing note", "<code>lives alone on 2nd fl, denies prior SNF</code>", "lives alone: yes; came from a nursing home: no"],
    ["length of stay", "<code>120 +</code>, with a limit of 6 days", "120 days, capped: yes, 114 excess days"]])}

<h3>2.4 Data model</h3>
{fig("star", star, "The curated tables: two fact tables (blue) and four dimensions. The data dictionary is in Annex B.")}
<p>The two fact tables of @F:star@ share the identifier of the stay. This lets us compare three things for the same patient: what the model predicted, what the case manager did, and how long the patient really stayed.</p>

<h3>2.5 Data quality</h3>
<p>Four checks run before each list:</p>
<ul>
<li><strong>Unique.</strong> One row per stay, and one limit per diagnosis and severity.</li>
<li><strong>Complete.</strong> Hospital, admission time, age and admission type are present. An alert is raised if a hospital sends no admissions.</li>
<li><strong>Valid.</strong> Only known codes, and nothing recorded after 06:00.</li>
<li><strong>Fresh.</strong> The latest admission from the main emergency departments is no older than 05:30.</li>
</ul>
<p>If a check fails, the list of the previous day stays visible with a warning and the data team is called. Case managers then work as they do today.</p>

<h3>2.6 Governance</h3>
<ul>
<li><strong>Ownership.</strong> The two decision owners own the list and its use. The data team owns the pipeline. Any change of model needs the approval of both owners.</li>
<li><strong>Privacy.</strong> The patient code is made with a secret key (HMAC) that only the hospitals hold, because a plain hash of a record number can be guessed.</li>
<li><strong>Law.</strong> Coded data with admission times can still be protected health information under HIPAA. The cloud therefore needs a business associate agreement with AWS, encryption and access logs [2].</li>
<li><strong>Access.</strong> Case managers see their own hospital, and analysts see coded data. Race and ethnicity are used only to check fairness, never to score.</li>
<li><strong>Traceability.</strong> Each score is stored with its model version and data snapshot, so any flag can be explained later.</li>
<li><strong>Retention.</strong> Raw data moves to low-cost storage after 90 days and is kept for seven years. New York requires at least six for medical records [3].</li>
</ul>

<h3>2.7 Design choices and rejected alternatives</h3>
{tab("choices", "What we chose, what we rejected, and why.", ["we chose", "instead of", "because"], [
    ["one 06:00 batch", "streaming (Kafka), live alerts", "The batch already contains the admissions of the night. Streaming adds cost and changes no decision, and alerts tire people"],
    ["hospital + cloud", "all in the cloud", "Identities do not need to leave the hospital"],
    ["hospital + cloud", "all on-site", "A central server would also work, but one hospital would have to run it for all the others"],
    ["one small container<br>(Polars, scikit-learn)", "Spark cluster", "A day is scored in 18 ms, and all of New York retrains in 96 seconds on one processor"],
    ["small PostgreSQL database", "Redshift warehouse", "About 100,000 stays a year do not need a warehouse"],
    ["simple scheduler", "Airflow", "There are only three jobs: morning, night and month"]])}
<p>Our WP2 design still included Kafka, Redshift and Airflow, at $600–900 a month. We removed them when WP3 showed how light the daily job is.</p>

<h3>2.8 Running cost</h3>
<p>The cloud costs <strong>about $100 a month</strong> at list prices: $45 for the small database and dashboard, $36 for the secure link to the hospitals, $10 for logs and alerts, $5 for 15 minutes of computing a day, and less than $5 for storage. This does not include the connection to the record system, the legal agreements, the hospitals' own servers and the people who maintain the pipeline. These are likely to cost far more than the cloud and must be quoted before the pilot. The main cost remains the time of the case managers, $5.65M a year for all 17 hospitals.</p>

<h3>2.9 Limitations</h3>
<ul>
<li>We assume that 15–20% of the first diagnoses change later. Patients are scored again on Day 3 if the diagnosis changes or if they move to intensive care.</li>
<li>Notes for patients admitted just before 06:00 may be missing, so the model must accept gaps.</li>
<li>The 17 hospitals are not one organisation. Strong Memorial and Highland belong to UR Medicine; Rochester General and Unity belong to Rochester Regional Health. We treat them as one system to have one owner and one KPI. In practice each group must sign its own data agreement.</li>
</ul>
"""

row = lambda n, d: [n, pct(d["recall"], 1), pct(d["precision"], 1), pct(d["excess_capture"], 1), f"{d['kpi_after']:.1f}", musd(d[f"lift_{BASE}"]), musd(d[f"net_{BASE}"])]
ciH = C["model_minus_rule_95ci_2023"]["per_hospital"]
ex = X["wp3_example_patient"]

ch3 = f"""
<h2>3. Data science (WP3)</h2>
<h3>3.1 Experimental setup</h3>
<ul>
<li><strong>Target.</strong> The model answers a yes/no question: will this stay run past its 2017 limit? In 2023 the answer was yes for 24.4% of the stays. It then ranks the patients by risk, and the top 30% go on the list.</li>
<li><strong>Split by time.</strong> We trained the candidates on 2018 (111,559 stays), chose the model on 2019 (107,157), trained the chosen model again on both years (223,694) and tested it on 2023 (94,132). We always test on a later year than we train on, as in real use.</li>
<li><strong>What we left out.</strong> The years 2020–2022, because of COVID, and random cross-validation, because mixing years would let the model learn from the future.</li>
<li><strong>Two measures.</strong> The <em>catch rate</em> is the share of long stays that are on the list. The <em>AUC</em> is the chance that the model ranks a long stay above a normal one: 0.5 is a coin flip and 1.0 is perfect.</li>
</ul>

<h3>3.2 Features</h3>
<p>We use only what is known at admission. Length of stay, destination, cost and procedures are left out: they would give a good score in the test and a useless model on the ward.</p>
<ul>
<li><strong>Live model, 8 fields:</strong> hospital, admission type, arrival through the emergency department, insurance, age group, sex, home area (3-digit zip) and a flag for a missing zip.</li>
<li><strong>With diagnosis, 13 fields:</strong> it adds the diagnosis and its severity. Public data only has the diagnosis coded after discharge, which includes complications during the stay. We therefore read this version as a <strong>ceiling</strong> for what an emergency diagnosis could add.</li>
</ul>

<h3>3.3 Choice of the model</h3>
{tab("cand", "Candidates on the 2019 validation year, with one shared list. The chosen technique is in bold.", ["candidate", "AUC", "long stays caught"], [
    ["random list", "0.500", "30.0%"], ["simple rule from WP1", "0.593", "38.7%"], ["logistic regression, with diagnosis", "0.649", "46.1%"],
    ["random forest, with diagnosis", "0.661", "46.6%"], bold(["gradient boosting, with diagnosis", "0.680", "48.9%"]),
    ["gradient boosting, live model", f"{V['auc']['day1_model']:.3f}", pct(V["day1_model"]["one_list"]["recall"], 1)]], "")}
<p><strong>Gradient boosting</strong> ranked best on 2019 (@T:cand@), handles hospital and diagnosis codes directly and trains in seconds. We rejected <em>predicting the number of days</em>, because a few 100-day stays dominate the error, and <em>clustering</em>, because it does not rank risk. On 2023, random forest and gradient boosting tied at 0.641. This suggests that the limit is the data and not the algorithm.</p>

<h3>3.4 Results on 2023</h3>
{tab("res", "Results of a 30% list on the 2023 test year. The value uses the base case: one day saved per long stay caught and half of the freed beds refilled. In bold, the version we recommend.", ["list", "long stays<br>caught", "flags that<br>are right", "excess days<br>covered", "KPI<br>after", "gain over<br>random", "net value<br>a year"], [
    ["random list", "30.0%", "24.4%", "30.0%", f"{RAND['post_kpi_base']:.1f}", "–", musd(RAND["net"][BASE])],
    "one list per hospital (how it would run)", row("simple rule", RH), bold(row("live model", LH)), row("with diagnosis", DH),
    "one list shared by the 17 hospitals (as presented)", row("simple rule", R1), row("live model", L1), row("with diagnosis", D1),
    "for comparison", ["WP1 goal", "65.0%", pct(GOAL["precision"], 1), "–", f"{KPIG:.1f}", musd(GOAL["lift_over_random"][BASE]), musd(GOAL["net"][BASE])]], "")}
<p><strong>The live model beats a random list, but it stays far from the goal.</strong> With one list per hospital it catches {pct(LH['recall'], 1)} of the long stays, and {pct(LH['precision'], 1)} of its flags are right (@T:res@). It covers more excess days ({pct(LH['excess_capture'], 1)}) than long stays, because it tends to find the longer ones. The gap to the goal remains at any list size (@F:gains@): even a list with half of the patients would catch only {pct(M['deciles_10_lower_bound'][4]['cum_recall'])} of the long stays.</p>
{fig("gains", fig_gains(), "Share of the long stays caught against the size of the list (2023, one shared list).")}

<h3>3.5 One list per hospital, or one for all?</h3>
<p>We first tested one list shared by the 17 hospitals. While preparing this memo we looked at where its flags go: <strong>{pct(L1['hub_share_of_flags'], 1)} of them fall in the four hubs</strong>, and even there they are uneven (@F:hubs@). Long stays are as common at Rochester General as at Strong Memorial, but the shared list flags only 4% of its patients. The reason is that the model learned the differences between hospitals from 2018–2019, when Rochester General had the lowest rate of the four (18%). By 2023 this rate was 26%.</p>
{fig("hubs", fig_hubs(), "Real long stays, and patients flagged when the 17 hospitals share one list. With one list per hospital, every hospital flags 30%.")}
<p><strong>We therefore recommend one list per hospital.</strong> Each team gets a steady workload, and an old hospital effect can no longer hide a whole hospital. The price is small: the catch rate falls from {pct(L1['recall'], 1)} to {pct(LH['recall'], 1)}, and the value from {plain(L1[f'net_{BASE}'])} to {plain(LH[f'net_{BASE}'])}. The 2019 data shows the same direction ({pct(V["day1_model"]["one_list"]["recall"])} against {pct(V["day1_model"]["per_hospital"]["recall"])}). Inside the four hubs the loss disappears: separate lists catch {num(HUB['tp'])} long stays, against {num(M['pilot_4_hospitals']['eval_lower_30']['tp'])} for one list shared by the hubs.</p>

<h3>3.6 Is the model better than a simple rule?</h3>
<p>The rule is a hand-made score from WP1. It gives points for a hub hospital, an emergency, Medicare or Medicaid, and age over 50. It is a serious competitor.</p>
<ul>
<li><strong>With one shared list, the two catch about the same number of long stays:</strong> {pct(R1['recall'], 1)} for the rule and {pct(L1['recall'], 1)} for the model, a difference within noise. The rule is even worth slightly more in the base case ({plain(R1[f'net_{BASE}'])} against {plain(L1[f'net_{BASE}'])}), although the model covers more excess days.</li>
<li><strong>With one list per hospital, the model is better on both counts:</strong> {pct(LH['recall'], 1)} against {pct(RH['recall'], 1)} of the long stays, and {pct(LH['excess_capture'], 1)} against {pct(RH['excess_capture'], 1)} of the excess days. The gain in long stays is small, between {100 * ciH['recall'][0]:.1f} and {100 * ciH['recall'][1]:.1f} points (95% interval).</li>
<li><strong>The model can learn from new data.</strong> With a diagnosis it reaches {pct(DH['recall'], 1)}. A rule would need new points, set by hand, for each new field.</li>
</ul>
<p>The model earns its place mainly through what the pilot can add to it. If the new data brings no gain, the hospitals should use the rule, which is simpler.</p>

<h3>3.7 What drives the score</h3>
<p><strong>The hospital carries 41% of the signal</strong> (@F:drivers@, left). Part of this may be how each hospital works, and part may be harder cases, which public data cannot separate. It is also the input that ages fastest, as Rochester General shows, so the pilot must retrain on recent years.</p>
{fig("drivers", fig_drivers(), f"Live model. Left: permutation importance of each input. Right: Shapley values for a real 2023 patient, who then stayed {ex['actual_los']} days against a limit of {ex['p75_ruler']:.0f} and left for a nursing home.")}
<p><strong>Every flag comes with its reasons</strong> (@F:drivers@, right). The risk of this patient starts from the average of 18% and each factor adds to it, up to 28%. The average is 18% and not 24% because the model learned from 2018–2019, when long stays were rarer.</p>

<h3>3.8 Fairness</h3>
<p>Medicaid covers people with low income and has one of the highest rates of excess days (212 per 100). Yet the live model misses most of its long stays, and the simple rule misses even more (@F:fair@). More than half of the Medicaid patients are under 50, and without a diagnosis the model relies on age and insurance. A diagnosis closes most of the gap: the Medicaid catch rate reaches {pct(md(DH) / mc(DH))} of the Medicare one. By race the gap is small: {pct(LH['recall_by_race']['White'])} of the long stays are caught for White patients and {pct(LH['recall_by_race']['Black/African American'])} for Black patients.</p>
{fig("fair", fig_fair(), "Share of the long stays caught, by insurance, with one list per hospital.")}

<h3>3.9 Cost of the errors and uncertainty</h3>
<ul>
<li><strong>A false alarm costs $200:</strong> a review that was not needed, with no harm to the patient. There are {num(LH['flagged'] - LH['tp'])} a year, about seven in ten flags.</li>
<li><strong>A missed long stay costs about $1,554</strong> in the base case, 7.8 times more. There are {num(E['n_prolonged'] - LH['tp'])} a year.</li>
</ul>
<p>A list with many false alarms can therefore still pay. In the base case it is enough that 13% of the flagged patients stay too long, and the live model reaches {pct(LH['precision'])}.</p>
<p><strong>The economic assumptions matter far more than the statistical error.</strong> The AUC of the live model has a 95% range of only 0.597–0.606. The value, in contrast, runs from {musd(LH[f'net_{CASH}'])} to {musd(LH[f'net_{OPT}'])} (@T:sumvalue@). If a flag costs $400 instead of $200, the base case falls to {plain(net400)}.</p>

<h3>3.10 What would close the gap to 65%</h3>
<p>As a rough guide, catching 65% of the long stays with a 30% list needs an AUC of about 0.82, and the live model is at 0.60. Four pieces of Day-1 information are missing from public data (@T:gap@).</p>
{tab("gap", "Information missing from public data, to be added one at a time in the pilot.", ["missing information", "why it should help", "evidence so far"], [
    ["emergency diagnosis", "It says how ill the patient is", f"The discharge diagnosis raises the catch rate from {pct(LH['recall'])} to {pct(DH['recall'])}, and for Medicaid from {pct(md(LH))} to {pct(md(DH))}"],
    ["lives alone, came from a nursing home", "It predicts the need for care after the hospital", "Patients who need that care hold 75% of the excess days"],
    ["past admissions", "Frequent patients are often frail", "Not testable: no patient identifier"],
    ["open nursing-home beds, by insurance", "A place may not exist", "Not testable: no daily source"]], "left wrap")}
<p>We do not promise 65%. Even the diagnosis taken from the final record leaves us at {rng(DH['recall'], D1['recall'])}. The pilot will show what each source adds.</p>
"""

ch4 = f"""
<h2>4. Exploitation (WP4)</h2>
<h3>4.1 How the list is used</h3>
{fig("screen", img(HERE / "figures/team_final/worklist_day1.png", "Morning worklist prototype with five invented patients, their risk, reasons, suggested action and claim buttons", "92%"), "Prototype of the morning list, with invented patients. Notes and nursing-home beds are shown as they would look once connected.")}
<p>The list opens at <strong>07:00</strong> and shows the top 30% of the new patients of that hospital, with the reasons and a suggested step (@F:screen@). At 07:30 the flagged patients are discussed at the ward meeting. By 08:00 the case manager has marked each patient as <em>Claim</em> or <em>Not relevant</em>, with a reason. The nursing-home request, the family meeting or the home-care set-up follow on Day 1 or 2. Once a month the Director of Patient Flow receives a report on the KPI, the accuracy and the fairness of the list. Three choices make it easy to adopt:</p>
<ul>
<li><strong>One list and no alerts.</strong> Case managers plan at the start of the shift. Alerts during the day would be ignored.</li>
<li><strong>Inside the system they already use.</strong> There is no new application and no second password.</li>
<li><strong>The model ranks and the case manager decides.</strong> The list never discharges anyone. “Not relevant” is a valid answer, and its reasons help us improve the model.</li>
</ul>

<h3>4.2 The pilot</h3>
<p>We start in the four hubs, with about {hub_flags_day:.0f} flags a day. They hold 89% of the excess days and, in our test, {pct(HUB[f'net_{BASE}'] / LH[f'net_{BASE}'])} of the value of the full programme ({plain(HUB[f'net_{BASE}'])} of {plain(LH[f'net_{BASE}'])}). Adding the other 13 hospitals later brings little extra value.</p>
<ol>
<li><strong>Silent test, Days 1–45.</strong> We connect the data one source at a time: diagnosis, notes, past admissions and nursing-home beds. We retrain on recent years and compare each version with the live model and with the simple rule. We also record when planning starts today. The best version goes live.</li>
<li><strong>Live test, Days 46–90.</strong> Half of the wards use the list, and similar wards work as today. Each case manager gets one hour of training, and each hospital has one champion. It ends with <strong>Decision 1:</strong> do we continue in the hubs?</li>
<li><strong>Proof of value, about nine months of live use.</strong> The same comparison continues until the days saved are clear. It ends with <strong>Decision 2:</strong> do we extend to other hospitals?</li>
</ol>
<p><strong>Why Day 90 is too early to judge the value.</strong> In our presentation, the Day-90 checks included the days saved. We have since tested whether 45 live days are enough, and they are not. Stays vary so much that 45 days can only reveal a saving of about {P['day1_model']['smallest_detectable_days']:.1f} days per long stay. Showing one day takes about {days_1 / 30.4:.0f} months of live use in the four hubs, and showing half a day takes about {days_05 / 365:.0f} years. Day 90 can tell us whether the list works in practice, but not what it is worth.</p>

<h3>4.3 The two decisions</h3>
{tab("gate", "Checks for the two decisions. If one fails, we improve the model or stop; we do not extend.", ["check", "pass if", "today"], [
    "Decision 1, on Day 90: continue in the hubs?",
    ["data arrives on time", "≥ 99% of mornings", "–"], ["AUC in the silent test", "≥ 0.68", "0.60"],
    ["flagged patients claimed by 08:00", "≥ 75%", "–"], ["flags that are right", "≥ 42%", f"{pct(HUB['precision'])} in the hubs"],
    ["Medicaid catch rate, compared with Medicare", "≥ 80% of it", f"{pct(md(HUB) / mc(HUB))} in the hubs"],
    ["returns within 30 days, deaths", "no worse than in the control wards", "–"],
    "Decision 2, after about nine months: extend to other hospitals?",
    ["days saved per long stay caught", "≥ 0.5, with a 95% interval above zero", "unknown"], ["freed bed-days used again", "≥ 40%", "unknown"],
    ["time per flagged patient", "about 3 hours or less", "unknown"], ["all checks of Decision 1", "still pass", "–"]])}
<ul>
<li><strong>42% of right flags</strong> means catching about {pct(gate_recall)} of the long stays in the hubs. If the other thresholds are only just met, each $200 flag then returns about ${gate_flag_value:.0f}.</li>
<li><strong>An AUC of 0.68</strong> is what the version with a diagnosis reached on 2019 data.</li>
<li><strong>80% of the Medicare rate</strong> is a common reference for equal treatment, and the version with a diagnosis already reaches it ({pct(md(DHUB) / mc(DHUB))} in the hubs).</li>
<li><strong>The safety check</strong> is there because a shorter stay only helps if the patient does not come back.</li>
</ul>

<h3>4.4 Monitoring</h3>
{tab("mon", "What we watch after the start, and what we do when it goes wrong.", ["what", "indicator", "how often", "if it goes wrong"], [
    ["data", "sources on time, share of missing notes", "daily", "warning on the list, data team called"],
    ["use", "claimed by 08:00, “Not relevant” and why", "weekly", "the champion talks to the ward"],
    ["model", "right flags, long stays caught, drift by hospital", "monthly", "retrain early, or return to the rule"],
    ["fairness", "catch rate by insurance and race", "monthly", "review the inputs, inform the owners"],
    ["safety", "returns within 30 days, deaths", "monthly", "stop the list on that ward"],
    ["outcome", "<strong>excess days per 100 admissions</strong>, days saved, beds reused", "monthly", "the owners decide"]])}
<p>The model is retrained every year, or earlier if a hospital drifts. The 2017 ruler does not change, so the KPI remains comparable with 192.8.</p>

<h3>4.5 Impact on the WP1 KPI</h3>
<p>The live model takes us <strong>{share_goal} of the way</strong> to the goal (@F:kpi@). With a diagnosis this becomes {rng(goal_kpi(DH), goal_kpi(D1))}. In money, the live model delivers {rng(goal_val(LH), goal_val(L1))} of the {plain(GOAL['net'][BASE])} promised in WP1.</p>
{fig("kpi", fig_kpi(), "Fall in the KPI from the 2023 baseline of 192.8, if each long stay caught is shortened by one day.")}

<h3>4.6 Risks and limitations</h3>
<ul>
<li><strong>No days are saved,</strong> because the delay lies outside the hospital and there is no nursing-home place. The control wards show it, the claim reasons record it, and we stop before extending.</li>
<li><strong>Freed beds stay empty,</strong> and the programme loses about $2.5M a year. This is why the reuse of beds is a condition of Decision 2.</li>
<li><strong>Too many false alarms</strong> make case managers stop trusting the list. It is capped at 30%, shows its reasons and is reviewed every month.</li>
<li><strong>Medicaid patients are missed.</strong> The diagnosis is connected first, and a fixed threshold applies on Day 90.</li>
<li><strong>Staff follow the score blindly.</strong> The training covers this, and a case manager can always add a patient who is not on the list.</li>
<li><strong>The KPI cannot see when a patient was medically ready to leave.</strong> We judge the pilot by comparing wards, and not by the KPI alone.</li>
</ul>

<h2>5. Conclusions</h2>
<ul>
<li>Long stays cost the 17 hospitals 192.8 excess bed-days per 100 admissions, 78% more than in 2017. The problem is concentrated in patients who need care after the hospital and in four hospitals, so there is a clear place to start.</li>
<li>One batch each morning is enough to deliver the list. Names never leave the hospital, and the cloud costs about $100 a month. The real cost is the time of the case managers.</li>
<li>With the data available today, the model catches {rng(LH['recall'], L1['recall'])} of the long stays and not the 65% we aimed for. It beats a random list clearly and a simple rule only narrowly. A better algorithm does not close the gap; better Day-1 data may.</li>
<li>One list per hospital is safer than one shared list. It costs little in accuracy, and no hospital disappears because of old data.</li>
<li>The value is {plain(LH[f'net_{BASE}'])} a year in the base case, but negative if the freed beds stay empty. Only a pilot with control wards can tell which one is true, and it needs about nine months of live use.</li>
<li><strong>Our recommendation is to improve first and then prove.</strong> We advise against a rollout now, because the goal is not met and Medicaid patients are missed too often. We also advise against stopping, because the missing data exists inside the hospitals and the first 90 days cost about ${pilot_live_cost / 1e3:.0f},000 of staff time, against $5.65M a year for a full rollout. The next step is a yes from the two owners to the silent test in the four hubs.</li>
</ul>
"""

annex = f"""
<h2 class="pb">Annex A. Assumptions and changes</h2>
{tab("assum", "Numbers that are assumptions and not measurements.", ["assumption", "value", "basis", "if it is wrong"], [
    ["long stays caught (goal)", "65%", "a target set in WP1", "the goal changes, the measured results do not"],
    ["days saved per long stay caught", "1.0", "none in these hospitals", f"break-even at {be_days:.2f} days with 50% of the beds refilled"],
    ["freed beds refilled", "50%", "none in these hospitals", f"break-even at {pct(be_refill)} with one day saved"],
    ["cost per flagged patient", "$200", "about 3 hours of staff time", f"at $400 the base case is {plain(net400)}"],
    ["variable share of hospital cost", "16%", "published study [1]", "a higher share raises the cash part and lowers the capacity part"],
    ["case managers", "about 45", "our estimate", "the workload per person changes"],
    ["first diagnoses that change", "15–20%", "our estimate", "more patients are scored again on Day 3"],
    ["cloud cost", "$100 a month", "list prices", "minor effect"]])}
{tab("changes", "What changed since the presentation of 17 December.", ["topic", "presentation", "this memo", "reason"], [
    ["list", "one for the 17 hospitals", "one per hospital", "a shared list puts 99.5% of the flags in four hospitals and misses Rochester General"],
    ["result", f"39% caught, {plain(L1[f'net_{BASE}'])}", f"{rng(LH['recall'], L1['recall'])}, {plain(LH[f'net_{BASE}'])} to {plain(L1[f'net_{BASE}'])}", "effect of one list per hospital"],
    ["value check", "on Day 90", "after about nine months live", "45 days cannot show a saving of one day"],
    ["accuracy check", "more than 39% caught", f"at least 42% right flags (about {pct(gate_recall)} caught in the hubs)", "a pilot must improve on today's result"],
    ["fairness check", "Medicaid close to Medicare", "at least 80% of the Medicare rate", "a check needs a number"],
    ["nursing-home beds", "daily public source", "agreed directly with the nursing homes", "the public file is weekly, published monthly, with no insurance data"]])}
<p><strong>How we estimated the length of the pilot.</strong> We compare two equal groups of long stays in the four hubs, with a 5% error rate and an 80% chance of finding a real effect. Stays are capped at 60 days, which gives a standard deviation of {P['sd_los_long_stays_cap60']:.1f} days. The estimate ignores differences between wards, so the real pilot may need somewhat longer.</p>

<h2 class="pb">Annex B. Data dictionary</h2>
{tab("dict", "Fields of the curated tables. “Facts” means both fact tables, and “completed” the table of finished stays.", ["field", "table", "type", "known on<br>Day&nbsp;1", "meaning and rule"], [
    ["<code>encounter_id</code>", "facts", "text", "yes", "identifier of the stay; unique, never empty"],
    ["<code>master_patient_id</code>", "facts", "text", "yes", "coded patient identifier across the 17 hospitals"],
    ["<code>permanent_facility_id</code>", "facts", "text", "yes", "six-digit New York hospital code; <strong>model input</strong>"],
    ["<code>admit_ts</code>", "worklist", "time", "yes", "admission time; must be before 06:00 on Day 1"],
    ["<code>type_of_admission</code>", "worklist", "text", "yes", "emergency, urgent, elective or trauma; <strong>model input</strong>"],
    ["<code>emergency_department_indicator</code>", "worklist", "Y/N", "yes", "arrived through the emergency department; <strong>model input</strong>"],
    ["<code>payment_typology_1</code>", "worklist", "text", "yes", "main insurance; <strong>model input</strong>"],
    ["<code>age_group</code>, <code>gender</code>", "patient", "text", "yes", "four adult age groups; sex; <strong>model inputs</strong>"],
    ["<code>zip_code_3_digits</code>, <code>is_missing_zip</code>", "patient", "text, Y/N", "yes", "home area, and a flag when it is missing; <strong>model inputs</strong>"],
    ["<code>provisional_drg_sev_key</code>", "worklist", "text", "yes", "working diagnosis and severity; added in the pilot"],
    ["<code>lives_alone_flag</code>, <code>prior_nursing_home_flag</code>", "worklist", "Y/N", "yes", "from the nursing note, read on-site; added in the pilot"],
    ["<code>open_snf_beds_nearby</code>", "worklist", "number", "yes", "open nursing-home beds that accept the patient's insurance; added in the pilot"],
    ["<code>prolonged_risk_score</code>, <code>daily_hospital_rank</code>", "worklist", "number", "yes", "model output, and position in the list of the hospital"],
    ["<code>case_manager_status</code>", "worklist", "text", "from 07:00", "claimed, or not relevant with a reason"],
    ["<code>los</code>, <code>los_capped</code>", "completed", "number, Y/N", "no", "days in hospital; the flag marks 120 days or more"],
    ["<code>final_drg_sev_key</code>", "completed", "text", "no", "final diagnosis group and severity (1–4)"],
    ["<code>p75_used</code>", "ruler", "number", "fixed", "2017 limit; uses the diagnosis group alone if there are fewer than 30 stays, and the limit of the severity level for codes created after 2017 (7.8% of stays)"],
    ["<code>excess_bed_days</code>", "completed", "number", "no", "days above the limit, never below zero; <strong>basis of the KPI</strong>"],
    ["<code>patient_disposition</code>, <code>kpi_eligible</code>", "completed", "text, Y/N", "no", "destination; “no” for deaths and acute transfers; never a model input"],
    ["<code>had_day1_planning</code>", "completed", "Y/N", "no", "planning started on Day 1; comes from the claim"],
    ["<code>total_costs</code>", "completed", "number", "no", "estimated cost of the stay; never a model input"],
    ["<code>census_deprivation_decile</code>", "patient", "1–10", "yes", "deprivation of the home area; not used by the model"],
    ["<code>race</code>, <code>ethnicity</code>", "patient", "text", "yes", "fairness checks only; never a model input"]], "left wrap long")}

<h2 class="pb">Annex C. References</h2>
<ol>
<li>Roberts RR, et al. Distribution of variable vs fixed costs of hospital care. <em>JAMA</em>. 1999;281(7):644–649. <a href="https://jamanetwork.com/journals/jama/fullarticle/188795">jamanetwork.com/journals/jama/fullarticle/188795</a></li>
<li>US Department of Health and Human Services. HIPAA Privacy Rule, 45 CFR 164.504(e) (business associate agreements) and 164.514 (de-identification).</li>
<li>New York State. 10 NYCRR 405.10, Medical records.</li>
<li>Health Data NY. Nursing Home Weekly Bed Census: Beginning 2009. <a href="https://health.data.ny.gov/d/uhyy-xp9s">health.data.ny.gov/d/uhyy-xp9s</a> (description checked in December 2026).</li>
<li>Health Data NY. Hospital Inpatient Discharges (SPARCS De-Identified), 2016–2021 and 2023. The 2023 file: <a href="https://health.data.ny.gov/d/46xm-urtu">health.data.ny.gov/d/46xm-urtu</a></li>
<li>New York State Department of Health. SPARCS overview. <a href="https://www.health.ny.gov/statistics/sparcs/">health.ny.gov/statistics/sparcs</a></li>
</ol>
"""

CONTENTS = ["Executive summary", "1. Business case (WP1)", "2. Data engineering (WP2)", "3. Data science (WP3)", "4. Exploitation (WP4)", "5. Conclusions",
            "Annex A. Assumptions and changes", "Annex B. Data dictionary", "Annex C. References"]


def cover(pages):
    rows = "".join(f'<tr class="top"><td>{t}</td><td>{pages[t]}</td></tr>' for t in CONTENTS)
    return f"""<section class="cover"><h1>Planning Hospital Discharge on Day 1</h1>
<div class="subtitle">Data Analysis – Executive Memo</div>
<div class="subtitle">Universidad Politécnica de Madrid, December 2026</div>
<div class="names">Andrea Brugnera, Jin fa Zheng</div><div class="authors">Team E</div>
<p>A daily risk list to shorten long stays in the 17 hospitals of the Finger Lakes region (New York): what it is worth, and what must be proved before it is rolled out. For the Director of Patient Flow and the Head of Case Management.</p>
<h2>Contents</h2><table class="toc">{rows}</table></section>"""


def build(pages):
    body = cover(pages) + summary + ch1 + ch2 + ch3 + ch4 + annex
    name = {"T": "Table", "F": "Figure"}
    body = re.sub(r"@([TF]):(\w+)@", lambda m: f"{name[m.group(1)]}&nbsp;{LABEL[m.group(1) + ':' + m.group(2)]}", body)
    body = "".join(x if x.startswith("<") else re.sub(r"(?<=[A-Za-z])'(?=[a-z ])", "’", x)
                   for x in re.split(r"(<svg.*?</svg>|<[^>]+>)", body, flags=re.S))
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Planning Hospital Discharge on Day 1 – Executive Memo, Team E</title>'
            f"<style>{CSS}</style></head><body>{body}</body></html>")


def print_pdf(html):
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "memo.html"
        page.write_text(html)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--generate-pdf-document-outline",
                        f"--user-data-dir={tmp}/profile", f"--print-to-pdf={OUT}", page.as_uri()], check=True, capture_output=True, timeout=90)


# Page numbers shown in the contents table (Chrome cannot compute them). Check them in the PDF if the text changes.
PAGES = dict(zip(CONTENTS, [2, 4, 6, 9, 13, 16, 17, 18, 19]))
print_pdf(build(PAGES))
print("Wrote", OUT, f"{OUT.stat().st_size / 1e6:.1f} MB")
