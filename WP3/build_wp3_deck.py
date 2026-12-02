"""
Build WP3 executive slide deck in both PPTX and PDF formats using the exact
WP1/WP2 editorial Cream-and-Navy visual language, synchronized 100% with
WP3/results/wp3_metrics.json, WP3/figures/chart1..6.png, and
WP3/WP3_Presentation_Notes.md.
"""

from pathlib import Path
import json
import re
import textwrap
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.image import imread

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

WP3_DIR = Path("/Users/andreabrugnera/Documents/Andrea/UPM/Data Analysis/data-analysis-project/WP3")
FIG_DIR = WP3_DIR / "figures"
METRICS_PATH = WP3_DIR / "results" / "wp3_metrics.json"
NOTES_PATH = WP3_DIR / "WP3_Presentation_Notes.md"
OUT_PPTX = WP3_DIR / "WP3 – Data Science Modeling.pptx"
OUT_PDF = WP3_DIR / "WP3 – Data Science Modeling.pdf"

SLIDE_W = 13.333333
SLIDE_H = 7.50

# Exact WP1/WP2 palette
NAVY = "16253D"
NAVY_CARD = "1E314F"
NAVY_LINE = "3A4B66"
CREAM_BG = "F5F3EE"
CARD_BG = "FCFBF8"
MUTED_CARD = "ECE9E1"
BORDER = "DDD8CC"
BORDER_DK = "C4C2BE"
TERRA = "B8462B"
TERRA_LT = "F9EBE6"
PEACH = "F0A47E"
BLUE = "2D6A93"
BLUE_LT = "E9F0F5"
GREEN = "1E6B45"
GREEN_BG = "E6F2EC"
AMBER = "94580A"
AMBER_BG = "FBF2E3"
SLATE = "3C4757"
MUTED = "6B7482"
LIGHT_TXT = "CADCFC"

FONT_SANS = "Calibri"
FONT_SERIF = "Georgia"


def hex_to_rgb(hex_str: str) -> RGBColor:
    return RGBColor(int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16))


def hex_to_mpl(hex_str: str) -> str:
    return "#" + hex_str


def parse_speaker_notes(notes_path: Path) -> dict[int, str]:
    text = notes_path.read_text(encoding="utf-8")
    sections = re.split(r"^## Slide (\d+)\s+—", text, flags=re.MULTILINE)
    notes = {}
    for i in range(1, len(sections), 2):
        num = int(sections[i])
        body = sections[i + 1].strip()
        lines = body.splitlines()
        title_line = lines[0].strip() if lines else ""
        rest = "\n".join(lines[1:]).strip()
        rest = rest.replace("**", "")
        notes[num] = f"Slide {num} — {title_line}\n\n{rest}"
    return notes


class DualDeck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = Inches(SLIDE_W)
        self.prs.slide_height = Inches(SLIDE_H)
        self.blank_layout = self.prs.slide_layouts[6]
        self.pdf = PdfPages(OUT_PDF)

    def new_slide(self, slide_num: int, bg_color: str = CREAM_BG, notes: str = "") -> "DualSlide":
        return DualSlide(self, slide_num, bg_color=bg_color, notes=notes)

    def close(self):
        self.prs.save(OUT_PPTX)
        self.pdf.close()


