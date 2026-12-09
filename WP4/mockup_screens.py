"""
Web-app mockup screens for WP4 (HTML/CSS -> PNG via headless Chrome).

  worklist.html   07:00 case-manager worklist
  patient.html    patient detail: why flagged + Day-1 checklist
  dashboard.html  monthly monitoring dashboard (Director of Patient Flow)

Worklist and dashboard values are illustrative; the patient detail uses the real
de-identified WP3 example and the insurance check uses real WP3 2023 results.
"""
import subprocess
from pathlib import Path

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
VIEW_W, VIEW_H = 1500, 650

NAVY, BLUE, TERRA, GREEN, AMBER, PEACH = "#16253D", "#2D6A93", "#B8462B", "#1E6B45", "#94580A", "#F0A47E"

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:transparent;width:1500px;height:650px;overflow:hidden}
body{font-family:-apple-system,"SF Pro Text","Helvetica Neue",Arial,sans-serif;color:#1d2433;
     -webkit-font-smoothing:antialiased;padding:8px 14px 20px}
b{font-weight:650}
.app{width:100%;height:100%;display:flex;border-radius:18px;overflow:hidden;background:#F6F5F1;
     box-shadow:0 14px 34px rgba(22,37,61,.20),0 2px 6px rgba(22,37,61,.08);border:1px solid rgba(22,37,61,.10)}
