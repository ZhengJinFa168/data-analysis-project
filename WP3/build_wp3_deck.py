#!/usr/bin/env python3
"""
Generates WP3/WP3 – Data Science Modeling.pptx (editable PowerPoint via python-pptx)
and WP3/WP3 – Data Science Modeling.pdf (synchronized vector + chart PDF export)
from verified WP3/results/wp3_metrics.json and WP3/figures/*.png.
Exact 10 slides aligned 100% with WP3_Master_Technical_Document.md, WP1, and WP2.
"""

import json
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, Rectangle

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

WP3_DIR = Path(__file__).resolve().parent
FIG_DIR = WP3_DIR / "figures"
RES_PATH = WP3_DIR / "results" / "wp3_metrics.json"
OUT_PPTX = WP3_DIR / "WP3 – Data Science Modeling.pptx"
OUT_PDF = WP3_DIR / "WP3 – Data Science Modeling.pdf"

R = json.loads(RES_PATH.read_text())

SLIDE_W = 13.333333
SLIDE_H = 7.50

# WP1 / WP2 Color Palette
NAVY       = "16253D"
NAVY_CARD  = "1E314F"
NAVY_LINE  = "3A4B66"
CREAM_BG   = "F5F3EE"
CARD_BG    = "FCFBF8"
MUTED_CARD = "ECE9E1"
BORDER     = "DDD8CC"
BORDER_DK  = "C4C2BE"
TERRA      = "B8462B"
TERRA_LT   = "F9EBE6"
PEACH      = "F0A47E"
BLUE       = "2D6A93"
BLUE_LT    = "E9F0F5"
GREEN      = "1E6B45"
GREEN_BG   = "E6F2EC"
AMBER      = "94580A"
AMBER_BG   = "FBF2E3"
SLATE      = "3C4757"
MUTED      = "6B7482"
LIGHT_TXT  = "CADCFC"

FONT_SERIF = "Georgia"
FONT_SANS  = "Calibri"