class DualSlide:
    def __init__(self, deck: DualDeck, slide_num: int, bg_color: str = CREAM_BG, notes: str = ""):
        self.deck = deck
        self.slide_num = slide_num
        self.bg_color = bg_color
        self.is_dark = bg_color == NAVY

        self.ppt_slide = deck.prs.slides.add_slide(deck.blank_layout)
        bg = self.ppt_slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = hex_to_rgb(bg_color)
        if notes:
            notes_slide = self.ppt_slide.notes_slide
            notes_slide.notes_text_frame.text = notes

        self.fig = plt.figure(figsize=(SLIDE_W, SLIDE_H), dpi=150)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, SLIDE_W)
        self.ax.set_ylim(SLIDE_H, 0)
        self.ax.axis("off")
        self.fig.patch.set_facecolor(hex_to_mpl(bg_color))
        self.ax.set_facecolor(hex_to_mpl(bg_color))

    def finish(self):
        self.deck.pdf.savefig(self.fig, facecolor=self.fig.get_facecolor())
        plt.close(self.fig)

    def add_rect(self, x, y, w, h, fill=CARD_BG, border=BORDER, border_w=0.8, rounded=True):
        shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
        shp = self.ppt_slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
        if rounded:
            try:
                shp.adjustments[0] = 0.03
            except Exception:
                pass
        if fill is not None:
            shp.fill.solid()
            shp.fill.fore_color.rgb = hex_to_rgb(fill)
        else:
            shp.fill.background()
        if border is not None and border_w > 0:
            shp.line.color.rgb = hex_to_rgb(border)
            shp.line.width = Pt(border_w)
        else:
            shp.line.fill.background()

        fc = hex_to_mpl(fill) if fill is not None else "none"
        ec = hex_to_mpl(border) if (border is not None and border_w > 0) else "none"
        lw = border_w if (border is not None and border_w > 0) else 0
        if rounded:
            box = patches.FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0,rounding_size=0.09",
                facecolor=fc,
                edgecolor=ec,
                linewidth=lw,
            )
        else:
            box = patches.Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=lw)
        self.ax.add_patch(box)

    def add_line(self, x1, y1, x2, y2, color=BORDER, width=0.9):
        if abs(y2 - y1) < 1e-6:
            self.add_rect(x1, y1, x2 - x1, 0.015, fill=color, border=None, border_w=0, rounded=False)
        else:
            self.add_rect(x1, y1, 0.015, y2 - y1, fill=color, border=None, border_w=0, rounded=False)

    def add_text(self, x, y, w, h, paragraphs, align="l", valign="t", line_mult=1.18):
        tb = self.ppt_slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(0.02)
        tf.margin_right = Inches(0.02)
        tf.margin_top = Inches(0.02)
        tf.margin_bottom = Inches(0.02)
        tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[valign]
        al_map = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}

        for idx, p in enumerate(paragraphs):
            txt, size, bold, col = p[:4]
            font_name = p[4] if len(p) > 4 else FONT_SANS
            para = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            para.alignment = al_map[align]
            para.line_spacing = line_mult
            para.space_after = Pt(size * 0.28)
            run = para.add_run()
            run.text = txt
            run.font.name = font_name
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = hex_to_rgb(col)

        rendered_blocks = []
        for p in paragraphs:
            txt, size, bold, col = p[:4]
            font_name = p[4] if len(p) > 4 else FONT_SANS
            # DejaVu Sans (especially bold) is slightly wider than Calibri
            factor = 0.59 if (bold or font_name == FONT_SERIF) else 0.54
            char_w_in = (size * factor) / 72.0
            chars_per_line = max(12, int((w - 0.14) / char_w_in))
            wrapped = []
            for raw_line in txt.split("\n"):
                lines = textwrap.wrap(raw_line, width=chars_per_line, break_long_words=False)
                wrapped.extend(lines if lines else [""])
            line_h = (size * line_mult) / 72.0
            para_gap = (size * 0.28) / 72.0
            rendered_blocks.append((wrapped, size, bold, col, font_name, line_h, para_gap))

        total_h = sum(len(b[0]) * b[5] + b[6] for b in rendered_blocks)
        if rendered_blocks:
            total_h -= rendered_blocks[-1][6]

        if valign == "m":
            cur_y = y + max(0.02, (h - total_h) / 2.0)
        elif valign == "b":
            cur_y = y + max(0.02, h - total_h - 0.02)
        else:
            cur_y = y + 0.02

        ha = {"l": "left", "c": "center", "r": "right"}[align]
        tx = {"l": x + 0.02, "c": x + w / 2.0, "r": x + w - 0.02}[align]
        mpl_font = {"Calibri": "DejaVu Sans", "Georgia": "DejaVu Serif"}

        for wrapped, size, bold, col, font_name, line_h, para_gap in rendered_blocks:
            for line in wrapped:
                self.ax.text(
                    tx,
                    cur_y + line_h * 0.72,
                    line,
                    fontsize=size * 0.92,
                    fontweight="bold" if bold else "normal",
                    color=hex_to_mpl(col),
                    fontfamily=mpl_font.get(font_name, "DejaVu Sans"),
                    ha=ha,
                    va="baseline",
                    parse_math=False,
                )
                cur_y += line_h
            cur_y += para_gap

    def add_header(self, kicker, title, subtitle=""):
        k_col = PEACH if self.is_dark else TERRA
        t_col = CARD_BG if self.is_dark else NAVY
        s_col = LIGHT_TXT if self.is_dark else SLATE
        line_col = NAVY_LINE if self.is_dark else BORDER

        self.add_text(0.55, 0.20, 12.23, 0.24, [(kicker.upper(), 9.2, True, k_col)])
        self.add_text(0.55, 0.42, 12.23, 0.44, [(title, 21.0, True, t_col, FONT_SERIF)])
        if subtitle:
            self.add_text(0.55, 0.88, 12.23, 0.34, [(subtitle, 10.2, False, s_col)])
        self.add_line(0.55, 1.26, 12.78, 1.26, color=line_col, width=0.9)

    def add_footer(self, source_note):
        line_col = NAVY_LINE if self.is_dark else BORDER
        txt_col = LIGHT_TXT if self.is_dark else MUTED
        self.add_line(0.55, 6.96, 12.78, 6.96, color=line_col, width=0.8)
        self.add_text(0.55, 7.03, 10.8, 0.30, [(source_note, 8.4, False, txt_col)])
        self.add_text(11.5, 7.03, 1.28, 0.30, [(f"{self.slide_num} / 10", 8.6, True, txt_col)], align="r")

    def add_card(self, x, y, w, h, title, body_paras, accent=NAVY, fill=CARD_BG, border=BORDER, title_color=None, pad=0.14):
        self.add_rect(x, y, w, h, fill=fill, border=border, border_w=0.9, rounded=True)
        if accent is not None:
            self.add_rect(x, y + 0.08, 0.06, h - 0.16, fill=accent, border=None, border_w=0, rounded=False)
        t_col = title_color if title_color else (PEACH if fill == NAVY_CARD else NAVY)
        self.add_text(x + pad + 0.04, y + 0.11, w - 2 * pad - 0.04, 0.34, [(title, 11.4, True, t_col)])
        self.add_text(x + pad + 0.04, y + 0.46, w - 2 * pad - 0.04, h - 0.56, body_paras, line_mult=1.18)

    def add_stat_card(self, x, y, w, h, stat_text, label_text, sub_text="", fill=NAVY_CARD, stat_color=PEACH, label_color=CARD_BG, border=NAVY_LINE):
        self.add_rect(x, y, w, h, fill=fill, border=border, border_w=0.9, rounded=True)
        self.add_text(x + 0.14, y + 0.11, w - 0.28, 0.50, [(stat_text, 23.0, True, stat_color)], align="l")
        self.add_text(x + 0.14, y + 0.68, w - 0.28, 0.30, [(label_text, 10.4, True, label_color)], align="l")
        if sub_text:
            s_col = LIGHT_TXT if fill in (NAVY, NAVY_CARD) else SLATE
            self.add_text(x + 0.14, y + 0.99, w - 0.28, h - 1.06, [(sub_text, 9.2, False, s_col)], align="l", line_mult=1.14)

    def add_table(self, x, y, col_widths, row_heights, rows, font_size=9.0, header_bg=NAVY, header_fg=CARD_BG, cell_fills=None, cell_colors=None, alignments=None):
        total_w = sum(col_widths)
        total_h = sum(row_heights)
        n_rows = len(rows)
        n_cols = len(col_widths)

        tbl_shape = self.ppt_slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(total_w), Inches(total_h))
        table = tbl_shape.table
        for c_idx, cw in enumerate(col_widths):
            table.columns[c_idx].width = Inches(cw)
        for r_idx, rh in enumerate(row_heights):
            table.rows[r_idx].height = Inches(rh)

        al_map = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}

        for r in range(n_rows):
            for c in range(n_cols):
                val = str(rows[r][c])
                align = alignments[c] if alignments else ("l" if c == 0 else "r")
                if r == 0:
                    bg = header_bg
                    fg = header_fg
                    is_bold = True
                else:
                    default_bg = CARD_BG if r % 2 == 1 else MUTED_CARD
                    bg = cell_fills[r][c] if (cell_fills and cell_fills[r][c]) else default_bg
                    fg = cell_colors[r][c] if (cell_colors and cell_colors[r][c]) else SLATE
                    is_bold = (c == 0)

                cell = table.cell(r, c)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_left = Inches(0.06)
                cell.margin_right = Inches(0.06)
                cell.margin_top = Inches(0.02)
                cell.margin_bottom = Inches(0.02)
                cell.fill.solid()
                cell.fill.fore_color.rgb = hex_to_rgb(bg)
                p = cell.text_frame.paragraphs[0]
                p.alignment = al_map[align]
                run = p.add_run()
                run.text = val
                run.font.name = FONT_SANS
                run.font.size = Pt(font_size)
                run.font.bold = is_bold
                run.font.color.rgb = hex_to_rgb(fg)

        cur_y = y
        for r in range(n_rows):
            rh = row_heights[r]
            cur_x = x
            for c in range(n_cols):
                cw = col_widths[c]
                val = str(rows[r][c])
                align = alignments[c] if alignments else ("l" if c == 0 else "r")
                if r == 0:
                    bg = header_bg
                    fg = header_fg
                    is_bold = True
                else:
                    default_bg = CARD_BG if r % 2 == 1 else MUTED_CARD
                    bg = cell_fills[r][c] if (cell_fills and cell_fills[r][c]) else default_bg
                    fg = cell_colors[r][c] if (cell_colors and cell_colors[r][c]) else SLATE
                    is_bold = (c == 0)

                rect = patches.Rectangle(
                    (cur_x, cur_y),
                    cw,
                    rh,
                    facecolor=hex_to_mpl(bg),
                    edgecolor=hex_to_mpl(BORDER_DK if r > 0 else header_bg),
                    linewidth=0.5,
                )
                self.ax.add_patch(rect)

                ha = {"l": "left", "c": "center", "r": "right"}[align]
                tx = {"l": cur_x + 0.06, "c": cur_x + cw / 2.0, "r": cur_x + cw - 0.06}[align]
                self.ax.text(
                    tx,
                    cur_y + rh / 2.0,
                    val,
                    fontsize=font_size * 0.90,
                    fontweight="bold" if is_bold else "normal",
                    color=hex_to_mpl(fg),
                    fontfamily="DejaVu Sans",
                    ha=ha,
                    va="center",
                    parse_math=False,
                )
                cur_x += cw
            cur_y += rh

    def add_image(self, x, y, w, h, img_path: Path):
        self.add_rect(x, y, w, h, fill=CARD_BG, border=BORDER, border_w=0.9, rounded=True)
        pad = 0.08
        box_w = w - 2 * pad
        box_h = h - 2 * pad
        arr = imread(str(img_path))
        img_h_px, img_w_px = arr.shape[:2]
        img_ratio = img_w_px / img_h_px
        box_ratio = box_w / box_h

        if img_ratio > box_ratio:
            draw_w = box_w
            draw_h = box_w / img_ratio
        else:
            draw_h = box_h
            draw_w = box_h * img_ratio

        draw_x = x + pad + (box_w - draw_w) / 2.0
        draw_y = y + pad + (box_h - draw_h) / 2.0

        self.ppt_slide.shapes.add_picture(str(img_path), Inches(draw_x), Inches(draw_y), Inches(draw_w), Inches(draw_h))
        self.ax.imshow(arr, extent=(draw_x, draw_x + draw_w, draw_y + draw_h, draw_y), aspect="auto", zorder=5)