.side{width:66px;background:#16253D;display:flex;flex-direction:column;align-items:center;padding:16px 0;gap:8px}
.logo{width:38px;height:38px;border-radius:11px;background:linear-gradient(135deg,#F0A47E,#B8462B);color:#fff;
      font-weight:800;display:grid;place-items:center;font-size:13px;letter-spacing:-.02em;margin-bottom:16px;
      box-shadow:0 4px 12px rgba(184,70,43,.45)}
.nav{width:40px;height:40px;border-radius:11px;display:grid;place-items:center;color:#7D8BA3;position:relative}
.nav.on{background:rgba(255,255,255,.12);color:#fff}
.nav.on:before{content:"";position:absolute;left:-13px;top:10px;width:3px;height:20px;border-radius:2px;background:#F0A47E}
.nav svg{width:20px;height:20px}
.dot{position:absolute;top:7px;right:7px;width:8px;height:8px;border-radius:50%;background:#F0A47E;border:2px solid #16253D}
.side .sp{flex:1}
.me{width:34px;height:34px;border-radius:50%;background:linear-gradient(135deg,#2D6A93,#5B8DB8);color:#fff;font-size:12px;
    font-weight:700;display:grid;place-items:center;border:2px solid rgba(255,255,255,.25)}
.main{flex:1;display:flex;flex-direction:column;padding:18px 24px 16px;min-width:0}
.top{display:flex;align-items:center;gap:14px;margin-bottom:14px}
.crumb{font-size:12px;color:#8A93A1;margin-bottom:3px;font-weight:500}
.top h1{font-size:21px;font-weight:700;letter-spacing:-.015em;color:#16253D}
.top .sub{font-size:12.5px;color:#6B7482;margin-top:2px}
.search{margin-left:auto;width:250px;height:36px;border-radius:10px;background:#fff;border:1px solid #E6E2D9;display:flex;
        align-items:center;gap:8px;padding:0 11px;color:#9AA3B0;font-size:13px}
.search svg{width:15px;height:15px}
.kbd{margin-left:auto;font-size:10.5px;border:1px solid #E6E2D9;border-radius:5px;padding:1px 5px;color:#9AA3B0}
.pillbtn{height:36px;border-radius:10px;background:#fff;border:1px solid #E6E2D9;display:flex;align-items:center;gap:7px;
         padding:0 12px;font-size:12.5px;color:#3C4757;font-weight:550;white-space:nowrap}
.live{width:8px;height:8px;border-radius:50%;background:#2BA36B;box-shadow:0 0 0 3px rgba(43,163,107,.18)}
.card{background:#fff;border:1px solid #ECE8DF;border-radius:14px;box-shadow:0 1px 2px rgba(22,37,61,.04)}
.h3{font-size:13.5px;font-weight:700;color:#16253D;letter-spacing:-.005em}
.muted{color:#8A93A1}
.chip{display:inline-flex;align-items:center;gap:5px;height:22px;padding:0 9px;border-radius:11px;font-size:11.5px;
      font-weight:550;white-space:nowrap}
.c-grey{background:#F1EFE9;color:#4A5466}.c-terra{background:#F9EBE6;color:#B8462B}.c-amber{background:#FBF2E3;color:#94580A}
.c-blue{background:#E9F0F5;color:#2D6A93}.c-green{background:#E6F2EC;color:#1E6B45}
.btn{height:30px;border-radius:9px;display:inline-flex;align-items:center;justify-content:center;gap:6px;font-size:12.5px;
     font-weight:650;padding:0 14px;white-space:nowrap}
.btn-p{background:#2D6A93;color:#fff;box-shadow:0 2px 6px rgba(45,106,147,.35)}
.btn-g{background:#fff;color:#4A5466;border:1px solid #E1DDD3}
.ai{background:linear-gradient(155deg,#16253D 0%,#22406A 62%,#2D6A93 100%);color:#E8EDF4;border-radius:14px;position:relative;overflow:hidden}
.ai:after{content:"";position:absolute;right:-40px;top:-50px;width:160px;height:160px;border-radius:50%;
          background:radial-gradient(circle,rgba(240,164,126,.35),rgba(240,164,126,0) 70%)}
.ai .k{display:flex;align-items:center;gap:7px;font-size:11px;font-weight:700;letter-spacing:.08em;color:#F0A47E;text-transform:uppercase}
.ai b{color:#fff}
"""

ICONS = {
    "list": '<path d="M8 6h12M8 12h12M8 18h12"/><circle cx="4" cy="6" r="1.2"/><circle cx="4" cy="12" r="1.2"/><circle cx="4" cy="18" r="1.2"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>',
    "chart": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "bed": '<path d="M3 18V6M3 14h18v4M21 14v-3a3 3 0 0 0-3-3h-7v6"/><circle cx="7" cy="11" r="2"/>',
    "bell": '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 21h4"/>',
    "gear": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    "spark": '<path d="M12 2l2.2 6.3L20.5 10l-6.3 2.2L12 18.5l-2.2-6.3L3.5 10l6.3-1.7z"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7"/>',
    "cal": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "home": '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>',
    "people": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c1-3.5 3.5-5 6.5-5s5.5 1.5 6.5 5"/><circle cx="17" cy="9" r="2.5"/><path d="M17 14c2.3 0 4 1.3 4.8 4"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "x": '<path d="M6 6l12 12M18 6L6 18"/>',
    "warn": '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/>',
    "filter": '<path d="M3 5h18l-7 8v6l-4 2v-8z"/>',
}


def icon(name, size=18, color="currentColor", sw=1.9, fill="none"):
    f = color if name == "spark" else fill
    return (f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="{f}" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


def ring(pct, color, size=38, sw=4.2, font=11.5, track="#EEEBE4", label=None):
    r = (size - sw) / 2
    c = 2 * 3.14159 * r
    lab = label if label is not None else f"{pct:.0f}%"
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            f'<circle cx="{size/2}" cy="{size/2}" r="{r}" fill="none" stroke="{track}" stroke-width="{sw}"/>'
            f'<circle cx="{size/2}" cy="{size/2}" r="{r}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" '
            f'stroke-dasharray="{c*pct/100:.2f} {c:.2f}" transform="rotate(-90 {size/2} {size/2})"/>'
            f'<text x="50%" y="50%" text-anchor="middle" dominant-baseline="central" font-size="{font}" font-weight="700" '
            f'fill="#16253D" font-family="-apple-system,Helvetica Neue">{lab}</text></svg>')


def spark(vals, color, w=110, h=30, lo=None, hi=None):
    lo = min(vals) if lo is None else lo
    hi = max(vals) if hi is None else hi
    pts = [(i * w / (len(vals) - 1), h - 3 - (v - lo) / (hi - lo + 1e-9) * (h - 6)) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    gid = "g" + color.strip("#")
    return (f'<svg width="{w}" height="{h}"><defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{color}" stop-opacity=".25"/><stop offset="1" stop-color="{color}" stop-opacity="0"/>'
            f'</linearGradient></defs><polygon points="0,{h} {line} {w},{h}" fill="url(#{gid})"/>'
            f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="3" fill="{color}"/></svg>')


def shell(active, body):
    navs = [("list", "worklist", True), ("user", "patient", False), ("bed", "beds", False),
            ("chart", "dashboard", False), ("bell", "alerts", False)]
    nav_html = "".join(
        f'<div class="nav{" on" if key == active else ""}">{icon(ic, 20)}{"<span class=dot></span>" if dot else ""}</div>'
        for ic, key, dot in navs)
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="app">'
            f'<div class="side"><div class="logo">D1</div>{nav_html}<div class="sp"></div>'
            f'<div class="nav">{icon("gear", 20)}</div><div class="me">JM</div></div>'
            f'<div class="main">{body}</div></div></body></html>')


def search_box(text="Search patient, bed or ward"):
    return f'<div class="search">{icon("search", 15)}{text}<span class="kbd">⌘K</span></div>'


# =============================================================================
# B · Worklist
# =============================================================================
def band(p):
    if p >= 50:
        return "Very high", TERRA, "c-terra"
    if p >= 40:
        return "High", AMBER, "c-amber"
    return "Elevated", BLUE, "c-blue"


WORKLIST = [
    ("R. K.", "4W-03", "70+", "Emergency", "Medicare", 61, ["Heart failure · sev. 3", "Lives alone"], ("home", "Nursing-home referral"), "claimed 07:41"),
    ("M. S.", "4E-02", "70+", "Emergency", "Medicare", 56, ["Hip fracture", "Prior nursing home"], ("bed", "Rehab bed request"), "claimed 07:48"),
    ("D. P.", "6W-14", "70+", "Emergency", "Medicare", 51, ["Spinal surgery · sev. 3", "ED arrival"], ("home", "Nursing-home referral"), "open*"),
    ("L. T.", "5E-17", "50–69", "Urgent", "Medicaid", 46, ["COPD · sev. 3", "Lives alone"], ("people", "Social work referral"), "open"),
    ("A. B.", "3W-08", "50–69", "Emergency", "Blue Cross", 42, ["Stroke · sev. 2", "Emergency arrival"], ("bed", "Rehab assessment"), "open"),
    ("G. H.", "6E-11", "70+", "Emergency", "Medicare", 38, ["Pneumonia · sev. 2", "Age 70+"], ("home", "Home-care check"), "open"),
    ("S. W.", "2W-05", "50–69", "Emergency", "Medicaid", 35, ["Kidney failure · sev. 3"], ("people", "Family meeting"), "not relevant"),
]
AVATAR_COLS = ["#B8462B", "#94580A", "#2D6A93", "#1E6B45", "#6B5B95", "#3C4757", "#8A6A3A"]


def worklist_html():
    grid = "grid-template-columns:22px 216px 128px 1fr 190px 122px"
    rows = []
    for i, (ini, bed, age, arr, ins, p, reasons, (aic, act), st) in enumerate(WORKLIST):
        lab, col, chip = band(p)
        sel = st.endswith("*")
        st = st.rstrip("*")
        if st.startswith("claimed"):
            status = f'<span class="chip c-green" style="height:26px;padding:0 10px">{icon("check", 13, GREEN, 2.6)}Claimed {st.split()[1]}</span>'
        elif st == "open":
            status = f'<span class="btn btn-p">Claim {icon("arrow", 13, "#fff", 2.4)}</span>'
        else:
            status = '<span class="chip c-grey" style="height:26px">Not relevant</span>'
        rs = "".join(f'<span class="chip c-grey">{r}</span>' for r in reasons)
        bg = "background:#F1F6FA;box-shadow:inset 3px 0 0 #2D6A93;" if sel else ""
        rows.append(f'''
        <div style="display:grid;{grid};align-items:center;gap:12px;height:51px;padding:0 16px;border-top:1px solid #F0EDE6;{bg}">
          <div style="font-size:12px;color:#9AA3B0;font-weight:600">{i+1}</div>
          <div style="display:flex;align-items:center;gap:10px">
            <div style="width:32px;height:32px;border-radius:50%;background:{AVATAR_COLS[i]}1A;color:{AVATAR_COLS[i]};font-size:11.5px;font-weight:750;display:grid;place-items:center">{ini.replace(" ", "")}</div>
            <div><div style="font-size:13.5px;font-weight:650;color:#16253D">{ini} <span style="color:#9AA3B0;font-weight:500">· Bed {bed}</span></div>
            <div style="font-size:11.5px;color:#7A8392;margin-top:1px;white-space:nowrap">{age} · {arr} · {ins}</div></div></div>
          <div style="display:flex;align-items:center;gap:9px">{ring(p, col, 36, 4, 10.5)}<span style="font-size:12px;font-weight:650;color:{col}">{lab}</span></div>
          <div style="display:flex;gap:6px;flex-wrap:nowrap;overflow:hidden">{rs}</div>
          <div style="display:flex;align-items:center;gap:8px;font-size:12.5px;color:#3C4757;font-weight:550"><span style="width:26px;height:26px;border-radius:8px;background:#F4F2EC;display:grid;place-items:center;color:#6B7482">{icon(aic, 15)}</span>{act}</div>
          <div style="text-align:right">{status}</div>
        </div>''')

    stats = [
        ("71", "overnight admissions", "#16253D", ""),
        ("21", "flagged · top 30%", TERRA, ""),
        ("9 / 21", "claimed by the team", GREEN, f'<div style="height:5px;border-radius:3px;background:#EEEBE4;margin-top:7px"><div style="width:43%;height:100%;border-radius:3px;background:linear-gradient(90deg,#1E6B45,#38A169)"></div></div>'),
        ("06:30", "scores refreshed · data complete", BLUE, ""),
    ]
    stat_html = "".join(f'''
      <div class="card" style="flex:1;padding:11px 16px">
        <div style="font-size:20px;font-weight:750;color:{c};letter-spacing:-.02em">{v}</div>
        <div style="font-size:11.5px;color:#7A8392;margin-top:1px">{l}</div>{extra}</div>''' for v, l, c, extra in stats)

    head_cols = ["#", "Patient", "Risk of long stay", "Top reasons", "Suggested Day-1 action", ""]
    header = "".join(f'<div style="{"text-align:right" if j == 5 else ""}">{h}</div>' for j, h in enumerate(head_cols))

    beds = [("home", "Nursing-home beds", "4", "accepting Medicare · 2 Medicaid"), ("bed", "Rehab beds", "2", "within 30 miles"),
            ("people", "Home-care slots", "6", "starting this week")]
    beds_html = "".join(f'''
      <div style="display:flex;align-items:center;gap:10px;padding:8px 0;border-top:1px solid #F0EDE6">
        <span style="width:30px;height:30px;border-radius:9px;background:#E9F0F5;color:#2D6A93;display:grid;place-items:center">{icon(ic, 16)}</span>
        <div style="flex:1"><div style="font-size:12.5px;font-weight:600;color:#16253D">{n}</div><div style="font-size:11px;color:#8A93A1">{s}</div></div>
        <div style="font-size:18px;font-weight:750;color:#16253D">{v}</div></div>''' for ic, n, v, s in beds)

    body = f'''
    <div class="top">
      <div><div class="crumb">Strong Memorial Hospital · all wards</div><h1>Good morning, Jordan</h1></div>
      {search_box()}
      <div class="pillbtn">{icon("filter", 15)}Unclaimed first</div>
      <div class="pillbtn">{icon("cal", 15)}Tue 15 Dec · 07:52</div>
    </div>
    <div style="display:flex;gap:18px;flex:1;min-height:0">
      <div style="flex:1;display:flex;flex-direction:column;gap:12px;min-width:0">
        <div style="display:flex;gap:12px">{stat_html}</div>
        <div class="card" style="flex:1;overflow:hidden">
          <div style="display:flex;align-items:center;justify-content:space-between;padding:12px 16px 10px">
            <div class="h3">Day-1 discharge-planning worklist</div>
            <div style="display:flex;gap:6px"><span class="chip c-blue">Sorted by risk</span><span class="chip c-grey">Showing 7 of 21</span></div></div>
          <div style="display:grid;{grid};gap:12px;padding:7px 16px;font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#9AA3B0;background:#FAF9F6;border-top:1px solid #F0EDE6">{header}</div>
          {"".join(rows)}
        </div>
      </div>
      <div style="width:318px;display:flex;flex-direction:column;gap:12px">
        <div class="ai" style="padding:16px 18px">
          <div class="k">{icon("spark", 13, PEACH)}Morning briefing</div>
          <div style="font-size:13.5px;line-height:1.5;margin-top:9px;position:relative;z-index:1">
            <b>3 flagged patients</b> will likely need a nursing-home or rehab bed, and <b>4 nursing-home beds</b> are open nearby today.
            Start with <b>D. P. (6W-14)</b>: spinal surgery, typical stay 11 days.</div>
          <div style="display:flex;gap:8px;margin-top:12px;position:relative;z-index:1">
            <span class="btn" style="background:#F0A47E;color:#16253D;height:28px">Open D. P.</span>
            <span class="btn" style="background:rgba(255,255,255,.12);color:#fff;height:28px">Why these 3?</span></div>
          <div style="font-size:10.5px;color:#9FB0C6;margin-top:10px;position:relative;z-index:1">Built from today's scores and bed feed · you decide</div>
        </div>
        <div class="card" style="padding:13px 16px 6px">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px"><div class="h3">Beds open today</div><span class="chip c-green"><span class="live"></span>live</span></div>
          {beds_html}
        </div>
        <div class="card" style="padding:13px 16px;display:flex;align-items:center;gap:14px;flex:1">
          {ring(43, GREEN, 58, 6, 14, label="43%")}
          <div><div class="h3">Claimed by 08:00</div><div style="font-size:11.5px;color:#7A8392;margin-top:3px;line-height:1.4">Pilot goal ≥ 75% · 12 patients<br>still waiting for a case manager</div></div>
        </div>
      </div>
    </div>'''
    return shell("worklist", body)


# =============================================================================
# C · Patient detail
# =============================================================================
PLAIN = {
    "Discharge-Coded DRG & Severity (Proxy)": "Diagnosis & severity",
    "Arrival Channel (ED / Admission Type)": "Emergency arrival",
    "3-Digit ZIP & Sex": "Home area & sex",
    "Hospital Identity (Site / Process Effect)": "This hospital",
    "Insurance / Payer": "Insurance (Medicare)",
    "Patient Age Group": "Age 70+",
}


def patient_html(ex):
    base, pred = 100 * ex["baseline_prob"], 100 * ex["pred_prob"]
    contribs = [(PLAIN[c["group"]], c["delta_pp"]) for c in ex["contributions"]]
    # waterfall
    W = 330.0  # px for 0..pred
    sc = W / pred
    bars = []
    rows = [("Average new admission", base, "base")] + [(n, v, "add") for n, v in contribs] + [("This patient", pred, "tot")]
    cum = 0.0
    for name, v, kind in rows:
        if kind == "base":
            left, width, colr, txt = 0, v * sc, "#C9C4B8", f"{v:.0f}%"
            cum = v
        elif kind == "add":
            left, width, colr, txt = cum * sc, v * sc, f"linear-gradient(90deg,{TERRA},#D2694B)", f"+{v:.1f} pts"
            cum += v
        else:
            left, width, colr, txt = 0, v * sc, f"linear-gradient(90deg,{NAVY},#2D4A73)", f"{v:.0f}%"
        strong = kind != "add"
        tcol = TERRA if kind == "add" else "#16253D"
        bars.append(f'''
        <div style="display:grid;grid-template-columns:160px 1fr;align-items:center;gap:12px;height:34px">
          <div style="text-align:right;font-size:12.5px;{"font-weight:700;color:#16253D" if strong else "color:#4A5466"}">{name}</div>
          <div style="position:relative;height:18px">
            <div style="position:absolute;left:{left:.1f}px;width:{width:.1f}px;height:18px;border-radius:5px;background:{colr}"></div>
            <div style="position:absolute;left:{left + width + 8:.1f}px;top:0;font-size:12px;font-weight:700;color:{tcol};white-space:nowrap;line-height:18px">{txt}</div>
          </div></div>''')

    top2 = contribs[0][0].lower(), contribs[1][0].lower()
    los, p75 = ex["actual_los"], ex["p75_ruler"]
    checklist = [("Nursing-home / rehab referral", "Suggested", True), ("Family meeting booked", "", False),
                 ("Home-care needs assessed", "", False), ("Insurance authorisation started", "", False)]
    cl_html = "".join(f'''
      <div style="display:flex;align-items:center;gap:10px;padding:9px 0;border-top:1px solid #F0EDE6">
        <span style="width:19px;height:19px;border-radius:6px;border:1.6px solid {"#2D6A93" if hi else "#C9C4B8"};{"background:#E9F0F5" if hi else ""}"></span>
        <span style="font-size:12.8px;color:#16253D;font-weight:{"600" if hi else "500"};flex:1">{t}</span>
        {f'<span class="chip c-blue" style="height:20px;font-size:10.5px">{icon("spark", 10, BLUE)}{tag}</span>' if tag else ""}</div>''' for t, tag, hi in checklist)

    team = "".join(f'<div style="width:28px;height:28px;border-radius:50%;background:{c};color:#fff;font-size:10.5px;font-weight:700;display:grid;place-items:center;border:2px solid #fff;margin-left:-7px">{t}</div>'
                   for t, c in [("JM", BLUE), ("SW", GREEN), ("RN", AMBER)])

    facts = [("Working diagnosis", f"Spinal surgery · severity {ex['severity']}"), ("Arrival", "Emergency, via the ED"),
             ("Insurance", ex["payer"]), ("Typical stay (benchmark)", f"{p75:.0f} days · NY 2017, same diagnosis"),
             ("Admitted", "Mon 14 Dec · 22:40 · ward 6 West")]
    facts_html = "".join(f'<div style="padding:8px 0;border-top:1px solid #F0EDE6"><div style="font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#9AA3B0">{k}</div><div style="font-size:13px;color:#16253D;font-weight:550;margin-top:2px">{v}</div></div>' for k, v in facts)

    # journey timeline (days 0 -> benchmark)
    span = p75 + 1.5
    dot = lambda d, c: f'<div style="position:absolute;left:{d/span*100:.1f}%;top:23px;transform:translateX(-50%);width:14px;height:14px;border-radius:50%;background:#fff;border:3px solid {c}"></div>'
    tl = (dot(0, "#9AA3B0") + dot(1, BLUE) + dot(p75, GREEN)
          + f'<div style="position:absolute;left:{1/span*100:.1f}%;top:0;transform:translateX(-50%)"><span class="chip c-blue" style="height:19px;font-size:10.5px;font-weight:700">Today · Day-1 plan</span></div>'
          + '<div style="position:absolute;left:-6px;top:44px"><div style="font-size:11.5px;font-weight:700;color:#16253D">Admitted</div><div style="font-size:10.5px;color:#8A93A1">Mon 14 Dec · 22:40</div></div>'
          + f'<div style="position:absolute;left:{p75/span*100:.1f}%;top:44px;transform:translateX(-50%);text-align:center;width:150px"><div style="font-size:11.5px;font-weight:700;color:#16253D">Typical discharge</div><div style="font-size:10.5px;color:#8A93A1">day {p75:.0f} · benchmark</div></div>'
          + f'<div style="position:absolute;right:-34px;top:0"><span class="chip c-terra" style="height:19px;font-size:10.5px;font-weight:700">Long stay after day {p75:.0f}</span></div>')

    body = f'''
    <div class="top">
      <div><div class="crumb">Worklist › Strong Memorial Hospital › Bed 6W-14</div><h1>D. P. · Bed 6W-14</h1></div>
      <div style="display:flex;gap:6px;margin-left:8px"><span class="chip c-grey">Age 70+</span><span class="chip c-grey">{ex["payer"]}</span><span class="chip c-grey">Emergency arrival</span><span class="chip c-blue">Day 1</span></div>
      {search_box()}
      <div class="pillbtn">{icon("cal", 15)}Tue 15 Dec · 07:55</div>
    </div>
    <div style="display:grid;grid-template-columns:292px 1fr 320px;gap:16px;flex:1;min-height:0">
      <div style="display:flex;flex-direction:column;gap:12px">
        <div class="card" style="padding:16px;display:flex;align-items:center;gap:16px;background:linear-gradient(135deg,#FFFFFF 40%,#FBEEE9)">
          {ring(pred, TERRA, 84, 8, 20)}
          <div><div style="font-size:10.5px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#B8462B">Risk of a long stay</div>
          <div style="font-size:20px;font-weight:750;color:#16253D;margin-top:2px">Very high</div>
          <div style="font-size:11.5px;color:#7A8392;margin-top:2px">{pred/base:.1f}× the average new admission ({base:.0f}%)</div></div>
        </div>
        <div class="card" style="padding:12px 16px 6px;flex:1"><div class="h3" style="margin-bottom:6px">Admission</div>{facts_html}</div>
      </div>
      <div class="card" style="padding:16px 20px;display:flex;flex-direction:column">
        <div style="display:flex;justify-content:space-between;align-items:center"><div class="h3">Why this patient is on the list</div><span class="chip c-grey">factors add up to {pred:.0f}%</span></div>
        <div style="margin:10px 0 8px;padding:10px 13px;border-radius:11px;background:#F6F3FB;border:1px solid #E6DFF3;display:flex;gap:9px;font-size:12.8px;color:#3A3550;line-height:1.45">
          <span style="color:#6B5BAF;margin-top:1px">{icon("spark", 15, "#6B5BAF")}</span>
          <div>Mostly <b>{top2[0]}</b> and <b>{top2[1]}</b>. Similar patients often go on to a nursing home or rehab, so check those needs <b>today</b> rather than near discharge.</div></div>
        {"".join(bars)}
        <div style="margin-top:auto;padding-top:10px;border-top:1px solid #F0EDE6">
          <div style="font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#9AA3B0;margin-bottom:4px">Stay timeline</div>
          <div style="position:relative;height:78px;margin:0 40px 0 10px">
            <div style="position:absolute;left:0;right:0;top:28px;height:4px;border-radius:2px;background:linear-gradient(90deg,#2D6A93 0%,#2D6A93 {1/span*100:.1f}%,#E6E2D9 {1/span*100:.1f}%,#E6E2D9 {p75/span*100:.1f}%,#F3D2C6 {p75/span*100:.1f}%)"></div>
            {tl}
          </div></div>
      </div>
      <div style="display:flex;flex-direction:column;gap:12px">
        <div class="card" style="padding:13px 16px 6px">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px"><div class="h3">Day-1 checklist</div><span style="font-size:11.5px;color:#8A93A1">0 of 4</span></div>
          {cl_html}
        </div>
        <div class="card" style="padding:13px 16px;display:flex;align-items:center;justify-content:space-between">
          <div><div class="h3">Care team</div><div style="font-size:11.5px;color:#8A93A1;margin-top:2px">Case manager · social work · nurse</div></div>
          <div style="display:flex;padding-left:7px">{team}</div></div>
        <div class="card" style="padding:14px 16px;flex:1;display:flex;flex-direction:column;gap:9px;justify-content:center">
          <div style="display:flex;align-items:center;gap:8px;font-size:12px;color:#4A5466;margin-bottom:2px">{icon("cal", 15, BLUE)}Claim by <b style="color:#16253D">08:00</b> to count as Day-1 planning</div>
          <span class="btn btn-p" style="height:40px;font-size:13.5px">{icon("check", 16, "#fff", 2.4)}Claim patient</span>
          <span class="btn btn-g" style="height:36px">Not relevant · give a reason</span>
          <div style="font-size:11px;color:#8A93A1;text-align:center;line-height:1.4">Your choice is saved to the patient record<br>and reviewed monthly to improve the list.</div>
        </div>
      </div>
    </div>'''
    return shell("patient", body)


# =============================================================================
# D · Dashboard
# =============================================================================
def kpi_chart(w=600, h=300):
    pilot = [192.8, 193.1, 192.4, 192.9, 192.5, 192.6, 191.4, 190.2, 189.6, 188.9, 188.1, 187.4, 186.7]
    ctrl = [192.8, 193.4, 192.2, 193.0, 192.7, 193.2, 192.4, 192.9, 192.1, 192.8, 192.3, 192.9, 192.6]
    lo, hi = 174, 198
    L, R, T, B = 44, 16, 22, 34
    pw, ph = w - L - R, h - T - B
    X = lambda i: L + i * pw / (len(pilot) - 1)
    Y = lambda v: T + (hi - v) / (hi - lo) * ph
    out = [f'<svg width="{w}" height="{h}" font-family="-apple-system,Helvetica Neue">',
           f'<defs><linearGradient id="pa" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BLUE}" stop-opacity=".22"/>'
           f'<stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></linearGradient></defs>']
    x6 = (X(5) + X(6)) / 2
    out.append(f'<rect x="{x6:.1f}" y="{T}" width="{X(12) - x6 + 8:.1f}" height="{ph}" fill="#F3F7FA" rx="6"/>')
    out.append(f'<text x="{(L + x6) / 2:.1f}" y="{T + 14}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#9AA3B0" letter-spacing=".06em">SILENT RUN · DAYS 1–45</text>')
    out.append(f'<text x="{(x6 + X(12)) / 2:.1f}" y="{T + 14}" text-anchor="middle" font-size="10.5" font-weight="700" fill="{BLUE}" letter-spacing=".06em">LIVE ON PILOT WARDS · DAYS 46–90</text>')
    for v in range(175, 198, 5):
        out.append(f'<line x1="{L}" x2="{w - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#EEEBE4"/>'
                   f'<text x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="11" fill="#9AA3B0">{v}</text>')
    for i in range(0, 13, 2):
        out.append(f'<text x="{X(i):.1f}" y="{h - 12}" text-anchor="middle" font-size="11" fill="#9AA3B0">Wk {i + 1}</text>')
    out.append(f'<line x1="{L}" x2="{w - R}" y1="{Y(176.9):.1f}" y2="{Y(176.9):.1f}" stroke="{TERRA}" stroke-width="1.5" stroke-dasharray="5 4"/>'
               f'<text x="{L + 6}" y="{Y(176.9) - 6:.1f}" font-size="11" font-weight="700" fill="{TERRA}">WP1 target 176.9</text>')
    pl = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(pilot))
    cl = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(ctrl))
    out.append(f'<polygon points="{L},{T + ph} {pl} {X(12):.1f},{T + ph}" fill="url(#pa)"/>')
    out.append(f'<polyline points="{cl}" fill="none" stroke="#C9C4B8" stroke-width="2.4" stroke-linejoin="round"/>')
    out.append(f'<polyline points="{pl}" fill="none" stroke="{BLUE}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
    out.append(f'<circle cx="{X(12):.1f}" cy="{Y(pilot[-1]):.1f}" r="5" fill="#fff" stroke="{BLUE}" stroke-width="3"/>')
    out.append(f'<rect x="{X(12) - 50:.1f}" y="{Y(pilot[-1]) + 10:.1f}" width="52" height="22" rx="6" fill="{NAVY}"/>'
               f'<text x="{X(12) - 24:.1f}" y="{Y(pilot[-1]) + 25:.1f}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#fff">186.7</text>')
    out.append(f'<text x="{X(12) + 4:.1f}" y="{Y(ctrl[-1]) - 8:.1f}" text-anchor="end" font-size="11" font-weight="600" fill="#8A93A1">control 192.6</text>')
    out.append("</svg>")
    return "".join(out)


def dashboard_html(payer_rows):
    tiles = [
        ("Excess bed-days / 100 stays", "186.7", "baseline 192.8", "c-blue", "−3.2%", BLUE, [192.8, 192.6, 192.5, 191.4, 189.6, 188.1, 186.7]),
        ("Claimed by 08:00", "81%", "gate ≥ 75%", "c-green", "met", GREEN, [52, 63, 70, 74, 77, 79, 81]),
        ("Flags that were long stays", "37%", "gate ≥ 42%", "c-amber", "below", AMBER, [34, 35, 35, 36, 36, 37, 37]),
        ("Days saved per caught stay", "0.6", "gate ≥ 0.5", "c-green", "met", GREEN, [0.2, 0.3, 0.4, 0.5, 0.5, 0.6, 0.6]),
        ("Freed beds reused", "46%", "gate ≥ 40%", "c-green", "met", GREEN, [30, 35, 39, 42, 44, 45, 46]),
    ]
    tiles_html = "".join(f'''
      <div class="card" style="flex:1;padding:12px 15px 10px">
        <div style="display:flex;justify-content:space-between;align-items:center"><div style="font-size:11.5px;color:#6B7482;font-weight:600">{lab}</div><span class="chip {chip}" style="height:19px;font-size:10.5px">{tag}</span></div>
        <div style="display:flex;align-items:flex-end;justify-content:space-between;margin-top:6px">
          <div><div style="font-size:26px;font-weight:750;color:#16253D;letter-spacing:-.02em;line-height:1">{val}</div><div style="font-size:11px;color:#8A93A1;margin-top:5px">{sub}</div></div>
          {spark(sp, col, 92, 34)}</div></div>''' for lab, val, sub, chip, tag, col, sp in tiles)

    names = {"Medicare": "Medicare", "Medicaid": "Medicaid", "Blue Cross/Blue Shield": "Blue Cross", "Private Health Insurance": "Private"}
    pr = {p["group"]: p for p in payer_rows}
    ins_rows = []
    for key, lab in names.items():
        p = pr[key]
        fr, ex = 100 * p["flag_rate"], p["excess_per_100"]
        warn = key == "Medicaid"
        ins_rows.append(f'''
        <div style="padding:11px 0;border-top:1px solid #F0EDE6">
          <div style="display:flex;justify-content:space-between;font-size:12.5px"><span style="font-weight:650;color:#16253D">{lab}{" " + icon("warn", 12, AMBER, 2.2) if warn else ""}</span><span style="color:#7A8392">{ex:.0f} excess days / 100</span></div>
          <div style="display:flex;align-items:center;gap:8px;margin-top:5px"><div style="flex:1;height:7px;border-radius:4px;background:#EEEBE4"><div style="width:{fr / 40 * 100:.0f}%;height:100%;border-radius:4px;background:{AMBER if warn else BLUE}"></div></div>
          <span style="font-size:12px;font-weight:700;color:{AMBER if warn else BLUE};width:40px;text-align:right">{fr:.1f}%</span></div></div>''')

    gates = [("ok", "Claimed by 08:00", "81% vs ≥ 75%"), ("no", "Flags that were long stays", "37% vs ≥ 42%"),
             ("ok", "Days saved per caught stay", "0.6 vs ≥ 0.5"), ("ok", "Freed beds reused", "46% vs ≥ 40%"),
             ("watch", "No insurance group under-flagged", "Medicaid: watch")]
    gi = {"ok": (GREEN, "#E6F2EC", "check"), "no": (TERRA, "#F9EBE6", "x"), "watch": (AMBER, "#FBF2E3", "warn")}
    gates_html = "".join(f'''
      <div style="display:flex;align-items:center;gap:10px;padding:10px 0;border-top:1px solid #F0EDE6">
        <span style="width:24px;height:24px;border-radius:50%;background:{gi[s][1]};color:{gi[s][0]};display:grid;place-items:center">{icon(gi[s][2], 13, gi[s][0], 2.6)}</span>
        <div style="flex:1"><div style="font-size:12.3px;font-weight:600;color:#16253D">{n}</div><div style="font-size:11px;color:#8A93A1">{d}</div></div></div>''' for s, n, d in gates)
    segs = "".join(f'<div style="flex:1;height:6px;border-radius:3px;background:{gi[s][0]}"></div>' for s, _, _ in gates)

    body = f'''
    <div class="top">
      <div><div class="crumb">Patient flow · Director view</div><h1>Pilot dashboard</h1></div>
      <div style="display:flex;background:#ECE9E1;border-radius:10px;padding:3px;margin-left:10px">
        <span style="padding:6px 13px;border-radius:8px;background:#fff;font-size:12.5px;font-weight:650;color:#16253D;box-shadow:0 1px 2px rgba(0,0,0,.08)">4 Rochester hubs</span>
        <span style="padding:6px 13px;font-size:12.5px;font-weight:550;color:#7A8392">All 17 hospitals</span></div>
      <span class="chip c-amber" style="margin-left:6px">Demo data</span>
      <div class="pillbtn" style="margin-left:auto">{icon("cal", 15)}Pilot week 13 of 13</div>
      <div class="pillbtn"><span class="live"></span>Updated after discharge coding</div>
    </div>
    <div style="display:flex;gap:12px">{tiles_html}</div>
    <div style="display:grid;grid-template-columns:1fr 300px 300px;gap:14px;flex:1;min-height:0;margin-top:14px">
      <div class="card" style="padding:14px 16px 4px">
        <div style="display:flex;justify-content:space-between;align-items:center"><div class="h3">Excess bed-days per 100 stays · weekly</div>
          <div style="display:flex;gap:14px;font-size:11.5px;color:#4A5466;font-weight:550">
            <span style="display:flex;align-items:center;gap:6px"><span style="width:14px;height:3px;border-radius:2px;background:{BLUE}"></span>Pilot wards</span>
            <span style="display:flex;align-items:center;gap:6px"><span style="width:14px;height:3px;border-radius:2px;background:#C9C4B8"></span>Control wards</span></div></div>
        {kpi_chart(694, 352)}
      </div>
      <div class="card" style="padding:14px 16px 8px">
        <div class="h3">Insurance check</div><div style="font-size:11.5px;color:#8A93A1;margin:2px 0 6px">Share flagged vs. excess days (2023 test)</div>
        {"".join(ins_rows)}
        <div style="margin-top:8px;padding:8px 10px;border-radius:9px;background:#FBF2E3;font-size:11.5px;color:#94580A;font-weight:600;line-height:1.35">Medicaid patients have the most excess days but are flagged less.</div>
      </div>
      <div class="card" style="padding:14px 16px 8px">
        <div style="display:flex;justify-content:space-between;align-items:center"><div class="h3">Day-90 go / no-go</div><span class="chip c-amber">Not yet</span></div>
        <div style="display:flex;gap:4px;margin:10px 0 8px">{segs}</div>
        {gates_html}
        <div style="font-size:11px;color:#8A93A1;margin-top:6px;line-height:1.35">3 of 5 checks met. Scale to all 17 hospitals only when all are met.</div>
      </div>
    </div>'''
    return shell("dashboard", body)


# =============================================================================
def render_all(metrics, html_dir: Path, png_dir: Path):
    html_dir.mkdir(exist_ok=True)
    png_dir.mkdir(exist_ok=True)
    pages = {
        "worklist": worklist_html(),
        "patient": patient_html(metrics["explainability"]["local_high_risk"]),
        "dashboard": dashboard_html(metrics["fairness"]["payer"]),
    }
    out = {}
    for name, html in pages.items():
        hp = html_dir / f"{name}.html"
        hp.write_text(html, encoding="utf-8")
        pp = png_dir / f"screen_{name}.png"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                        f"--window-size={VIEW_W},{VIEW_H}", "--default-background-color=00000000",
                        f"--screenshot={pp}", hp.resolve().as_uri()],
                       check=True, capture_output=True, timeout=120)
        out[name] = pp
    return out