def rgb(hex_str: str) -> RGBColor:
    h = hex_str.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class DualSlide:
    """Records vector primitives to render identically to python-pptx and Matplotlib PDF."""

    def __init__(self, slide_num: int, bg_color: str = CREAM_BG, notes: str = ""):
        self.slide_num = slide_num
        self.bg_color = bg_color
        self.notes = notes
        self.items = []

    def add_rect(self, x, y, w, h, fill=CARD_BG, border=BORDER, border_w=0.8, rounded=True):
        self.items.append({
            "kind": "rect", "x": x, "y": y, "w": w, "h": h,
            "fill": fill, "border": border, "border_w": border_w, "rounded": rounded,
        })

    def add_line(self, x1, y1, x2, y2, color=BORDER, width=1.0):
        self.items.append({
            "kind": "line", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "color": color, "width": width,
        })

    def add_text(self, x, y, w, h, paragraphs, align="l", valign="t", line_mult=1.16):
        norm = []
        for p in paragraphs:
            if isinstance(p, tuple):
                norm.append([self._run(p)])
            elif isinstance(p, list):
                norm.append([self._run(r) if isinstance(r, tuple) else r for r in p])
        self.items.append({
            "kind": "text", "x": x, "y": y, "w": w, "h": h,
            "paragraphs": norm, "align": align, "valign": valign, "line_mult": line_mult,
        })

    @staticmethod
    def _run(t):
        return {
            "text": t[0],
            "size": t[1] if len(t) > 1 else 10.5,
            "bold": t[2] if len(t) > 2 else False,
            "color": t[3] if len(t) > 3 else SLATE,
            "font": t[4] if len(t) > 4 else FONT_SANS,
        }

    def add_card(self, x, y, w, h, title, body_paras, accent=NAVY, fill=CARD_BG, border=BORDER, title_color=None, pad=0.15):
        self.add_rect(x, y, w, h, fill=fill, border=border, border_w=0.9, rounded=True)
        self.add_rect(x, y, w, 0.06, fill=accent, border=None, border_w=0, rounded=False)
        tc = title_color or (NAVY if fill != NAVY else PEACH)
        self.add_text(x + pad, y + 0.12, w - 2 * pad, 0.28, [(title, 10.6, True, tc, FONT_SANS)])
        self.add_text(x + pad, y + 0.41, w - 2 * pad, h - 0.49, body_paras, line_mult=1.18)

    def add_stat_card(self, x, y, w, h, stat_text, label_text, sub_text="", fill=NAVY, stat_color=PEACH, label_color=CARD_BG):
        self.add_rect(x, y, w, h, fill=fill, border=None, border_w=0, rounded=True)
        is_dark = fill in (NAVY, NAVY_CARD, BLUE, TERRA, GREEN)
        self.add_text(x + 0.16, y + 0.12, w - 0.32, 0.54, [(stat_text, 25.0, True, stat_color, FONT_SERIF)], valign="m")
        self.add_text(x + 0.16, y + 0.70, w - 0.32, 0.30, [(label_text, 10.6, True, label_color if is_dark else NAVY, FONT_SANS)])
        if sub_text:
            self.add_text(x + 0.16, y + 1.06, w - 0.32, h - 1.12, [(sub_text, 9.5, False, LIGHT_TXT if is_dark else SLATE, FONT_SANS)], line_mult=1.16)

    def add_table(self, x, y, col_widths, row_heights, rows, font_size=9.2, header_bg=NAVY, header_fg=CARD_BG, cell_fills=None, cell_colors=None, alignments=None):
        self.items.append({
            "kind": "table", "x": x, "y": y, "col_widths": col_widths, "row_heights": row_heights,
            "rows": rows, "font_size": font_size, "header_bg": header_bg, "header_fg": header_fg,
            "cell_fills": cell_fills or {}, "cell_colors": cell_colors or {}, "alignments": alignments or [],
        })

    def add_image(self, x, y, w, h, img_path):
        self.items.append({"kind": "image", "x": x, "y": y, "w": w, "h": h, "path": str(img_path)})

    def add_header(self, kicker: str, title: str, subtitle: str = ""):
        self.add_text(0.65, 0.32, 12.03, 0.22, [(kicker, 10.0, True, TERRA, FONT_SANS)])
        self.add_text(0.65, 0.54, 12.03, 0.42, [(title, 18.0, True, NAVY, FONT_SERIF)])
        if subtitle:
            self.add_text(0.65, 0.98, 12.03, 0.26, [(subtitle, 10.5, False, SLATE, FONT_SANS)])
        self.add_line(0.65, 1.28, 12.68, 1.28, color=BORDER, width=0.9)

    def add_footer(self, source_note: str):
        self.add_line(0.65, 6.96, 12.68, 6.96, color=BORDER, width=0.7)
        self.add_text(0.65, 7.03, 11.20, 0.24, [(source_note, 8.8, False, MUTED, FONT_SANS)])
        self.add_text(12.00, 7.03, 0.68, 0.24, [(str(self.slide_num), 10.2, True, MUTED, FONT_SANS)], align="r")

    def write_to_pptx(self, prs: Presentation, blank_layout):
        slide = prs.slides.add_slide(blank_layout)
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb(self.bg_color)

        for it in self.items:
            kind = it["kind"]
            if kind == "rect":
                st = MSO_SHAPE.ROUNDED_RECTANGLE if it["rounded"] else MSO_SHAPE.RECTANGLE
                shp = slide.shapes.add_shape(st, Inches(it["x"]), Inches(it["y"]), Inches(it["w"]), Inches(it["h"]))
                if it["rounded"] and len(shp.adjustments) > 0:
                    shp.adjustments[0] = 0.04
                if it["fill"]:
                    shp.fill.solid()
                    shp.fill.fore_color.rgb = rgb(it["fill"])
                else:
                    shp.fill.background()
                if it["border"] and it["border_w"] > 0:
                    shp.line.color.rgb = rgb(it["border"])
                    shp.line.width = Pt(it["border_w"])
                else:
                    shp.line.fill.background()

            elif kind == "line":
                shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(it["x1"]), Inches(it["y1"]), Inches(max(0.01, it["x2"] - it["x1"])), Pt(it["width"]))
                shp.fill.solid()
                shp.fill.fore_color.rgb = rgb(it["color"])
                shp.line.fill.background()

            elif kind == "text":
                tb = slide.shapes.add_textbox(Inches(it["x"]), Inches(it["y"]), Inches(it["w"]), Inches(it["h"]))
                tf = tb.text_frame
                tf.word_wrap = True
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
                tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[it["valign"]]
                for p_idx, p_runs in enumerate(it["paragraphs"]):
                    p = tf.paragraphs[0] if p_idx == 0 else tf.add_paragraph()
                    p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[it["align"]]
                    p.line_spacing = it["line_mult"]
                    for r_dict in p_runs:
                        r = p.add_run()
                        r.text = r_dict["text"]
                        r.font.size = Pt(r_dict["size"])
                        r.font.bold = r_dict["bold"]
                        r.font.color.rgb = rgb(r_dict["color"])
                        r.font.name = r_dict["font"]

            elif kind == "image":
                slide.shapes.add_picture(it["path"], Inches(it["x"]), Inches(it["y"]), width=Inches(it["w"]), height=Inches(it["h"]))

            elif kind == "table":
                n_r = len(it["rows"])
                n_c = len(it["col_widths"])
                tbl_shape = slide.shapes.add_table(n_r, n_c, Inches(it["x"]), Inches(it["y"]), Inches(sum(it["col_widths"])), Inches(sum(it["row_heights"])))
                tbl = tbl_shape.table
                for ci, cw in enumerate(it["col_widths"]):
                    tbl.columns[ci].width = Inches(cw)
                for ri, rh in enumerate(it["row_heights"]):
                    tbl.rows[ri].height = Inches(rh)
                for ri, row in enumerate(it["rows"]):
                    is_hdr = (ri == 0)
                    for ci, val in enumerate(row):
                        cell = tbl.cell(ri, ci)
                        bg_hex = it["cell_fills"].get((ri, ci), it["header_bg"] if is_hdr else (CARD_BG if ri % 2 == 1 else "F2EFE7"))
                        fg_hex = it["cell_colors"].get((ri, ci), it["header_fg"] if is_hdr else (NAVY if ci == 0 else SLATE))
                        cell.fill.solid()
                        cell.fill.fore_color.rgb = rgb(bg_hex)
                        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                        cell.margin_left = Inches(0.06)
                        cell.margin_right = Inches(0.06)
                        cell.margin_top = Inches(0.02)
                        cell.margin_bottom = Inches(0.02)
                        p = cell.text_frame.paragraphs[0]
                        al = it["alignments"][ci] if ci < len(it["alignments"]) else "l"
                        p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[al]
                        r = p.add_run()
                        r.text = str(val)
                        r.font.size = Pt(it["font_size"])
                        r.font.bold = is_hdr or (ci == 0) or ((ri, ci) in it["cell_colors"])
                        r.font.color.rgb = rgb(fg_hex)
                        r.font.name = FONT_SANS

        if self.notes:
            slide.notes_slide.notes_text_frame.text = self.notes

    def render_to_pdf(self, pdf: PdfPages):
        fig = plt.figure(figsize=(SLIDE_W, SLIDE_H), dpi=150)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, SLIDE_W)
        ax.set_ylim(SLIDE_H, 0)
        ax.axis("off")
        ax.add_patch(Rectangle((0, 0), SLIDE_W, SLIDE_H, facecolor="#" + self.bg_color, edgecolor="none"))

        for it in self.items:
            kind = it["kind"]
            if kind == "rect":
                fc = "#" + it["fill"] if it["fill"] else "none"
                ec = "#" + it["border"] if (it["border"] and it["border_w"] > 0) else "none"
                lw = it["border_w"] if (it["border"] and it["border_w"] > 0) else 0
                if it["rounded"]:
                    patch = FancyBboxPatch((it["x"], it["y"]), it["w"], it["h"], boxstyle="round,pad=0,rounding_size=0.08", facecolor=fc, edgecolor=ec, linewidth=lw)
                else:
                    patch = Rectangle((it["x"], it["y"]), it["w"], it["h"], facecolor=fc, edgecolor=ec, linewidth=lw)
                ax.add_patch(patch)

            elif kind == "line":
                ax.plot([it["x1"], it["x2"]], [it["y1"], it["y2"]], color="#" + it["color"], linewidth=it["width"])

            elif kind == "image":
                arr = mpimg.imread(it["path"])
                ax.imshow(arr, extent=[it["x"], it["x"] + it["w"], it["y"] + it["h"], it["y"]], aspect="auto", zorder=3)

            elif kind == "text":
                self._mpl_text(ax, it)

            elif kind == "table":
                self._mpl_table(ax, it)

        pdf.savefig(fig)
        plt.close(fig)

    @staticmethod
    def _mpl_font(fn):
        return "DejaVu Serif" if fn == FONT_SERIF else "DejaVu Sans"

    def _mpl_text(self, ax, it):
        x, y, w, h = it["x"], it["y"], it["w"], it["h"]
        ha = {"l": "left", "c": "center", "r": "right"}[it["align"]]
        tx = x if ha == "left" else (x + w / 2 if ha == "center" else x + w)

        vis_lines = []
        for p_runs in it["paragraphs"]:
            full = "".join(r["text"] for r in p_runs)
            first = p_runs[0]
            sz = max(r["size"] for r in p_runs)
            char_w = (sz / 72.0) * (0.64 if first["bold"] else 0.56)
            if first["font"] == FONT_SERIF:
                char_w *= 1.06
            max_ch = max(10, int(w / max(0.03, char_w)))
            for raw_l in full.split("\n"):
                wrapped = textwrap.wrap(raw_l, width=max_ch, break_long_words=False, replace_whitespace=False) if raw_l.strip() else [""]
                for wl in wrapped:
                    vis_lines.append((wl, sz, first))

        lhs = [(sz / 72.0) * it["line_mult"] for (_, sz, _) in vis_lines]
        tot_h = sum(lhs)
        if it["valign"] == "m":
            cy = y + max(0.0, (h - tot_h) / 2.0)
        elif it["valign"] == "b":
            cy = y + max(0.0, h - tot_h)
        else:
            cy = y

        for (wl, sz, r), lh in zip(vis_lines, lhs):
            ax.text(
                tx, cy + lh * 0.78, wl,
                fontsize=sz, fontfamily=self._mpl_font(r["font"]),
                fontweight="bold" if r["bold"] else "normal",
                color="#" + r["color"], ha=ha, va="baseline", parse_math=False, zorder=4,
            )
            cy += lh

    def _mpl_table(self, ax, it):
        cy = it["y"]
        for ri, row in enumerate(it["rows"]):
            rh = it["row_heights"][ri]
            cx = it["x"]
            is_hdr = (ri == 0)
            for ci, val in enumerate(row):
                cw = it["col_widths"][ci]
                bg_hex = it["cell_fills"].get((ri, ci), it["header_bg"] if is_hdr else (CARD_BG if ri % 2 == 1 else "F2EFE7"))
                fg_hex = it["cell_colors"].get((ri, ci), it["header_fg"] if is_hdr else (NAVY if ci == 0 else SLATE))
                ax.add_patch(Rectangle((cx, cy), cw, rh, facecolor="#" + bg_hex, edgecolor="#" + BORDER_DK, linewidth=0.55, zorder=2))
                al = it["alignments"][ci] if ci < len(it["alignments"]) else "l"
                sub = {
                    "x": cx + 0.06, "y": cy + 0.02, "w": cw - 0.12, "h": rh - 0.04,
                    "paragraphs": [[{"text": str(val), "size": it["font_size"], "bold": is_hdr or (ci == 0) or ((ri, ci) in it["cell_colors"]), "color": fg_hex, "font": FONT_SANS}]],
                    "align": al, "valign": "m", "line_mult": 1.12,
                }
                self._mpl_text(ax, sub)
                cx += cw
            cy += rh