def build_deck():
    m = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    notes = parse_speaker_notes(NOTES_PATH)

    s_sp = m["splits"]
    du_tr = m["data_understanding"]["train_2018_19_all"]
    du_te = m["data_understanding"]["test_2023_kpi"]
    r30 = m["random_30_benchmark"]
    lb = m["lower_bound_admin"]
    ub = m["models"]["HistGradientBoosting"]
    heu = m["models"]["Simple Clinical Heuristic (from WP1 EDA)"]
    lr = m["models"]["Logistic Regression"]
    rf = m["models"]["Random Forest"]
    bci = m["bootstrap_stat_ci"]
    dil = m["live_day1_all_stays_check"]
    dec = m["deciles_compact"]
    exp = m["explainability"]
    fair = m["fairness"]
    p4 = m["pilot_4_hospitals"]
    sc = m["scalability"]

    deck = DualDeck()

    # =========================================================================
    # SLIDE 1: EXECUTIVE SUMMARY (DARK HERO)
    # =========================================================================
    s1 = deck.new_slide(1, bg_color=NAVY, notes=notes.get(1, ""))
    s1.add_header(
        "WP3 · Data Science Modeling · Executive Summary",
        "Triage Model Adds +$3.1–$4.6M Base Lift, Needs Pilot First",
        "Chronological refit on 2018+2019 (223,694 stays), evaluated once on unseen 2023 (94,132 KPI stays / 99,880 all adult stays).",
    )
    # Banner: H1 missed + IMPROVE recommendation
    s1.add_rect(0.55, 1.40, 12.23, 0.56, fill=AMBER_BG, border=PEACH, border_w=1.2, rounded=True)
    s1.add_text(
        0.70,
        1.48,
        11.95,
        0.40,
        [
            (
                "RECOMMENDATION: IMPROVE — WP1 H1 (>=65% recall) NOT MET (38.8%–42.8%) · LAUNCH 90-DAY 4-HUB PILOT",
                11.4,
                True,
                NAVY,
            )
        ],
        valign="m",
    )

    # 4 Hero Stat Cards
    cw = 2.91
    gap = 0.196
    s1.add_stat_card(
        0.55,
        2.10,
        cw,
        1.48,
        f"{lb['test']['auc']:.2f}–{ub['test']['auc']:.2f}",
        "2023 Test AUC Interval",
        f"{lb['test']['recall_at_30']*100:.1f}%–{ub['test']['recall_at_30']*100:.1f}% recall @ 30% cutoff (vs. 65% H1)",
    )
    s1.add_stat_card(
        0.55 + (cw + gap),
        2.10,
        cw,
        1.48,
        f"+${lb['test_lift_net_Base (1.0d, 50%)']/1e6:.1f}–${ub['test_lift_net_Base (1.0d, 50%)']/1e6:.1f}M",
        "Base Model Lift / Yr",
        f"Above +${r30['net']['Base (1.0d, 50%)']/1e6:.2f}M random (+${lb['test_net_Base (1.0d, 50%)']/1e6:.1f}–${ub['test_net_Base (1.0d, 50%)']/1e6:.1f}M total)",
    )
    s1.add_stat_card(
        0.55 + 2 * (cw + gap),
        2.10,
        cw,
        1.48,
        f"-${abs(lb['test_net_Cash-Only (0% refill)']/1e6):.0f}M to +${ub['test_net_Optimistic (1.5d, 75%)']/1e6:.0f}M",
        "4-Scenario Total Range",
        "Driven by 0%–75% bed backfill assumption",
    )
    s1.add_stat_card(
        0.55 + 3 * (cw + gap),
        2.10,
        cw,
        1.48,
        "4 Hubs",
        "90-Day Pilot Scope",
        f"{p4['stays_share']*100:.1f}% of stays · {p4['excess_share']*100:.1f}% of excess days",
    )

    # Bottom 2 cards
    s1.add_card(
        0.55,
        3.74,
        5.98,
        3.08,
        "Boundary Limits & Why One Metric Would Overpromise",
        [
            ("• Public SPARCS lacks Day-1 ED free-text notes, lives_alone_flag, prior_nursing_home_flag, and open_snf_beds_nearby.", 9.8, False, LIGHT_TXT),
            ("• SPARCS apr_drg_code and severity (42.8% of Upper-Bound ΔAUC) are coded post-discharge and rise with in-hospital complications.", 9.8, False, LIGHT_TXT),
            ("• We report a strict Day-1 Lower Bound (0.601 AUC, 8 admin fields) alongside a Discharge-DRG Upper Bound (0.641 AUC, 13 fields).", 9.8, True, CARD_BG),
            ("• Live Day-1 30% flagging across all 99,880 stays (~82/day) gives 38.3%–42.3% KPI recall and +$2.98M–$4.40M Base lift.", 9.8, False, LIGHT_TXT),
        ],
        accent=PEACH,
        fill=NAVY_CARD,
        border=NAVY_LINE,
        title_color=PEACH,
    )
    s1.add_card(
        6.80,
        3.74,
        5.98,
        3.08,
        "Why IMPROVE Now & What the 90-Day Pilot Proves",
        [
            ("• Flagging 30% randomly already returns +$5.05M/yr under WP1's Base Case; the model adds +$3.12M to +$4.57M/yr incremental lift.", 9.8, False, LIGHT_TXT),
            ("• Top-3 deciles still concentrate 52.5% post-acute discharges (55.3% in Decile 1 with 476.3 excess days/100 stays).", 9.8, False, LIGHT_TXT),
            ("• Cash-Only (0% backfill) loses -$1.96M to -$2.31M total even while the model cuts losses by +$0.75M–$1.10M vs. random.", 9.8, False, LIGHT_TXT),
            ("• 90-day 4-hub pilot connects real Day-1 ED text and measures empirical bed backfill before regional deployment.", 9.8, True, CARD_BG),
        ],
        accent=PEACH,
        fill=NAVY_CARD,
        border=NAVY_LINE,
        title_color=PEACH,
    )
    s1.add_footer("Source: NY SPARCS 2017–2023 (11 Finger Lakes Hospitals) | WP3/results/wp3_metrics.json")
    s1.finish()

    # =========================================================================
    # SLIDE 2: PROBLEM FRAMING & CHRONOLOGICAL SPLITS
    # =========================================================================
    s2 = deck.new_slide(2, bg_color=CREAM_BG, notes=notes.get(2, ""))
    s2.add_header(
        "CRISP-DM · Business & Data Setup",
        "Strict Temporal Splits & Frozen 2017 Ruler Prevent Future Leakage",
        "Model selection happens in 2018 -> 2019; final weights refit on 2018+2019 (223,694 stays) before scoring unseen 2023 once.",
    )
    s2.add_rect(0.55, 1.38, 12.23, 0.72, fill=BLUE_LT, border=BLUE, border_w=0.9, rounded=True)
    s2.add_text(
        0.72,
        1.45,
        11.90,
        0.58,
        [
            (
                "Frozen Target Rule (DIM_DRG_RULER): prolonged = 1 if LOS > 2017 NY Statewide P75 benchmark across 1,020 DRG x Severity cells. Years 2020–2022 are excluded for COVID disruption; 2023 tests real post-pandemic generalization.",
                9.8,
                True,
                NAVY,
            )
        ],
        valign="m",
    )

    s2_rows = [
        ["Dataset Split", "Role in Pipeline", "All Adult Stays", "All Prol %", "All Exc/100", "KPI Stays", "KPI Prol %", "KPI Exc/100"],
        ["2017 NY Statewide", "Frozen P75 Ruler (1,020 cells)", "1,466,851", "—", "—", "—", "—", "—"],
        [
            "2018 Finger Lakes",
            "Stage 1 Validation Train",
            f"{s_sp['y2018']['all_stays']:,}",
            f"{s_sp['y2018']['all_prolonged_rate']*100:.1f}%",
            f"{s_sp['y2018']['all_excess_per_100']:.1f}",
            f"{s_sp['y2018']['kpi_stays']:,}",
            f"{s_sp['y2018']['kpi_prolonged_rate']*100:.1f}%",
            f"{s_sp['y2018']['kpi_excess_per_100']:.1f}",
        ],
        [
            "2019 Finger Lakes",
            "Stage 1 Model Selection (Val)",
            f"{s_sp['y2019']['all_stays']:,}",
            f"{s_sp['y2019']['all_prolonged_rate']*100:.1f}%",
            f"{s_sp['y2019']['all_excess_per_100']:.1f}",
            f"{s_sp['y2019']['kpi_stays']:,}",
            f"{s_sp['y2019']['kpi_prolonged_rate']*100:.1f}%",
            f"{s_sp['y2019']['kpi_excess_per_100']:.1f}",
        ],
        [
            "2018+2019 Combined",
            "Stage 2 Final Refit (Pre-Test)",
            f"{s_sp['y2018_19_refit']['all_stays']:,}",
            f"{s_sp['y2018_19_refit']['all_prolonged_rate']*100:.1f}%",
            f"{s_sp['y2018_19_refit']['all_excess_per_100']:.1f}",
            f"{s_sp['y2018_19_refit']['kpi_stays']:,}",
            f"{s_sp['y2018_19_refit']['kpi_prolonged_rate']*100:.1f}%",
            f"{s_sp['y2018_19_refit']['kpi_excess_per_100']:.1f}",
        ],
        [
            "2023 Finger Lakes",
            "Unseen Out-of-Time Test",
            f"{s_sp['y2023']['all_stays']:,}",
            f"{s_sp['y2023']['all_prolonged_rate']*100:.1f}%",
            f"{s_sp['y2023']['all_excess_per_100']:.1f}",
            f"{s_sp['y2023']['kpi_stays']:,}",
            f"{s_sp['y2023']['kpi_prolonged_rate']*100:.1f}%",
            f"{s_sp['y2023']['kpi_excess_per_100']:.1f}",
        ],
    ]
    s2.add_table(
        0.55,
        2.24,
        [2.15, 2.75, 1.30, 1.05, 1.25, 1.28, 1.15, 1.30],
        [0.40, 0.36, 0.36, 0.36, 0.36, 0.36],
        s2_rows,
        font_size=8.9,
        alignments=["l", "l", "r", "r", "r", "r", "r", "r"],
    )

    s2.add_card(
        0.55,
        4.80,
        5.98,
        2.02,
        "Day-1 Information Boundary: Lower vs. Upper Bounds",
        [
            ("• Lower Bound (8 fields): strictly available at 07:00 AM admission (age, sex, race/ethnicity, admission type, ED flag, payer, hospital, 3-digit ZIP).", 9.4, False, SLATE),
            ("• Upper Bound (13 fields): adds SPARCS apr_drg_code & severity (proxy for clinical complexity, though coded post-discharge).", 9.4, False, SLATE),
            ("• Missing in SPARCS: Day-1 ED text, lives_alone_flag, prior_nursing_home_flag, open_snf_beds_nearby (queued for 90-day pilot).", 9.4, True, NAVY),
        ],
        accent=TERRA,
    )
    s2.add_card(
        6.80,
        4.80,
        5.98,
        2.02,
        "Why Post-COVID Burden Makes Triage Harder Yet Essential",
        [
            ("• From 2019 to 2023, Finger Lakes KPI prolonged share rose from 18.3% to 24.4% (22,944 stays, 181,460 excess bed-days).", 9.4, False, SLATE),
            ("• Baseline excess burden jumped from 116.2 to 192.8 days/100 stays (+66%), driven by post-acute SNF capacity bottlenecks.", 9.4, False, SLATE),
            ("• WP1's 8.2% Year-1 reduction target corresponds to reaching 176.9 excess days/100 stays (-15.8 days/100 below 2023 baseline).", 9.4, True, NAVY),
        ],
        accent=BLUE,
    )
    s2.add_footer("Source: WP1 Frozen 2017 NY Ruler (DIM_DRG_RULER) & Finger Lakes SPARCS 2018–2023")
    s2.finish()

    # =========================================================================
    # SLIDE 3: DATA UNDERSTANDING & TECHNIQUE CHOICE
    # =========================================================================
    s3 = deck.new_slide(3, bg_color=CREAM_BG, notes=notes.get(3, ""))
    s3.add_header(
        "CRISP-DM · Data Understanding & Method Selection",
        "Admission Drivers Hold Steady; Classifier Fits 07:00 Triage",
        "Cohort profile comparisons (2018–2019 Refit vs. 2023 Test) and justification of binary HistGradientBoosting.",
    )

    du_rows = [
        ["Admission Signal", "2018–19 Train", "2023 KPI Test", "2023 Prolonged Rate / Insight"],
        ["Age 70+ Share", f"{du_tr['share_70plus']*100:.1f}%", f"{du_te['share_70plus']*100:.1f}%", "27.4% prol (70+) vs 18.5% (<50)"],
        ["Unplanned / ED Arrival", f"{du_tr['share_unplanned']*100:.1f}%", f"{du_te['share_unplanned']*100:.1f}%", "25.8% unpl (80.4% ED) vs 15.4% elect"],
        ["Medicare Payer", f"{du_tr['share_medicare']*100:.1f}%", f"{du_te['share_medicare']*100:.1f}%", "25.7% prol (92.3% of 70+ on Medicare)"],
        ["Medicaid Payer", f"{du_tr['share_medicaid']*100:.1f}%", f"{du_te['share_medicaid']*100:.1f}%", "50.0% of <50 stays on Medicaid"],
        ["4 Rochester Hubs", f"{du_tr['share_rochester_hub']*100:.1f}%", f"{du_te['share_rochester_hub']*100:.1f}%", "26.3% hub prol vs 18.2% community"],
        ["Missing 3-Digit ZIP", f"{du_tr['share_missing_zip']*100:.1f}%", f"{du_te['share_missing_zip']*100:.1f}%", f"{du_te['missing_zip_count']:,} rows kept via 'Missing' bin"],
    ]
    s3.add_table(
        0.55,
        1.42,
        [2.05, 1.35, 1.35, 3.05],
        [0.40, 0.44, 0.44, 0.44, 0.44, 0.44, 0.44],
        du_rows,
        font_size=8.9,
        alignments=["l", "r", "r", "l"],
    )

    s3.add_card(
        0.55,
        4.66,
        7.80,
        2.14,
        "Data Quality & WP2 Pipeline Alignment",
        [
            ("• Zero leakage from future length-of-stay, discharge disposition, or target encoding inside feature vectors.", 9.4, False, SLATE),
            ("• Categorical features (hospital, APR-DRG, ZIP prefix, payer, admission type) map directly into HistGradientBoosting native bins.", 9.4, False, SLATE),
            ("• Daily scoring reads FCT_DAY1_WORKLIST at 06:30 AM for the 07:00 AM social-work huddle; post-discharge outcomes update FCT_COMPLETED_STAY.", 9.4, True, NAVY),
        ],
        accent=BLUE,
    )

    s3.add_card(
        8.55,
        1.42,
        4.23,
        5.38,
        "Why Supervised Binary HGB?",
        [
            ("1. Matches the 07:00 AM Decision", 10.4, True, TERRA),
            ("Case managers can review only the top 30% (~82 stays/day). A binary classifier outputs calibrated P(prolonged) to sort the worklist cleanly.", 9.2, False, SLATE),
            ("2. Beats Regression on Right-Skew", 10.4, True, TERRA),
            ("Raw excess LOS spans 0 to 100+ days; regression loses threshold accuracy around the 30% staffing cutoff due to outlier squared error.", 9.2, False, SLATE),
            ("3. Beats Unsupervised Clustering", 10.4, True, TERRA),
            ("Unsupervised clusters group diagnoses rather than prioritizing discharge-delay risk against historical 2017 benchmarks.", 9.2, False, SLATE),
            ("4. Native Speed & Missingness", 10.4, True, TERRA),
            ("Histogram GBDT handles interactions (Age x ED x Site), missing ZIP codes, and scales in seconds to 1.47M NY stays.", 9.2, False, SLATE),
        ],
        accent=NAVY,
    )
    s3.add_footer("Source: Finger Lakes 2018–2023 Cohorts | WP2 FCT_DAY1_WORKLIST & FCT_COMPLETED_STAY Schema")
    s3.finish()

    # =========================================================================
    # SLIDE 4: CANDIDATE MODEL COMPARISON
    # =========================================================================
    s4 = deck.new_slide(4, bg_color=CREAM_BG, notes=notes.get(4, ""))
    s4.add_header(
        "CRISP-DM · Modeling & Evaluation",
        "HistGradientBoosting Wins Selection, Scoring 0.601–0.641 AUC on 2023",
        "Models selected on 2019 Validation, then refit on 2018+2019 (223,694 stays) for unseen 2023 evaluation.",
    )
    s4.add_image(0.55, 1.40, 6.10, 5.40, FIG_DIR / "chart1_model_comparison.png")

    m_rows = [
        ["Model (Sorted by 2023 Scope)", "2019 Val", "2023 Test", "Rec@30%", "Base Lift", "Base Tot"],
        ["Random 30% Benchmark", "0.500", "0.500", "30.0%", "$0.00M", f"+${r30['net']['Base (1.0d, 50%)']/1e6:.2f}M"],
        ["Lower Bound HGB (8 Day-1)", f"{lb['val']['auc']:.3f}", f"{lb['test']['auc']:.3f}", f"{lb['test']['recall_at_30']*100:.1f}%", f"+${lb['test_lift_net_Base (1.0d, 50%)']/1e6:.2f}M", f"+${lb['test_net_Base (1.0d, 50%)']/1e6:.2f}M"],
        ["Simple Clinical Heuristic", f"{heu['val']['auc']:.3f}", f"{heu['test']['auc']:.3f}", f"{heu['test']['recall_at_30']*100:.1f}%", f"+${heu['test_lift_net_Base (1.0d, 50%)']/1e6:.2f}M", f"+${heu['test_net_Base (1.0d, 50%)']/1e6:.2f}M"],
        ["Logistic Regression (13 f)", f"{lr['val']['auc']:.3f}", f"{lr['test']['auc']:.3f}", f"{lr['test']['recall_at_30']*100:.1f}%", f"+${lr['test_lift_net_Base (1.0d, 50%)']/1e6:.2f}M", f"+${lr['test_net_Base (1.0d, 50%)']/1e6:.2f}M"],
        ["Random Forest (13 f)", f"{rf['val']['auc']:.3f}", f"{rf['test']['auc']:.3f}", f"{rf['test']['recall_at_30']*100:.1f}%", f"+${rf['test_lift_net_Base (1.0d, 50%)']/1e6:.2f}M", f"+${rf['test_net_Base (1.0d, 50%)']/1e6:.2f}M"],
        ["Upper Bound HGB (13 f)", f"{ub['val']['auc']:.3f}", f"{ub['test']['auc']:.3f}", f"{ub['test']['recall_at_30']*100:.1f}%", f"+${ub['test_lift_net_Base (1.0d, 50%)']/1e6:.2f}M", f"+${ub['test_net_Base (1.0d, 50%)']/1e6:.2f}M"],
    ]
    fills_4 = [[None] * 6 for _ in range(7)]
    colors_4 = [[None] * 6 for _ in range(7)]
    fills_4[2] = [AMBER_BG] * 6
    fills_4[6] = [BLUE_LT] * 6
    for c in range(6):
        colors_4[2][c] = AMBER
        colors_4[6][c] = NAVY
    s4.add_table(
        6.82,
        1.40,
        [2.06, 0.72, 0.76, 0.74, 0.84, 0.84],
        [0.40, 0.37, 0.37, 0.37, 0.37, 0.37, 0.37],
        m_rows,
        font_size=8.4,
        cell_fills=fills_4,
        cell_colors=colors_4,
        alignments=["l", "r", "r", "r", "r", "r"],
    )

    s4.add_card(
        6.82,
        4.20,
        5.96,
        2.60,
        "Statistical 95% Bootstrap CIs & H1 Gap",
        [
            (
                f"• Lower Bound HGB: {lb['test']['auc']:.3f} AUC ({bci['lower_bound_admin']['auc_ci'][0]:.3f}–{bci['lower_bound_admin']['auc_ci'][1]:.3f}), {lb['test']['recall_at_30']*100:.1f}% recall ({bci['lower_bound_admin']['rec30_ci'][0]*100:.1f}%–{bci['lower_bound_admin']['rec30_ci'][1]*100:.1f}%), +{lb['extra_tp_over_random']:,} TP vs. random.",
                9.2,
                False,
                SLATE,
            ),
            (
                f"• Upper Bound HGB: {ub['test']['auc']:.3f} AUC ({bci['upper_bound_hgb']['auc_ci'][0]:.3f}–{bci['upper_bound_hgb']['auc_ci'][1]:.3f}), {ub['test']['recall_at_30']*100:.1f}% recall ({bci['upper_bound_hgb']['rec30_ci'][0]*100:.1f}%–{bci['upper_bound_hgb']['rec30_ci'][1]*100:.1f}%), +{ub['extra_tp_over_random']:,} TP vs. random.",
                9.2,
                False,
                SLATE,
            ),
            ("• Statistical intervals are tight (+/-0.005), meaning gap to WP1 H1 (65%) is structural (missing Day-1 clinical/social variables), not noise.", 9.3, True, TERRA),
            ("• Notice Logistic Regression & Random Forest tie near 0.634–0.641 on 2023 once discharge DRG is included, confirming HGB won 2019 Val cleanly.", 9.1, False, SLATE),
        ],
        accent=TERRA,
    )
    s4.add_footer("Source: 2019 Val (107,157 KPI stays) & 2023 Test (94,132 KPI stays, 1,000-sample bootstrap for AUC/Recall only)")
    s4.finish()

    # =========================================================================
    # SLIDE 5: DECILE LIFT & H2 POST-ACUTE CONCENTRATION
    # =========================================================================
    s5 = deck.new_slide(5, bg_color=CREAM_BG, notes=notes.get(5, ""))
    s5.add_header(
        "Risk Stratification & WP1 H2 Validation",
        "Top 30% Captures 53.2% of Excess Days and 52.5% Post-Acute Transfers",
        "Why prioritization beats untargeted flagging even when positive Base Case assumptions inflate cumulative total dollars.",
    )
    s5.add_image(0.55, 1.40, 6.00, 5.40, FIG_DIR / "chart2_lift_and_calibration.png")

    d_rows = [["Risk Bucket", "Prol%", "Exc/100", "PA%", "CumRec", "CumLift", "CumTot"]]
    for b in dec:
        b_label = b["bucket"].replace(" · Worklist Cutoff", " · Cutoff")
        d_rows.append([
            b_label,
            f"{b['prolonged_rate']*100:.1f}%",
            f"{b['excess_per_100']:.1f}",
            f"{b['post_acute_rate']*100:.1f}%",
            f"{b['cum_recall']*100:.1f}%",
            f"+${b['cum_lift_vs_random_base']/1e6:.2f}M",
            f"+${b['cum_net_base']/1e6:.2f}M",
        ])
    fills_5 = [[None] * 7 for _ in range(6)]
    fills_5[3] = [GREEN_BG] * 7
    s5.add_table(
        6.72,
        1.40,
        [1.68, 0.63, 0.75, 0.62, 0.72, 0.83, 0.83],
        [0.42, 0.42, 0.42, 0.42, 0.42, 0.42],
        d_rows,
        font_size=8.5,
        cell_fills=fills_5,
        alignments=["l", "r", "r", "r", "r", "r", "r"],
    )

    s5.add_card(
        6.72,
        4.12,
        6.06,
        2.68,
        "How to Read Decile Economics Without Being Misled",
        [
            ("• Top-decile intensity (H2 check): Decile 1 holds 476.3 excess days/100 stays (6.7x Deciles 8–10 at 70.9/100) and 55.3% post-acute discharges (SNF/HHA/rehab).", 9.3, False, SLATE),
            ("• Top 30% combined (D1–D3): averages 52.5% post-acute rate vs. 29.0% in bottom 30%, directly guiding social-work SNF bed coordination.", 9.3, False, SLATE),
            ("• Why CumTot reaches +$16.84M at 100%: WP1 Base assumptions (1.0d saved, 50% backfill) yield +$1,554/true prolonged vs. -$200/flag, so random screening looks profitable everywhere.", 9.3, True, NAVY),
            ("• Incremental model lift (CumLift) peaks around 30%–70% (+$4.57M to +$4.70M) and drops to $0.00M if everyone is flagged.", 9.3, True, TERRA),
        ],
        accent=GREEN,
    )
    s5.add_footer("Source: 2023 Finger Lakes KPI Test Cohort (94,132 stays, Upper Bound HGB deciles)")
    s5.finish()

    # =========================================================================
    # SLIDE 6: BUSINESS TRANSLATION, ERROR COSTS & DILUTION
    # =========================================================================
    s6 = deck.new_slide(6, bg_color=CREAM_BG, notes=notes.get(6, ""))
    s6.add_header(
        "CRISP-DM · Business Translation & Production Reality",
        "FN Costs 7.8x FP in Base Case; Live Dilution Modestly Trims Lift",
        "Translating confusion matrices into hospital operations under a 30% (~82 stays/day) social-work capacity limit.",
    )
    s6.add_image(0.55, 1.40, 6.00, 5.40, FIG_DIR / "chart3_profit_and_error_costs.png")

    s6.add_card(
        6.72,
        1.40,
        6.06,
        1.64,
        "Error Cost Asymmetry (Base Case: 1.0d Saved, 50% Backfill)",
        [
            ("• False Positive ($200 coordinator time; 18,416 UB stays): wastes screening effort on stays discharging normally.", 9.3, False, SLATE),
            ("• False Negative ($1,554 expected lost value; 13,120 UB stays): misses true prolonged stay -> 7.8x costlier than FP (break-even p* = 12.9%).", 9.3, True, NAVY),
        ],
        accent=TERRA,
    )
    s6.add_card(
        6.72,
        3.18,
        6.06,
        1.70,
        "Incremental Model Lift Over Random 30% (+$5.05M/yr)",
        [
            (f"• Upper Bound HGB: +${ub['test_lift_net_Base (1.0d, 50%)']/1e6:.2f}M/yr lift (+$9.62M total net; +{ub['extra_tp_over_random']:,} prolonged catches, -10.4 excess days/100 KPI stays).", 9.3, True, GREEN),
            (f"• Lower Bound HGB: +${lb['test_lift_net_Base (1.0d, 50%)']/1e6:.2f}M/yr lift (+$8.17M total net; +{lb['extra_tp_over_random']:,} catches, -9.4 excess days/100 KPI stays).", 9.3, False, SLATE),
        ],
        accent=GREEN,
    )
    s6.add_card(
        6.72,
        5.02,
        6.06,
        1.78,
        "Live Day-1 Dilution Check (All 99,880 Adult Admissions)",
        [
            (f"• At 07:00 AM we do not yet know which stays will end in KPI cells: 30% = {dil['upper_bound']['total_day1_flags_30pct']:,} annual flags ({dil['upper_bound']['daily_day1_flags']:.1f}/day).", 9.3, False, SLATE),
            (f"• {dil['lower_bound']['flags_on_non_kpi_stays']:,}–{dil['upper_bound']['flags_on_non_kpi_stays']:,} flags land on non-KPI stays, trimming KPI recall to {dil['lower_bound']['kpi_recall_realized']*100:.1f}%–{dil['upper_bound']['kpi_recall_realized']*100:.1f}% and Base lift to +${dil['lower_bound']['lift_vs_random_base']/1e6:.2f}M–+${dil['upper_bound']['lift_vs_random_base']/1e6:.2f}M/yr.", 9.3, True, NAVY),
        ],
        accent=BLUE,
    )
    s6.add_footer("Source: 2023 Test KPI (94,132 stays) & All Adult Admissions (99,880 stays) | WP1 Financial Parameters")
    s6.finish()

    # =========================================================================
    # SLIDE 7: EXPLAINABILITY
    # =========================================================================
    s7 = deck.new_slide(7, bg_color=CREAM_BG, notes=notes.get(7, ""))
    s7.add_header(
        "CRISP-DM · Explainability & Clinical Trust",
        "Discharge DRG Drives 42.8%; Site Effect Consistent With H3",
        "Global grouped permutation importance and local Shapley explanations keep every 07:00 AM flag auditable.",
    )
    s7.add_image(0.55, 1.40, 6.10, 5.40, FIG_DIR / "chart4_explainability.png")

    g_top = exp["global_groups"][:4]
    s7.add_card(
        6.82,
        1.40,
        5.96,
        2.44,
        "Global Grouped Permutation Drivers (% of Upper-Bound Drop)",
        [
            (f"1. {g_top[0]['group']}: {g_top[0]['share_pct']:.1f}% (ΔAUC {g_top[0]['imp_mean']:.4f}) — reflects post-discharge coding & in-hospital complications.", 9.2, True, TERRA),
            (f"2. {g_top[1]['group']}: {g_top[1]['share_pct']:.1f}% (ΔAUC {g_top[1]['imp_mean']:.4f}) — Emergency arrival vs. scheduled elective.", 9.2, False, SLATE),
            (f"3. {g_top[2]['group']}: {g_top[2]['share_pct']:.1f}% (ΔAUC {g_top[2]['imp_mean']:.4f}) — consistent with H3 (site workflow & hub referral acuity).", 9.2, True, NAVY),
            (f"4. Age ({g_top[3]['share_pct']:.1f}%), Payer (5.0%), ZIP & Sex (2.1%) complete the 100% profile.", 9.2, False, SLATE),
        ],
        accent=TERRA,
    )

    hi = exp["local_high_risk"]
    lo = exp["local_low_risk"]
    s7.add_card(
        6.82,
        4.00,
        5.96,
        2.80,
        "Local Shapley Explanations (19.2% Training Baseline)",
        [
            (f"High-Risk Stay -> {hi['pred_prob']*100:.1f}% Predicted (Actual: {hi['actual_los']}d -> SNF)", 9.8, True, TERRA),
            ("Age 70+, ED Medicare at Strong Memorial (DRG 310, Sev 3): +13.5 pp DRG/Sev, +5.8 pp ED, +4.4 pp ZIP/Sex, +3.5 pp Hub, +2.2 pp Medicare, +2.0 pp Age.", 9.1, False, SLATE),
            (f"Low-Risk Stay -> {lo['pred_prob']*100:.1f}% Predicted (Actual: {lo['actual_los']}d -> Home)", 9.8, True, GREEN),
            ("Age 30–49, Elective Private at Noyes (DRG 519, Sev 1): -10.7 pp Elective, -2.2 pp Age, -1.4 pp DRG/Sev, -1.3 pp Site, -0.9 pp Payer.", 9.1, False, SLATE),
        ],
        accent=BLUE,
    )
    s7.add_footer("Source: Grouped Permutation on 2023 Test (15,000 sample) & Shapley Contributions on Refitted HGB")
    s7.finish()

    # =========================================================================
    # SLIDE 8: DESCRIPTIVE SUBGROUP CHECK & SCALABILITY
    # =========================================================================
    s8 = deck.new_slide(8, bg_color=CREAM_BG, notes=notes.get(8, ""))
    s8.add_header(
        "Monitoring · Descriptive Subgroups & Engineering Scale",
        "No Sign of Racial Under-Flagging; NY Scales to 96s / 52ms",
        "Monitoring subgroup burden vs. flagging behavior alongside FL and NY Statewide training/scoring benchmarks.",
    )
    s8.add_image(0.55, 1.40, 6.00, 5.40, FIG_DIR / "chart5_fairness_and_drift.png")

    race_map = {r["group"]: r for r in fair["race"]}
    pay_map = {p["group"]: p for p in fair["payer"]}
    s8.add_card(
        6.72,
        1.40,
        6.06,
        2.82,
        "Descriptive Subgroup Check (2023 Test — Not Causal Proof)",
        [
            (f"• Black / African American ({race_map['Black/African American']['base_prolonged_rate']*100:.1f}% prolonged, {race_map['Black/African American']['excess_per_100']:.1f} exc/100): {race_map['Black/African American']['flag_rate']*100:.1f}% flag rate, {race_map['Black/African American']['recall_at_cutoff']*100:.1f}% recall.", 9.2, False, SLATE),
            (f"• White ({race_map['White']['base_prolonged_rate']*100:.1f}%, {race_map['White']['excess_per_100']:.1f}/100): {race_map['White']['flag_rate']*100:.1f}% flag, {race_map['White']['recall_at_cutoff']*100:.1f}% rec; Other Race: {race_map['Other Race']['flag_rate']*100:.1f}% flag, {race_map['Other Race']['recall_at_cutoff']*100:.1f}% rec.", 9.2, False, SLATE),
            ("-> No descriptive sign of racial under-flagging (higher-burden group is flagged proportionally more often).", 9.2, True, GREEN),
            (f"• Payer gap to watch: Medicaid carries {pay_map['Medicaid']['excess_per_100']:.1f} exc/100 yet gets {pay_map['Medicaid']['flag_rate']*100:.1f}% flags ({pay_map['Medicaid']['recall_at_cutoff']*100:.1f}% rec vs. Medicare {pay_map['Medicare']['recall_at_cutoff']*100:.1f}%) because SPARCS omits housing/social flags.", 9.1, True, AMBER),
        ],
        accent=GREEN,
    )

    s8.add_card(
        6.72,
        4.38,
        6.06,
        2.42,
        "O(n * d) Compute Scalability (Finger Lakes -> NY Statewide)",
        [
            (f"• Finger Lakes (11 sites, {sc['fl_refit_rows']:,} train rows): refits in {sc['fl_refit_sec']:.2f}s; scores {sc['fl_daily_rows']} daily stays end-to-end in {sc['fl_daily_e2e_ms']:.1f} ms.", 9.3, False, SLATE),
            (f"• NY Statewide (all hospitals, {sc['ny_2023_adult_rows']:,} train rows): trains in {sc['ny_train_sec']:.1f}s ({sc['ny_train_peak_mb']:.0f} MB peak RAM); scores {sc['ny_daily_rows']:,} daily stays in {sc['ny_daily_e2e_ms']:.1f} ms.", 9.3, True, NAVY),
            ("• Leaves ample headroom inside WP2's 06:30–07:00 AM batch window even with 10x EHR text/SNF feature growth.", 9.2, False, SLATE),
        ],
        accent=BLUE,
    )
    s8.add_footer("Source: 2023 Finger Lakes Subgroup Audit (94,132 stays) & NY Statewide Histogram Benchmark (1.47M stays)")
    s8.finish()

    # =========================================================================
    # SLIDE 9: SCENARIO UNCERTAINTY & SENSITIVITY MATRIX
    # =========================================================================
    s9 = deck.new_slide(9, bg_color=CREAM_BG, notes=notes.get(9, ""))
    s9.add_header(
        "Financial Uncertainty & Assumption Sensitivity",
        "Operational Bed Backfill Swings Total Value From -$2.31M to +$25.95M",
        "Bootstrap 95% CIs stay strictly on statistical metrics (AUC/Recall) — scenario analysis captures operational uncertainty.",
    )
    s9.add_rect(0.55, 1.38, 12.23, 0.68, fill=AMBER_BG, border=AMBER, border_w=0.9, rounded=True)
    s9.add_text(
        0.72,
        1.44,
        11.90,
        0.56,
        [
            (
                "Why we removed bootstrap 95% CIs from dollar estimates: sampling noise over 94,132 test stays is tiny (+/-0.005 AUC), whereas real-world bed backfill (0% to 75%) and days saved (0.5d to 1.5d) drive nearly a $28M swing across scenarios.",
                9.7,
                True,
                NAVY,
            )
        ],
        valign="m",
    )

    sc_defs = [
        ("Cash-Only (0% refill)", "1.0d saved · 0% backfill · p* = 53.3%"),
        ("Conservative (0.5d, 25%)", "0.5d saved · 25% backfill · p* = 41.5%"),
        ("Base (1.0d, 50%)", "1.0d saved · 50% backfill · p* = 12.9%"),
        ("Optimistic (1.5d, 75%)", "1.5d saved · 75% backfill · p* = 6.2%"),
    ]
    def fmt_m(val: float) -> str:
        return f"+${val/1e6:.2f}M" if val >= 0 else f"-${abs(val)/1e6:.2f}M"

    s9_rows = [["Economic Scenario", "Assumptions & Break-Even", "Random 30% Tot", "LB Lift vs Rand", "LB Total Net", "UB Lift vs Rand", "UB Total Net"]]
    for sk, desc in sc_defs:
        s9_rows.append([
            sk,
            desc,
            fmt_m(r30["net"][sk]),
            fmt_m(lb[f"test_lift_net_{sk}"]),
            fmt_m(lb[f"test_net_{sk}"]),
            fmt_m(ub[f"test_lift_net_{sk}"]),
            fmt_m(ub[f"test_net_{sk}"]),
        ])
    fills_9 = [[None] * 7 for _ in range(5)]
    fills_9[1] = [TERRA_LT] * 7
    fills_9[3] = [GREEN_BG] * 7
    s9.add_table(
        0.55,
        2.20,
        [2.20, 3.05, 1.45, 1.38, 1.38, 1.38, 1.39],
        [0.44, 0.44, 0.44, 0.44, 0.44],
        s9_rows,
        font_size=8.9,
        cell_fills=fills_9,
        alignments=["l", "l", "r", "r", "r", "r", "r"],
    )

    s9.add_card(
        0.55,
        4.66,
        5.98,
        2.14,
        "Model Lift Remains Positive Even When Cash-Only Loses",
        [
            ("• If saved beds stay empty (0% backfill), fixed hospital overhead stays constant and the program spends more on screening than it recovers in variable supply savings (-$1.96M to -$2.31M total net).", 9.4, False, SLATE),
            ("• Even in Cash-Only, predictive targeting cuts losses by +$0.75M to +$1.10M vs. random 30% (-$3.07M), proving selection quality is positive across every scenario.", 9.4, True, NAVY),
        ],
        accent=TERRA,
    )
    s9.add_card(
        6.80,
        4.66,
        5.98,
        2.14,
        "Decision Implication for Finance & Hospital COO",
        [
            ("• Statistical precision does not validate operational backfill: a 95% statistical CI around $9.62M would hide the real risk (0% vs. 50% backfill).", 9.4, False, SLATE),
            ("• That is why measuring true ED boarding reduction / bed backfill rate is a primary KPI of our 90-day 4-hub pilot before full deployment.", 9.4, True, GREEN),
        ],
        accent=BLUE,
    )
    s9.add_footer("Source: 2023 Finger Lakes KPI Cohort (94,132 stays) across WP1's 4 Operational Sensitivity Scenarios")
    s9.finish()

    # =========================================================================
    # SLIDE 10: RECOMMENDATION (IMPROVE) & 90-DAY PILOT ROADMAP
    # =========================================================================
    s10 = deck.new_slide(10, bg_color=CREAM_BG, notes=notes.get(10, ""))
    s10.add_header(
        "CRISP-DM · Final Decision & Execution Roadmap",
        "Recommendation: IMPROVE via a 90-Day 4-Hospital Rochester Hub Pilot",
        "Targeting 76.2% of regional stays and 89.3% of excess days to close the Day-1 feature gap and verify backfill.",
    )
    s10.add_image(0.55, 1.40, 6.00, 5.40, FIG_DIR / "chart6_uncertainty_and_roadmap.png")

    s10.add_card(
        6.72,
        1.40,
        6.06,
        1.52,
        "Gate Decision: IMPROVE (Not Full Region-Wide Deploy)",
        [
            ("• WP1 H1 goal (>=65% recall @ 30%) is NOT MET (38.8%–42.8% KPI; 38.3%–42.3% live).", 9.3, True, TERRA),
            ("• Upgrading requires replacing discharge-coded DRG/Severity proxies with live Day-1 clinical & social feeds before all-11-site rollout.", 9.2, False, SLATE),
        ],
        accent=TERRA,
    )
    s10.add_card(
        6.72,
        3.06,
        6.06,
        1.62,
        "4 Rochester Hubs Scope (Strong, RGH, Highland, Unity)",
        [
            (f"• Covers {p4['stays_share']*100:.1f}% of regional volume ({p4['eval_upper_30']['n']:,} stays) and {p4['excess_share']*100:.1f}% of excess days ({p4['eval_upper_30']['total_excess_days']:,.0f} days).", 9.2, False, SLATE),
            (f"• Pilot Base economics: Random +${p4['random_30_net_base']/1e6:.2f}M/yr | Lower Bound +${p4['lift_base_lower']/1e6:.2f}M lift ({p4['eval_lower_30']['recall_at_30']*100:.1f}% rec) | Upper Bound +${p4['lift_base_upper']/1e6:.2f}M lift ({p4['eval_upper_30']['recall_at_30']*100:.1f}% rec).", 9.2, True, NAVY),
        ],
        accent=BLUE,
    )
    s10.add_card(
        6.72,
        4.82,
        6.06,
        1.98,
        "90-Day Pilot Execution & Go / No-Go Criteria",
        [
            ("• Days 1–45 (Data & Retrain): connect live ED triage text, lives_alone_flag, prior_nursing_home_flag, and open_snf_beds_nearby into FCT_DAY1_WORKLIST.", 9.2, False, SLATE),
            ("• Days 46–90 (Shadow & A/B Trial): run 07:00 AM <=30% worklist; log social-work action times and audit true LOS reduction & bed backfill on FCT_COMPLETED_STAY.", 9.2, False, SLATE),
            ("• Promote to all 11 hospitals ONLY if pilot Day-1 recall improves meaningfully toward H1 and empirical backfill confirms net positive ROI.", 9.2, True, GREEN),
        ],
        accent=GREEN,
    )
    s10.add_footer("Source: 4 Rochester Hubs 2023 Test Slice & WP2/WP3 Implementation Plan")
    s10.finish()

    deck.close()
    print(f"Saved PPTX: {OUT_PPTX}")
    print(f"Saved PDF:  {OUT_PDF}")


if __name__ == "__main__":
    build_deck()