def build_slides():
    slides = []
    hgb = R["models"]["HistGradientBoosting"]
    heur = R["models"]["Simple Clinical Heuristic (from WP1 EDA)"]
    lr_m = R["models"]["Logistic Regression"]
    rf_m = R["models"]["Random Forest"]
    adm_c = R["admin_only_control"]
    sp = R["splits"]
    du18 = R["data_understanding"]["train_2018_all"]
    du23 = R["data_understanding"]["test_2023_kpi"]
    ci = R["bootstrap_ci_hgb"]
    p4 = R["pilot_4_hospitals"]
    lc = R["live_day1_all_stays_check"]
    sc = R["scalability"]

    # =========================================================================
    # SLIDE 1: COVER, WP1/WP2 BRIDGE & EXECUTIVE RECOMMENDATION (IMPROVE)
    # =========================================================================
    s1 = DualSlide(
        1, bg_color=NAVY,
        notes=(
            "WP3 evaluates a Day-1 HistGradientBoosting classifier for the 07:00 AM discharge worklist on 94,132 unseen 2023 stays. "
            "It catches 42.1% of prolonged stays (53.7% of excess bed-days), lowers the regional KPI from 192.8 to 182.5, and yields "
            "+$9.37M/yr Base net value. Recommendation: IMPROVE via a 90-day pilot in the 4 Rochester hub hospitals."
        ),
    )
    s1.add_text(0.65, 0.50, 12.0, 0.25, [("WP3 · DATA SCIENCE MODELING · PRESENTED TO THE DECISION OWNER", 11.2, True, PEACH, FONT_SANS)])
    s1.add_text(0.65, 0.84, 12.0, 0.52, [("Can we trust a Day-1 model to run the 07:00 AM worklist?", 22.5, True, CARD_BG, FONT_SERIF)])
    s1.add_text(0.65, 1.44, 12.0, 0.34, [("Finger Lakes Health System · 17 hospitals, Rochester, NY · Evaluated on 94,132 unseen 2023 KPI stays", 12.5, False, LIGHT_TXT, FONT_SANS)])

    s1.add_rect(0.65, 2.10, 4.35, 3.88, fill=NAVY_CARD, border=NAVY_LINE, border_w=1.0, rounded=True)
    s1.add_rect(0.65, 2.10, 4.35, 0.06, fill=PEACH, border=None, border_w=0, rounded=False)
    s1.add_text(0.85, 2.28, 3.95, 0.28, [("FROM WP1 & WP2 TO WP3", 11.2, True, PEACH, FONT_SANS)])
    s1.add_text(0.85, 2.66, 3.95, 3.20, [
        ("WP1 Business Baseline:", 11.0, True, CARD_BG),
        ("181,460 excess bed-days (192.8/100 stays). Year-1 KPI target: 176.9 (+$17.5M at 65% recall).", 10.0, False, LIGHT_TXT),
        ("", 5.5, False, LIGHT_TXT),
        ("WP2 Live Data Platform:", 11.0, True, CARD_BG),
        ("Scores ~275 new stays at 06:30 AM into FCT_DAY1_WORKLIST against frozen DIM_DRG_RULER.", 10.0, False, LIGHT_TXT),
        ("", 5.5, False, LIGHT_TXT),
        ("WP3 CRISP-DM Validation:", 11.0, True, CARD_BG),
        ("Train 2018 -> Select 2019 -> Unseen Test 2023 on 13 clean Day-1 features. Zero leakage.", 10.0, False, LIGHT_TXT),
    ], line_mult=1.18)

    s1.add_stat_card(5.25, 2.10, 2.38, 2.38, "42.1%", "Stay recall @ Top 30%", "53.7% of excess bed-days\ninside top 30% worklist", fill=NAVY_CARD, stat_color=PEACH)
    s1.add_stat_card(7.80, 2.10, 2.38, 2.38, "182.5", "Post-intervention KPI", "Down -10.3 from 192.8/100\n(WP1 Year-1 target: 176.9)", fill=NAVY_CARD, stat_color=LIGHT_TXT)
    s1.add_stat_card(10.35, 2.10, 2.33, 2.38, "+$9.37M", "Base net value / year", "95% CI: $9.13M–$9.62M/yr\n(+$4.32M lift over random)", fill=NAVY_CARD, stat_color="7AD3A3")

    s1.add_rect(5.25, 4.68, 7.43, 1.30, fill=TERRA, border=None, border_w=0, rounded=True)
    s1.add_text(5.46, 4.80, 7.00, 0.28, [("RECOMMENDATION: IMPROVE (CONTROLLED 90-DAY PILOT IN 4 ROCHESTER HUBS)", 11.0, True, CARD_BG, FONT_SANS)])
    s1.add_text(5.46, 5.14, 7.00, 0.74, [
        ("Do not deploy system-wide on SPARCS billing fields alone, and do not stop. Launch a 90-day pilot in the 4 Rochester hubs (76.2% stays, 89.3% excess days, +$7.51M/yr Base) to wire WP2's lives_alone_flag, prior_nursing_home_flag & open_snf_beds_nearby.", 9.9, False, CARD_BG, FONT_SANS)
    ], line_mult=1.16)

    s1.add_line(0.65, 6.28, 12.68, 6.28, color=NAVY_LINE, width=1.0)
    s1.add_text(0.65, 6.45, 7.0, 0.35, [("Team · Andrea Brugnera · Jin fa Zheng", 12.2, True, CARD_BG, FONT_SANS)])
    s1.add_text(8.50, 6.45, 4.18, 0.35, [("Data Analysis (UPM) · WP3 Data Science", 11.2, False, LIGHT_TXT, FONT_SANS)], align="r")
    slides.append(s1)

    # =========================================================================
    # SLIDE 2: TARGET, TEMPORAL SPLIT & DENOMINATOR ALIGNMENT (TASK 1)
    # =========================================================================
    s2 = DualSlide(
        2,
        notes="Task 1: Single binary target prolonged (los > p75_used), strict chronological split, and transparent All-Stays vs KPI-Eligible denominators.",
    )
    s2.add_header(
        "01 · TARGET & CHRONOLOGICAL VALIDATION (TASK 1)",
        "Single binary target, strict out-of-time split, aligned denominators",
        "Joins FCT_COMPLETED_STAY to DIM_DRG_RULER (frozen 2017 NY P75) and separates Day-1 arrivals from KPI-eligible stays.",
    )

    t2_rows = [
        ["Split Role", "Year", "All Adult Stays (Day-1)", "All Prolonged % (Exc/100)", "KPI-Eligible Stays", "KPI Prolonged % (Exc/100)", "Role in CRISP-DM"],
        ["Frozen Ruler", "2017", "1,020 NY cells", "—", "—", "—", "Static p75_used in DIM_DRG_RULER"],
        ["Train Set", "2018", "111,559", "19.3% (120.8)", "106,605", "19.5% (117.0)", "Trains on all Day-1 arrivals"],
        ["Validation", "2019", "112,135", "18.2% (119.7)", "107,157", "18.3% (116.2)", "Selects primary model (KPI rules)"],
        ["Unseen Test", "2023", "99,880", "24.3% (201.1)", "94,132", "24.4% (192.8)", "Evaluated once vs. WP1 baseline"],
    ]
    s2.add_table(
        0.65, 1.44, [1.35, 0.68, 1.75, 1.82, 1.55, 1.82, 3.06], [0.42] + [0.48] * 4, t2_rows, font_size=9.1,
        alignments=["l", "c", "c", "c", "c", "c", "l"],
        cell_fills={(4, 4): TERRA_LT, (4, 5): TERRA_LT},
        cell_colors={(4, 4): TERRA, (4, 5): TERRA},
    )

    s2.add_card(
        0.65, 3.96, 5.85, 2.76, "SINGLE TARGET & WP1 HYPOTHESIS COVERAGE",
        [
            ("• Primary Target: prolonged = 1 if los > p75_used, else 0", 10.2, True, NAVY),
            ("  24.4% of 2023 KPI stays (22,944 stays; 181,460 excess bed-days, avg 7.91 excess days).", 9.6, False, SLATE),
            ("• WP1 Hypotheses Tested Directly:", 10.2, True, BLUE),
            ("  H1: >=65% recall @ top 30% (tested in Sec. 3).", 9.6, False, SLATE),
            ("  H2: Post-acute concentration across risk deciles (52.0% in top 30% vs. 28.7% in bottom 30%).", 9.6, False, SLATE),
            ("  H3: Hospital identity effect after case-mix adjustment (tested via grouped permutation).", 9.6, False, SLATE),
            ("  H4: Realized bed-days saved per caught stay (measured prospectively in 90-day pilot).", 9.6, False, SLATE),
        ],
        accent=NAVY,
    )

    s2.add_card(
        6.72, 3.96, 5.96, 2.76, "LIVE 07:00 AM DILUTION CHECK (NON-KPI DEATHS / TRANSFERS)",
        [
            ("Why test all 99,880 arriving 2023 stays?", 10.2, True, TERRA),
            ("At 06:30 AM on Day 1, clinicians do not yet know which 5.8% (5,748 stays) will end in death or acute transfer (kpi_eligible = False per WP1 Rule 5).", 9.6, False, SLATE),
            ("", 4.0, False, SLATE),
            (f"• Flagging top 30% of all arrivals = {lc['total_day1_flags_30pct']:,} flags/yr ({lc['daily_day1_flags']:.1f}/day).", 9.7, True, NAVY),
            (f"• {lc['flags_on_non_kpi_stays']:,} flags fall on non-KPI stays; {lc['flags_on_kpi_stays']:,} land on KPI stays (29.6%).", 9.6, False, SLATE),
            (f"• Catches {lc['tp_kpi_caught']:,} prolonged KPI stays (41.6% recall) and still nets +${lc['net_base_paying_all_day1_flags']/1e6:.2f}M/yr Base even charging $200 on all {lc['total_day1_flags_30pct']:,} flags.", 9.7, True, GREEN),
        ],
        accent=TERRA, fill=TERRA_LT,
    )

    s2.add_footer("WP1 Parquet tables (A_ruler_p75_2017 & B_stays_statewide_{2018,2019,2023}) aligned with WP2 FCT_COMPLETED_STAY & DIM_DRG_RULER.")
    slides.append(s2)

    # =========================================================================
    # SLIDE 3: DAY-1 DATA UNDERSTANDING, 13 FEATURES & ANTI-LEAKAGE (TASK 1)
    # =========================================================================
    s3 = DualSlide(
        3,
        notes="CRISP-DM Phase 2 & 3: Day-1 input distributions, schema standardization ('true'/'Y'), and 13 clean features from FCT_DAY1_WORKLIST.",
    )
    s3.add_header(
        "02 · DAY-1 DATA UNDERSTANDING & 13-FEATURE SCHEMA (TASK 1)",
        "Clean 13-feature Day-1 table from FCT_DAY1_WORKLIST — zero leakage",
        "Profiles Day-1 inputs across 2018–2023, fixes ED coding drift, and strips redundant target-encoded columns.",
    )

    t3_rows = [
        ["Day-1 Input Dimension", "2018 Train", "2023 Test", "2023 Prolonged (Group vs. Ref)", "Data Prep / Clinical Meaning"],
        ["Older Adults (70 or Older)", f"{100*du18['share_70plus']:.1f}%", f"{100*du23['share_70plus']:.1f}%", f"{100*du23['prolonged_rate_70plus']:.1f}% vs. {100*du23['prolonged_rate_under50']:.1f}% (<50)", "Higher functional & SNF care needs"],
        ["Unplanned (Emergency / Urgent)", f"{100*du18['share_unplanned']:.1f}%", f"{100*du23['share_unplanned']:.1f}%", f"{100*du23['prolonged_rate_unplanned']:.1f}% vs. {100*du23['prolonged_rate_elective']:.1f}% (Elective)", "80.4% via ED; 'true'/'false' -> 'Y'/'N'"],
        ["Medicare / Medicaid Payers", "63.1% / 14.8%", "63.5% / 16.4%", f"{100*du23['prolonged_rate_medicare_medicaid']:.1f}% vs. {100*du23['prolonged_rate_commercial']:.1f}% (Comm.)", "92.3% of 70+ Medicare; 50.0% of <50 Medicaid"],
        ["4 Rochester Hub Hospitals", f"{100*du18['share_rochester_hub']:.1f}%", f"{100*du23['share_rochester_hub']:.1f}%", f"{100*du23['prolonged_rate_hub']:.1f}% vs. {100*du23['prolonged_rate_community']:.1f}% (13 sites)", "Concentrates complex referrals & bed delays"],
        ["Missing 3-Digit ZIP", "0.9% (995)", "1.1% (1,020)", "Retained as 'MISSING' + flag", "is_missing_zip = 1 avoids dropping patients"],
    ]
    s3.add_table(
        0.65, 1.44, [2.45, 1.15, 1.15, 2.55, 4.73], [0.40] + [0.44] * 5, t3_rows, font_size=9.1,
        alignments=["l", "c", "c", "c", "l"],
    )

    s3.add_card(
        0.65, 4.22, 6.05, 2.52, "13 CLEAN DAY-1 FEATURES (ALIGNED WITH WP2 GOLD)",
        [
            ("• Admin, Arrival & Demographics (8 — Lower-Bound Control):", 10.0, True, NAVY),
            ("  permanent_facility_id, type_of_admission, emergency_department_indicator, payment_typology_1, age_group, gender, zip_code_3_digits, is_missing_zip.", 9.5, False, SLATE),
            ("• Provisional Clinical Proxy (5 — EDIS Working Diagnosis):", 10.0, True, BLUE),
            ("  apr_mdc_code, apr_medical_surgical, apr_drg_code, apr_severity_of_illness_code, p75_used (from DIM_DRG_RULER).", 9.5, False, SLATE),
        ],
        accent=BLUE,
    )

    s3.add_card(
        6.90, 4.22, 5.78, 2.52, "ANTI-LEAKAGE & MISSING WP2 SIGNALS",
        [
            ("• Strictly Excluded (Post-Discharge Leakage):", 10.0, True, TERRA),
            ("  los, los_capped, patient_disposition, total_costs, kpi_eligible, excess_bed_days.", 9.5, False, SLATE),
            ("• Excluded Protected Attributes (Fairness Only):", 10.0, True, GREEN),
            ("  race and ethnicity never enter training; audited post-hoc.", 9.5, False, SLATE),
            ("• Missing in Public SPARCS (Added in WP4 Pilot):", 10.0, True, NAVY),
            ("  lives_alone_flag, prior_nursing_home_flag & open_snf_beds_nearby.", 9.5, False, SLATE),
        ],
        accent=TERRA, fill=MUTED_CARD,
    )

    s3.add_footer("Matches WP2 Gold Data Dictionary: FCT_DAY1_WORKLIST, DIM_FACILITY, DIM_PATIENT, and DIM_DRG_RULER.")
    slides.append(s3)

    # =========================================================================
    # SLIDE 4: TECHNIQUE & CANDIDATE MODELS ON 2019 VALIDATION (TASKS 2 & 3)
    # =========================================================================
    s4 = DualSlide(
        4,
        notes="Tasks 2 & 3: Justifies supervised HistGradientBoosting and compares 4 models + random on 107,157 validation KPI stays in 2019.",
    )
    s4.add_header(
        "03 · TECHNIQUE & CANDIDATE MODELS ON 2019 VALIDATION (TASKS 2 & 3)",
        "HistGradientBoosting leads every metric on 2019 validation",
        "Supervised tabular boosting captures hospital × diagnosis × age interactions in 3.7s on CPU without GPU overhead.",
    )

    s4.add_card(
        0.65, 1.44, 5.45, 2.02, "WHY SUPERVISED HISTOGRAM GRADIENT BOOSTING?",
        [
            ("• Supervised over Unsupervised:", 9.9, True, NAVY),
            ("  Verified historical labels optimize the 07:00 AM ranking directly; clustering cannot rank daily risk.", 9.4, False, SLATE),
            ("• HistGradientBoosting over Linear & Deep Nets:", 9.9, True, BLUE),
            ("  Splits high-cardinality hospital & DRG codes natively and learns non-linear interactions in 3.7s on CPU.", 9.4, False, SLATE),
        ],
        accent=NAVY,
    )

    t4_rows = [
        ["Candidate Model (2019 Val KPI, n=107k)", "Train", "Val AUC", "Rec @30%", "Prec @30%"],
        ["Random 30% Selection", "0.0s", "0.500", "30.0%", "18.3%"],
        ["Simple Clinical Heuristic (WP1 EDA)", "0.01s", f"{heur['val']['auc']:.3f}", f"{100*heur['val']['recall_at_30']:.1f}%", f"{100*heur['val']['precision_at_30']:.1f}%"],
        ["Logistic Regression (L2, one-hot)", f"{lr_m['train_sec']:.1f}s", f"{lr_m['val']['auc']:.3f}", f"{100*lr_m['val']['recall_at_30']:.1f}%", f"{100*lr_m['val']['precision_at_30']:.1f}%"],
        ["Random Forest (150 bagged trees)", f"{rf_m['train_sec']:.1f}s", f"{rf_m['val']['auc']:.3f}", f"{100*rf_m['val']['recall_at_30']:.1f}%", f"{100*rf_m['val']['precision_at_30']:.1f}%"],
        ["HistGradientBoosting [Selected]", f"{hgb['train_sec']:.1f}s", f"{hgb['val']['auc']:.3f}", f"{100*hgb['val']['recall_at_30']:.1f}%", f"{100*hgb['val']['precision_at_30']:.1f}%"],
    ]
    s4.add_table(
        0.65, 3.64, [2.53, 0.62, 0.75, 0.78, 0.77], [0.44] + [0.52] * 5, t4_rows, font_size=9.0,
        alignments=["l", "c", "c", "c", "c"],
        cell_fills={(5, 0): GREEN_BG, (5, 1): GREEN_BG, (5, 2): GREEN_BG, (5, 3): GREEN_BG, (5, 4): GREEN_BG},
        cell_colors={(5, 2): GREEN, (5, 3): GREEN, (5, 4): GREEN},
    )

    s4.add_image(6.28, 1.44, 6.40, 4.30, FIG_DIR / "chart1_model_comparison.png")
    s4.add_text(6.28, 5.88, 6.40, 0.86, [
        ("Validation Selection Rule: ", 10.0, True, NAVY),
        ("HistGradientBoosting wins 2019 Validation by +0.087 AUC (+10.2 pp recall) over the heuristic and +0.019 AUC over Random Forest, locking in a single model before touching 2023.", 9.7, False, SLATE),
    ], line_mult=1.16)

    s4.add_footer("Trained on 2018 FL all adult stays (n=111,559); compared on 2019 FL KPI-eligible validation stays (n=107,157).")
    slides.append(s4)

    # =========================================================================
    # SLIDE 5: UNSEEN 2023 TEST, COMPACT DECILES & H1/H2 (TASK 4)
    # =========================================================================
    s5 = DualSlide(
        5,
        notes="Task 4: Evaluated once on 94,132 unseen 2023 KPI stays. Cuts KPI from 192.8 to 182.5; compact deciles verify H2 post-acute concentration.",
    )
    s5.add_header(
        "04 · UNSEEN 2023 TEST EVALUATION & COMPACT DECILES (TASK 4)",
        "Cuts regional KPI from 192.8 to 182.5; confirms H2 post-acute gradient",
        "Evaluated once on 94,132 unseen 2023 KPI stays across a +6.1 pp post-COVID jump in prolonged stays.",
    )

    t5_top = [
        ["2023 Test Benchmark / Model", "AUC", "Rec@30%", "Prec@30%", "Post-KPI", "Base Net"],
        ["2023 Baseline / WP1 H1 (65%)", "—", "0% / 65%", "— / 52.8%", "192.8->176.9", "+$17.53M"],
        ["Random 30% Flagging", "0.500", "30.0%", "24.4%", "185.5", "+$5.05M"],
        ["Admin-Only Control (No Diag.)", f"{adm_c['test']['auc']:.3f}", f"{100*adm_c['test']['recall_at_30']:.1f}%", f"{100*adm_c['test']['precision_at_30']:.1f}%", f"{adm_c['test_post_kpi_base']:.1f}", f"+${adm_c['test_net_Base (1.0d, 50%)']/1e6:.2f}M"],
        ["Simple Heuristic (WP1 EDA)", f"{heur['test']['auc']:.3f}", f"{100*heur['test']['recall_at_30']:.1f}%", f"{100*heur['test']['precision_at_30']:.1f}%", f"{heur['test_post_kpi_base']:.1f}", f"+${heur['test_net_Base (1.0d, 50%)']/1e6:.2f}M"],
        ["Random Forest (150 trees)", f"{rf_m['test']['auc']:.3f}", f"{100*rf_m['test']['recall_at_30']:.1f}%", f"{100*rf_m['test']['precision_at_30']:.1f}%", f"{rf_m['test_post_kpi_base']:.1f}", f"+${rf_m['test_net_Base (1.0d, 50%)']/1e6:.2f}M"],
        ["HistGradientBoosting [Selected]", f"{hgb['test']['auc']:.3f}", f"{100*hgb['test']['recall_at_30']:.1f}%", f"{100*hgb['test']['precision_at_30']:.1f}%", f"{hgb['test_post_kpi_base']:.1f}", f"+${hgb['test_net_Base (1.0d, 50%)']/1e6:.2f}M"],
    ]
    s5.add_table(
        0.65, 1.42, [2.16, 0.58, 0.72, 0.74, 0.88, 0.78], [0.36] + [0.38] * 6, t5_top, font_size=8.5,
        alignments=["l", "c", "c", "c", "c", "r"],
        cell_fills={(6, 0): GREEN_BG, (6, 4): GREEN_BG, (6, 5): GREEN_BG},
        cell_colors={(6, 4): GREEN, (6, 5): GREEN},
    )

    dc = R["deciles_compact"]
    t5_dec = [["Risk Bucket (2023 Test)", "Prol. %", "Exc/100", "Post-Acute", "Cum Rec / Exc"]]
    for row in dc:
        bshort = row["bucket"].replace(" · Worklist Cutoff", " (Cutoff)").replace("Middle 40%", "30–70%").replace("Bottom 30%", "70–100%")
        t5_dec.append([
            bshort,
            f"{100*row['prolonged_rate']:.1f}%",
            f"{row['excess_per_100']:.1f}",
            f"{100*row['post_acute_rate']:.1f}%",
            f"{100*row['cum_recall']:.1f}% / {100*row['cum_excess_capture']:.1f}%",
        ])
    s5.add_table(
        0.65, 4.24, [1.96, 0.74, 0.78, 0.92, 1.46], [0.36] + [0.41] * 5, t5_dec, font_size=8.6,
        alignments=["l", "c", "c", "c", "c"],
        cell_fills={(3, 0): TERRA_LT, (3, 4): TERRA_LT},
        cell_colors={(3, 0): TERRA, (3, 4): TERRA},
    )

    s5.add_image(6.66, 1.42, 6.02, 4.18, FIG_DIR / "chart2_lift_and_calibration.png")
    s5.add_card(
        6.66, 5.72, 6.02, 1.06, "WP4 FUTURE RETRAIN NOTE (ENSEMBLE & HURDLE)",
        [
            ("HGB won 2019 Val (0.680 vs. 0.661), while shallower bagged trees in Random Forest held up slightly better on post-COVID 2023 (0.636 vs. 0.634). In WP4, test a simple HGB + RF average alongside an excess-days hurdle score.", 9.3, False, SLATE),
        ],
        accent=BLUE, fill=BLUE_LT, pad=0.12,
    )

    s5.add_footer("Logistic Regression on 2023 Test: 0.631 AUC, 42.4% Recall@30%, +$9.46M Base. H2 verified by 52.0% post-acute rate in Top 30% vs. 28.7% in D8–D10.")
    slides.append(s5)

    # =========================================================================
    # SLIDE 6: BUSINESS TRANSLATION & ERROR COSTS (TASK 5)
    # =========================================================================
    s6 = DualSlide(
        6,
        notes="Task 5: Confusion matrix and asymmetric error costs ($200 FP vs $1,554 Base FN = 7.8x). Base nets +$9.37M/yr; Cash-Only loses -$2.02M/yr.",
    )
    s6.add_header(
        "05 · BUSINESS TRANSLATION & ERROR COSTS (TASK 5)",
        "A missed prolonged stay costs 7.8× more than a false alarm",
        "Base Case returns +$9.37M/yr (+$4.32M over random), but positive ROI requires refilling freed beds.",
    )

    s6.add_card(
        0.65, 1.44, 4.78, 2.04, "2023 CONFUSION MATRIX (TOP 30% = 28,240)",
        [
            ("TP = 9,664 caught · FP = 18,576 extra · FN = 13,280 · TN = 52,612", 9.2, True, NAVY),
            ("• Cost of 1 False Positive (FP): $200 nurse review (~3h, zero harm).", 9.4, False, SLATE),
            ("• Cost of 1 False Negative (FN): $1,554 foregone Base value ($375 cash + 50% × $2,359 bed refill) -> 7.8× FP (p* = 12.9%).", 9.4, True, TERRA),
        ],
        accent=TERRA,
    )

    t6_rows = [
        ["WP1 Economic Scenario", "FN Gross", "Break-Even p*", "Selected HGB Net"],
        ["Cash-Only (1.0d, 0%)", "$375", "53.3%", "-$2.02M / yr"],
        ["Conservative (0.5d, 25%)", "$482", "41.5%", "-$0.99M / yr"],
        ["Base Case (1.0d, 50%)", "$1,554", "12.9%", "+$9.37M / yr"],
        ["Optimistic (1.5d, 75%)", "$3,216", "6.2%", "+$25.43M / yr"],
    ]
    s6.add_table(
        0.65, 3.60, [1.80, 0.82, 0.98, 1.18], [0.38] + [0.39] * 4, t6_rows, font_size=9.0,
        alignments=["l", "c", "c", "r"],
        cell_fills={(1, 3): TERRA_LT, (2, 3): TERRA_LT, (3, 0): GREEN_BG, (3, 3): GREEN_BG, (4, 3): GREEN_BG},
        cell_colors={(1, 3): TERRA, (2, 3): TERRA, (3, 3): GREEN, (4, 3): GREEN},
    )

    s6.add_text(0.65, 5.66, 4.78, 1.12, [
        ("Staffing Cap vs. Bed-Refill Risk: ", 9.8, True, NAVY),
        ("Because Base p* = 12.9%, Deciles 1–9 are all profitable, so 30% (~77 KPI flags/day across 45 staff) is a staffing cap. Under Cash-Only/Conservative, 34.2% precision sits below 41.5%–53.3% break-even.", 9.3, False, SLATE),
    ], line_mult=1.15)

    s6.add_image(5.58, 1.44, 7.10, 4.38, FIG_DIR / "chart3_profit_and_error_costs.png")
    s6.add_text(5.58, 5.96, 7.10, 0.80, [
        ("Pure Targeting Lift: ", 10.0, True, NAVY),
        ("Random 30% flagging yields +$5.05M/yr in the Base case; HistGradientBoosting adds +$4.32M/yr in pure targeting value using existing admission data.", 9.7, False, SLATE),
    ], line_mult=1.16)

    s6.add_footer("Verified WP1 2023 constants: ALOS = 6.69d, avg stay cost = $18,777, variable cash = $375/d (16%), refilled bed margin = $2,359/d, flag = $200.")
    slides.append(s6)

    # =========================================================================
    # SLIDE 7: EXPLAINABILITY — GLOBAL (H3) & LOCAL SHAPLEY (TASK 6)
    # =========================================================================
    s7 = DualSlide(
        7,
        notes="Task 6: True grouped permutation importance confirms H3 (19.5% hospital process share); exact grouped Shapley sums from 19.1% baseline.",
    )
    s7.add_header(
        "06 · CLINICAL EXPLAINABILITY: GLOBAL & BEDSIDE SHAPLEY (TASK 6)",
        "Diagnosis (42%), Arrival (22%) and Hospital Process (20%) drive risk",
        "True grouped permutation confirms WP1 H3; exact grouped Shapley gives additive bedside reason codes.",
    )

    s7.add_card(
        0.65, 1.44, 4.68, 2.38, "GLOBAL GROUPED PERMUTATION (20,000 STAYS)",
        [
            ("• Provisional Diagnosis & Severity: 41.8% (ΔAUC 0.0727)", 9.8, True, NAVY),
            ("• Unplanned ED / Arrival Channel: 21.6% (ΔAUC 0.0376)", 9.8, True, BLUE),
            ("• Hospital Identity: 19.5% (ΔAUC 0.0339) -> Confirms H3", 9.8, True, TERRA),
            ("  Site discharge workflows predict delays beyond illness mix.", 9.4, False, SLATE),
            ("• Age (7.8%), Payer (6.7%), 3-Digit ZIP & Sex (2.5%)", 9.5, False, SLATE),
        ],
        accent=NAVY,
    )

    hi = R["explainability"]["local_high_risk"]
    lo = R["explainability"]["local_low_risk"]
    s7.add_card(
        0.65, 3.98, 4.68, 2.78, "EXACT ADDITIVE SHAPLEY (BASELINE = 19.1%)",
        [
            (f"Flagged (64.7%): 70+, Emergency ED, Medicare", 9.8, True, TERRA),
            (f"Strong Memorial · DRG {hi['drg']} (Bowel Surg, Sev {hi['severity']})", 9.4, False, SLATE),
            ("  +34.7 Diagnosis · +5.0 ED · +3.7 Hub · +1.6 Payer · +1.5 Age", 9.3, True, NAVY),
            (f"  Outcome: {hi['actual_los']}d (P75=9d -> 26 excess d) -> Skilled Nursing Home.", 9.4, False, GREEN),
            ("", 3.0, False, SLATE),
            (f"Unflagged (4.2%): 30–49, Elective, Private Ins., Noyes", 9.8, True, BLUE),
            (f"  DRG {lo['drg']} Sev 1 (-8.5 Diag, -3.5 Elective) -> 1d Home.", 9.4, False, SLATE),
        ],
        accent=TERRA, fill=TERRA_LT,
    )

    s7.add_image(5.48, 1.44, 7.20, 4.38, FIG_DIR / "chart4_explainability.png")
    s7.add_text(5.48, 5.96, 7.20, 0.80, [
        ("Clinician Challengeability: ", 10.0, True, NAVY),
        ("Every 07:00 AM alert displays the exact percentage-point shifts summing from the 19.1% regional baseline, letting nurses audit or override any score.", 9.7, False, SLATE),
    ], line_mult=1.16)

    s7.add_footer("Global: joint column permutation per group (5 repeats, n=20,000). Local: exact 2^6 = 64 coalition Shapley values vs. 2018 training cohort.")
    slides.append(s7)

    # =========================================================================
    # SLIDE 8: DAY-1 RISK PROFILE, FAIRNESS CHECK & SPARCS CEILING (TASKS 6 & 8)
    # =========================================================================
    s8 = DualSlide(
        8,
        notes="Post-hoc fairness check (race/ethnicity excluded from training) shows zero racial under-serving and flags Medicaid age-payer gap for WP4.",
    )
    s8.add_header(
        "07 · SUBGROUP FAIRNESS & PUBLIC-DATA CEILING (TASKS 6 & 8)",
        "Zero racial under-serving; Medicaid gap points to WP2 SNF bed feed",
        "Race and ethnicity are excluded from training and audited post-hoc across all 94,132 test stays.",
    )

    s8.add_card(
        0.65, 1.44, 4.68, 2.74, "POST-HOC FAIRNESS CHECK (RACE HELD OUT)",
        [
            ("• Racial Equity Confirmed:", 10.0, True, GREEN),
            ("  Black patients face higher prolonged rates (28.0% vs. 23.8% White; 287.6 vs. 174.6 excess days/100) and receive higher flag rates (35.7% vs. 28.9%) and recall (47.2% vs. 40.8%).", 9.5, False, SLATE),
            ("• Medicaid Age–Payer Caveat:", 10.0, True, AMBER),
            ("  Medicaid has high excess days (212.1/100) but lower recall (38.4% vs. 45.5% Medicare) because 50.0% of adult Medicaid stays are under age 50.", 9.5, False, SLATE),
        ],
        accent=GREEN,
    )

    s8.add_card(
        0.65, 4.34, 4.68, 2.42, "WHY PUBLIC SPARCS STOPS AT 42.1% RECALL",
        [
            ("Missing Day-1 signals already designed in WP2:", 10.0, True, NAVY),
            ("1. lives_alone_flag & prior_nursing_home_flag (extracted on-prem from Day-1 nursing intake notes).", 9.5, False, SLATE),
            ("2. open_snf_beds_nearby (06:00 AM Health Data NY feed uhyy-xp9s, including Medicaid-accepting SNF beds).", 9.5, False, SLATE),
            ("Wiring both in the 4-hospital pilot directly targets WP1's 65% goal and Medicaid parity.", 9.5, True, BLUE),
        ],
        accent=BLUE, fill=BLUE_LT,
    )

    s8.add_image(5.48, 1.44, 7.20, 4.38, FIG_DIR / "chart5_fairness_and_drift.png")
    s8.add_text(5.48, 5.96, 7.20, 0.80, [
        ("Governance Rule: ", 10.0, True, NAVY),
        ("Monthly audits on FCT_COMPLETED_STAY track recall and flag rates across race and payer groups alongside overall KPI reduction.", 9.7, False, SLATE),
    ], line_mult=1.16)

    s8.add_footer("Aligned with WP1 Step 8 fairness baseline (287.6 Black vs. 174.6 White excess days/100) and WP2 FCT_DAY1_WORKLIST schema.")
    slides.append(s8)

    # =========================================================================
    # SLIDE 9: SCALABILITY & PRODUCTION OPERATION (TASK 7)
    # =========================================================================
    s9 = DualSlide(
        9,
        notes="Task 7: End-to-end CPU benchmarks aligned with WP2 volumes (275/day FL; 1,471,788/yr ≈ 4,030/day NY State) and PostgreSQL <15 ms reads.",
    )
    s9.add_header(
        "08 · SCALABILITY & DAY-TO-DAY OPERATION (TASK 7)",
        "Millisecond 06:30 scoring scales to all 1.47M NY adult stays",
        "Measured end-to-end CPU benchmarks (encoding + scoring) and database serving aligned with WP2.",
    )

    s9.add_stat_card(
        0.65, 1.44, 3.85, 1.60, f"{sc['fl_daily_e2e_ms']:.1f} ms",
        "Daily FL Batch (275 stays)",
        f"All NY State (4,030/day): {sc['ny_daily_e2e_ms']:.1f} ms\nIncludes feature encoding + predict_proba",
        fill=NAVY, stat_color=PEACH,
    )
    s9.add_stat_card(
        4.74, 1.44, 3.85, 1.60, f"{sc['fl_train_sec']:.2f} s",
        "FL Retrain (111,559 stays)",
        f"All NY 2023 (1,471,788 stays): {sc['ny_train_sec']:.1f} s\nSingle standard CPU container (no GPU)",
        fill=BLUE, stat_color=CARD_BG,
    )
    s9.add_stat_card(
        8.83, 1.44, 3.85, 1.60, f"{sc['ny_train_peak_mb']:.0f} MB",
        "Peak RAM (1.47M NY stays)",
        "45–600 case managers read pre-scored\nPostgreSQL worklist in <15 ms at 07:00",
        fill=TERRA, stat_color=CARD_BG,
    )

    t9_rows = [
        ["Operational Dimension", "Finger Lakes (17 Hospitals)", "All NY State (~200 Hospitals)", "Fit with WP2 Architecture"],
        ["Annual Adult Stays (WP2)", "99,880 / yr (~275 / day)", "1,471,788 / yr (~4,030 / day)", "Matches WP2 Section 7 sizing"],
        ["Annual Model Retraining", f"111,559 rows -> {sc['fl_train_sec']:.2f} s", f"1,471,788 rows -> {sc['ny_train_sec']:.1f} s ({sc['ny_train_peak_mb']:.0f} MB)", "Single CPU container; WP2 PySpark handles multi-year notes"],
        ["06:30 AM Batch Scoring", f"275 stays -> {sc['fl_daily_e2e_ms']:.1f} ms", f"4,030 stays -> {sc['ny_daily_e2e_ms']:.1f} ms", "Completes well inside 06:30–07:00 AM SLA"],
        ["07:00 AM User Concurrency", "~45 case managers", "~600 case managers", "Pre-written to on-prem PostgreSQL (<15 ms B-Tree read)"],
    ]
    s9.add_table(0.65, 3.24, [2.45, 2.65, 2.85, 4.08], [0.42] + [0.45] * 4, t9_rows, font_size=9.1, alignments=["l", "c", "c", "l"])

    s9.add_card(
        0.65, 5.62, 12.03, 1.16, "MONITORING & RETRAINING CADENCE",
        [
            ("• Daily (06:15–06:30 AM): WP2 dbt gates check completeness & freshness before writing top-30% hospital ranks to FCT_DAY1_WORKLIST.", 9.6, False, SLATE),
            ("• Monthly & Annual: Track realized KPI, precision/recall, and race/Medicaid parity in FCT_COMPLETED_STAY; retrain annually on frozen 2017 DIM_DRG_RULER.", 9.6, False, SLATE),
        ],
        accent=GREEN, fill=MUTED_CARD,
    )
    s9.add_footer("Benchmarked directly on WP1 Parquet datasets in Python / scikit-learn (tracemalloc peak memory, end-to-end OrdinalEncoder + HistGradientBoosting).")
    slides.append(s9)

    # =========================================================================
    # SLIDE 10: UNCERTAINTY, RECOMMENDATION (IMPROVE) & DECISION-OWNER Q&A
    # =========================================================================
    s10 = DualSlide(
        10,
        notes="Task 8: Recommendation IMPROVE via 90-day pilot in 4 Rochester hubs (+$7.51M/yr Base, 89.3% excess days) with explicit Go/No-Go gates and Q&A.",
    )
    s10.add_header(
        "09 · UNCERTAINTY, RECOMMENDATION & OWNER Q&A (TASK 8)",
        "Recommendation: IMPROVE via a 90-day pilot in 4 Rochester hubs",
        "Economic bed-refill assumptions outweigh statistical noise by 50× — pilot in high-occupancy hubs first.",
    )

    s10.add_rect(0.65, 1.42, 4.92, 0.50, fill=TERRA, border=None, border_w=0, rounded=True)
    s10.add_text(0.80, 1.47, 4.62, 0.40, [("VERDICT: IMPROVE (90-DAY PILOT -> GATED ROLLOUT)", 10.6, True, CARD_BG, FONT_SANS)], valign="m")

    s10.add_card(
        0.65, 2.02, 4.92, 2.38, "4-HOSPITAL ROCHESTER PILOT (89.3% OF DELAYS)",
        [
            ("Strong Memorial, Rochester General, Unity & Highland = 76.2% of stays (71,754) and +$7.51M/yr Base net value:", 9.3, True, NAVY),
            ("1. Days 1–30 (Silent Shadow): Wire EDIS, lives_alone_flag, prior_nursing_home_flag & open_snf_beds_nearby (SLA >=99%, AUC >=0.68).", 9.2, False, SLATE),
            ("2. Days 31–90 (Controlled Wards): Test 07:00 list + Shapley reasons vs. matched control wards (measures H4).", 9.2, False, SLATE),
            ("3. Day-90 Gate: Scale to 17 sites if uptake >=75%, precision >=42%, saved >=0.5d/stay & refill >=40%.", 9.2, True, GREEN),
        ],
        accent=GREEN, fill=GREEN_BG, pad=0.13,
    )

    s10.add_card(
        0.65, 4.50, 4.92, 2.28, "THE DECISION OWNER'S 3 QUESTIONS",
        [
            ("1. Impact & Risk: KPI 192.8 -> 182.5; +$9.37M/yr Base (CI $9.13–$9.62M), -$2.02M if 0% bed refill.", 9.1, False, SLATE),
            ("2. Validation & Errors: 2018->2019->2023 split; 34.2% precision (65.8% $200 FPs; FN costs 7.8× FP).", 9.1, False, SLATE),
            ("3. Clinical Logic: Diagnosis (41.8%), ED Arrival (21.6%), Hospital (19.5%, H3) + bedside Shapley.", 9.1, False, SLATE),
        ],
        accent=NAVY, pad=0.13,
    )

    s10.add_image(5.72, 1.42, 6.96, 4.38, FIG_DIR / "chart6_uncertainty_and_roadmap.png")
    s10.add_text(5.72, 5.94, 6.96, 0.82, [
        ("Why IMPROVE (Not Full Deploy, Not Stop): ", 10.0, True, NAVY),
        ("Current Day-1 data already clears Base break-even by +$9.37M/yr, while wiring WP2's EHR & SNF signals in the 4 Rochester hubs closes the gap toward WP1's 176.9 KPI target.", 9.6, False, SLATE),
    ], line_mult=1.16)

    s10.add_footer("Selected HistGradientBoosting 95% Bootstrap CI (200 resamples): AUC [0.629, 0.637], Recall@30% [41.5%, 42.7%], Post-KPI [182.3, 182.7].")
    slides.append(s10)

    return slides


def main():
    slides = build_slides()
    assert len(slides) == 10, f"Expected 10 slides, got {len(slides)}"

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    blank_layout = prs.slide_layouts[6]
    for s in slides:
        s.write_to_pptx(prs, blank_layout)
    prs.save(OUT_PPTX)

    with PdfPages(OUT_PDF) as pdf:
        for s in slides:
            s.render_to_pdf(pdf)

    print(f"Generated {len(slides)} slides cleanly:\n  - {OUT_PPTX}\n  - {OUT_PDF}")


if __name__ == "__main__":
    main()
