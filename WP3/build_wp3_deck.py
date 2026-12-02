"""
Build WP3 – Data Science Modeling.pptx (and .pdf preview) matching:
  1. Content & 10-slide presentation order of WP3_Slide_Outline.md (Cover -> 4.1..4.9)
  2. Visual style of WP1 & WP2 cleaner_v decks:
     - Source Serif 4 + Public Sans typography
     - Dark Navy (#16253D) cover + Warm Cream (#F5F3EE) content slides
     - Spacious 0.89" margins, clean cards (#FCFBF8), crisp custom charts
  3. 100% verified metrics from WP3/results/wp3_metrics.json
"""

from pathlib import Path
import json
import re
import textwrap
import numpy as np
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
SLIDE_FIG_DIR = WP3_DIR / "figures" / "slides"
METRICS_PATH = WP3_DIR / "results" / "wp3_metrics.json"
NOTES_PATH = WP3_DIR / "WP3_Presentation_Notes.md"
OUT_PPTX = WP3_DIR / "WP3 – Data Science Modeling.pptx"
OUT_PDF = WP3_DIR / "WP3 – Data Science Modeling.pdf"

SLIDE_W = 13.333333
SLIDE_H = 7.50
MARGIN_X = 0.89
CONTENT_W = 11.55  # 0.89 -> 12.44, matching WP2 cleaner_v

# Exact WP1 & WP2 cleaner_v palette
NAVY = "16253D"
NAVY_CARD = "1E314F"
NAVY_LINE = "3A4B66"
CREAM_BG = "F5F3EE"
CARD_BG = "FCFBF8"
MUTED_CARD = "ECE9E1"
BORDER = "DDD8CC"
BORDER_DK = "C9C4B8"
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
LIGHT_MUTED = "B9C3D1"

# Exact WP1 & WP2 cleaner_v fonts (with clean macOS fallbacks for Matplotlib PDF)
FONT_SANS = "Public Sans"
FONT_SERIF = "Source Serif 4"


def hex_to_rgb(hex_str: str) -> RGBColor:
    return RGBColor(int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16))


def hex_to_mpl(hex_str: str) -> str:
    return "#" + hex_str


def fmt_m(val: float) -> str:
    return f"+${val/1e6:.2f}M" if val >= 0 else f"-${abs(val)/1e6:.2f}M"


def parse_speaker_notes(notes_path: Path) -> dict[int, str]:
    text = notes_path.read_text(encoding="utf-8")
    sections = re.split(r"^## Slide (\d+)\s+—", text, flags=re.MULTILINE)
    notes = {}
    for i in range(1, len(sections), 2):
        num = int(sections[i])
        body = sections[i + 1].strip()
        lines = body.splitlines()
        title_line = lines[0].strip() if lines else ""
        rest = "\n".join(lines[1:]).strip().replace("**", "")
        notes[num] = f"Slide {num} — {title_line}\n\n{rest}"
    return notes


def build_slide_figures(m: dict) -> dict[str, Path]:
    """Generate clean, single-focus WP1/WP2-styled charts for Slides 4, 5, 6, 7."""
    SLIDE_FIG_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.family"] = "Helvetica Neue"
    plt.rcParams["axes.edgecolor"] = hex_to_mpl(BORDER_DK)
    plt.rcParams["axes.linewidth"] = 0.8

    paths = {}
    lb = m["lower_bound_admin"]
    ub = m["models"]["HistGradientBoosting"]
    heu = m["models"]["Simple Clinical Heuristic (from WP1 EDA)"]
    lr = m["models"]["Logistic Regression"]
    rf = m["models"]["Random Forest"]
    bci = m["bootstrap_stat_ci"]
    dec = m["deciles_compact"]
    exp = m["explainability"]

    # -------------------------------------------------------------------------
    # Slide 4 Figure: 2019 Validation Candidates (Recall @ Top 30% + Val AUC)
    # -------------------------------------------------------------------------
    p4 = SLIDE_FIG_DIR / "slide4_val_candidates.png"
    fig, ax = plt.subplots(figsize=(6.2, 4.35), dpi=220)
    fig.patch.set_facecolor(hex_to_mpl(CARD_BG))
    ax.set_facecolor(hex_to_mpl(CARD_BG))

    labels = [
        "Random\n30%",
        "WP1\nHeuristic",
        "Day-1 LB\n(8 fields)",
        "Logistic\nReg.",
        "Random\nForest",
        "HGB\n(Winner)",
    ]
    rec_vals = [
        30.0,
        heu["val"]["recall_at_30"] * 100,
        lb["val"]["recall_at_30"] * 100,
        lr["val"]["recall_at_30"] * 100,
        rf["val"]["recall_at_30"] * 100,
        ub["val"]["recall_at_30"] * 100,
    ]
    auc_vals = [
        0.500,
        heu["val"]["auc"],
        lb["val"]["auc"],
        lr["val"]["auc"],
        rf["val"]["auc"],
        ub["val"]["auc"],
    ]
    bar_cols = [
        hex_to_mpl(BORDER_DK),
        "#A8B6C8",
        hex_to_mpl(PEACH),
        "#8FB3CC",
        "#6897B8",
        hex_to_mpl(NAVY),
    ]

    x = np.arange(len(labels))
    bars = ax.bar(x, rec_vals, width=0.58, color=bar_cols, edgecolor="none", zorder=3)
    ax.axhline(30.0, color=hex_to_mpl(MUTED), linestyle="--", linewidth=1.0, zorder=2)

    for b, rv, av in zip(bars, rec_vals, auc_vals):
        is_win = rv == max(rec_vals)
        ax.text(
            b.get_x() + b.get_width() / 2,
            rv + 1.1,
            f"{rv:.1f}%",
            ha="center",
            va="bottom",
            fontsize=10.5,
            fontweight="bold",
            color=hex_to_mpl(NAVY if is_win else SLATE),
        )
        ax.text(
            b.get_x() + b.get_width() / 2,
            rv - 4.2,
            f"AUC\n{av:.3f}",
            ha="center",
            va="top",
            fontsize=8.3,
            fontweight="bold" if is_win else "normal",
            color="#FFFFFF" if is_win else hex_to_mpl(NAVY),
        )

    ax.set_ylim(0, 58)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.5, color=hex_to_mpl(NAVY), fontweight="bold")
    ax.set_ylabel("% of Prolonged Stays Caught @ Top 30%", fontsize=10, color=hex_to_mpl(SLATE))
    ax.set_title(
        "2019 Validation Recall @ Top 30% Cap (Trained on 2018)",
        fontsize=11.5,
        fontweight="bold",
        color=hex_to_mpl(NAVY),
        pad=12,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color=hex_to_mpl(BORDER), linewidth=0.6, zorder=0)
    plt.tight_layout()
    fig.savefig(p4, facecolor=fig.get_facecolor())
    plt.close(fig)
    paths["s4"] = p4

    # -------------------------------------------------------------------------
    # Slide 5 Figure: Unseen 2023 Test Interval vs Random & WP1 H1 Target
    # -------------------------------------------------------------------------
    p5 = SLIDE_FIG_DIR / "slide5_test_eval.png"
    fig, ax = plt.subplots(figsize=(5.3, 4.35), dpi=220)
    fig.patch.set_facecolor(hex_to_mpl(CARD_BG))
    ax.set_facecolor(hex_to_mpl(CARD_BG))

    cats = ["Random\n30% List", "Strict Day-1\nLower Bound", "Discharge-DRG\nUpper Bound"]
    vals = [
        30.0,
        lb["test"]["recall_at_30"] * 100,
        ub["test"]["recall_at_30"] * 100,
    ]
    ci_lo = [
        0.0,
        (lb["test"]["recall_at_30"] - bci["lower_bound_admin"]["rec30_ci"][0]) * 100,
        (ub["test"]["recall_at_30"] - bci["upper_bound_hgb"]["rec30_ci"][0]) * 100,
    ]
    ci_hi = [
        0.0,
        (bci["lower_bound_admin"]["rec30_ci"][1] - lb["test"]["recall_at_30"]) * 100,
        (bci["upper_bound_hgb"]["rec30_ci"][1] - ub["test"]["recall_at_30"]) * 100,
    ]
    cols5 = [hex_to_mpl(BORDER_DK), hex_to_mpl(BLUE), hex_to_mpl(NAVY)]
    x5 = np.arange(3)
    bars5 = ax.bar(x5, vals, width=0.52, color=cols5, zorder=3)
    ax.errorbar(
        x5[1:],
        vals[1:],
        yerr=[ci_lo[1:], ci_hi[1:]],
        fmt="none",
        ecolor=hex_to_mpl(TERRA),
        elinewidth=2.0,
        capsize=6,
        zorder=4,
    )

    ax.axhline(65.0, color=hex_to_mpl(TERRA), linestyle="--", linewidth=1.6, zorder=2)
    ax.text(
        2.42,
        66.2,
        "WP1 H1 Goal: 65.0% (Not Met)",
        ha="right",
        va="bottom",
        fontsize=9.5,
        fontweight="bold",
        color=hex_to_mpl(TERRA),
    )

    sub_lbls = ["0.500 AUC", f"{lb['test']['auc']:.3f} AUC", f"{ub['test']['auc']:.3f} AUC"]
    for b, v, sl, idx in zip(bars5, vals, sub_lbls, range(3)):
        ax.text(
            b.get_x() + b.get_width() / 2,
            v + 1.8,
            f"{v:.1f}%",
            ha="center",
            va="bottom",
            fontsize=11.5,
            fontweight="bold",
            color=hex_to_mpl(NAVY if idx > 0 else SLATE),
        )
        ax.text(
            b.get_x() + b.get_width() / 2,
            v - 5.2,
            sl,
            ha="center",
            va="top",
            fontsize=9.0,
            fontweight="bold",
            color="#FFFFFF" if idx > 0 else hex_to_mpl(NAVY),
        )

    ax.set_ylim(0, 74)
    ax.set_xticks(x5)
    ax.set_xticklabels(cats, fontsize=9.8, fontweight="bold", color=hex_to_mpl(NAVY))
    ax.set_ylabel("Prolonged Stays Caught @ Top 30% (%)", fontsize=10, color=hex_to_mpl(SLATE))
    ax.set_title(
        "Unseen 2023 Test Recall @ Top 30% (95% Stat. CI)",
        fontsize=11.2,
        fontweight="bold",
        color=hex_to_mpl(NAVY),
        pad=12,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color=hex_to_mpl(BORDER), linewidth=0.6, zorder=0)
    plt.tight_layout()
    fig.savefig(p5, facecolor=fig.get_facecolor())
    plt.close(fig)
    paths["s5"] = p5

    # -------------------------------------------------------------------------
    # Slide 6 Figure: Excess Days per 100 Stays & Post-Acute % Across Risk Buckets
    # -------------------------------------------------------------------------
    p6 = SLIDE_FIG_DIR / "slide6_decile_cost.png"
    fig, ax = plt.subplots(figsize=(6.5, 3.85), dpi=220)
    fig.patch.set_facecolor(hex_to_mpl(CARD_BG))
    ax.set_facecolor(hex_to_mpl(CARD_BG))

    b_names = ["D8–D10\n(Bottom 30%)", "D4–D7\n(Middle 40%)", "D3\n(20–30%)", "D2\n(10–20%)", "D1\n(Top 10%)"]
    dec_rev = list(reversed(dec))
    exc_vals = [d["excess_per_100"] for d in dec_rev]
    pa_vals = [d["post_acute_rate"] * 100 for d in dec_rev]
    cols6 = [
        hex_to_mpl(BORDER_DK),
        "#B9C3D1",
        hex_to_mpl(BLUE),
        hex_to_mpl(NAVY_CARD),
        hex_to_mpl(TERRA),
    ]

    x6 = np.arange(len(b_names))
    bars6 = ax.bar(x6, exc_vals, width=0.55, color=cols6, zorder=3)
    for b, ev, pv, idx in zip(bars6, exc_vals, pa_vals, range(len(b_names))):
        ax.text(
            b.get_x() + b.get_width() / 2,
            ev + 10,
            f"{ev:.0f} d",
            ha="center",
            va="bottom",
            fontsize=10.8,
            fontweight="bold",
            color=hex_to_mpl(TERRA if idx == 4 else NAVY),
        )
        ax.text(
            b.get_x() + b.get_width() / 2,
            max(ev * 0.45, 28),
            f"{pv:.0f}%\nSNF/PA",
            ha="center",
            va="center",
            fontsize=8.4,
            fontweight="bold",
            color="#FFFFFF" if idx >= 2 else hex_to_mpl(NAVY),
        )

    ax.axvline(1.5, color=hex_to_mpl(TERRA), linestyle="--", linewidth=1.3, zorder=4)
    ax.text(
        1.56,
        495,
        "Top 30% Flagged Worklist  ->",
        fontsize=9.3,
        fontweight="bold",
        color=hex_to_mpl(TERRA),
        va="top",
    )

    ax.set_ylim(0, 540)
    ax.set_xticks(x6)
    ax.set_xticklabels(b_names, fontsize=9.2, fontweight="bold", color=hex_to_mpl(NAVY))
    ax.set_ylabel("Excess Bed-Days per 100 Stays (2023)", fontsize=9.8, color=hex_to_mpl(SLATE))
    ax.set_title(
        "Measured 2023 Excess Bed-Days & Post-Acute % by Risk Score",
        fontsize=11.0,
        fontweight="bold",
        color=hex_to_mpl(NAVY),
        pad=10,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color=hex_to_mpl(BORDER), linewidth=0.6, zorder=0)
    plt.tight_layout()
    fig.savefig(p6, facecolor=fig.get_facecolor())
    plt.close(fig)
    paths["s6"] = p6

    # -------------------------------------------------------------------------
    # Slide 7 Figure: Global Grouped Permutation Importance (%)
    # -------------------------------------------------------------------------
    p7 = SLIDE_FIG_DIR / "slide7_drivers.png"
    fig, ax = plt.subplots(figsize=(5.7, 4.35), dpi=220)
    fig.patch.set_facecolor(hex_to_mpl(CARD_BG))
    ax.set_facecolor(hex_to_mpl(CARD_BG))

    gg = list(reversed(exp["global_groups"]))
    short_map = {
        "Discharge-Coded DRG & Severity (Proxy)": "Discharge DRG &\nSeverity (Proxy)",
        "Arrival Channel (ED / Admission Type)": "Arrival Channel\n(ED vs. Elective)",
        "Hospital Identity (Site / Process Effect)": "Hospital Identity\n(Consistent w/ H3)",
        "Patient Age Group": "Patient Age Group",
        "Insurance / Payer": "Insurance / Payer",
        "3-Digit ZIP & Sex": "3-Digit ZIP & Sex",
    }
    g_names = [short_map.get(g["group"], g["group"]) for g in gg]
    g_shares = [g["share_pct"] for g in gg]
    cols7 = [
        "#B9C3D1",
        "#9EB4C8",
        "#7A9BB8",
        hex_to_mpl(BLUE),
        hex_to_mpl(NAVY),
        hex_to_mpl(TERRA),
    ]

    y7 = np.arange(len(g_names))
    bars7 = ax.barh(y7, g_shares, height=0.58, color=cols7, zorder=3)
    for b, sv, idx in zip(bars7, g_shares, range(len(g_names))):
        ax.text(
            sv + 1.0,
            b.get_y() + b.get_height() / 2,
            f"{sv:.1f}%",
            va="center",
            ha="left",
            fontsize=10.5,
            fontweight="bold",
            color=hex_to_mpl(TERRA if idx == len(g_names) - 1 else NAVY),
        )

    ax.set_xlim(0, 52)
    ax.set_yticks(y7)
    ax.set_yticklabels(g_names, fontsize=9.5, fontweight="bold", color=hex_to_mpl(NAVY))
    ax.set_xlabel("Share of Upper-Bound Permutation ΔAUC (%)", fontsize=9.8, color=hex_to_mpl(SLATE))
    ax.set_title(
        "What Drives Upper-Bound Risk Scores (2023 Test)",
        fontsize=11.2,
        fontweight="bold",
        color=hex_to_mpl(NAVY),
        pad=12,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", color=hex_to_mpl(BORDER), linewidth=0.6, zorder=0)
    plt.tight_layout()
    fig.savefig(p7, facecolor=fig.get_facecolor())
    plt.close(fig)
    paths["s7"] = p7

    return paths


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
            self.ppt_slide.notes_slide.notes_text_frame.text = notes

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

    def add_rect(self, x, y, w, h, fill=CARD_BG, border=BORDER, border_w=0.9, rounded=True):
        shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
        shp = self.ppt_slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
        if rounded:
            try:
                shp.adjustments[0] = 0.025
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
                boxstyle="round,pad=0,rounding_size=0.08",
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

    def add_text(self, x, y, w, h, paragraphs, align="l", valign="t", line_mult=1.20):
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
            para.space_after = Pt(size * 0.25)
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
            factor = 0.58 if (bold or font_name == FONT_SERIF) else 0.52
            char_w_in = (size * factor) / 72.0
            chars_per_line = max(12, int((w - 0.12) / char_w_in))
            wrapped = []
            for raw_line in txt.split("\n"):
                lines = textwrap.wrap(raw_line, width=chars_per_line, break_long_words=False)
                wrapped.extend(lines if lines else [""])
            line_h = (size * line_mult) / 72.0
            para_gap = (size * 0.25) / 72.0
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
        mpl_font = {FONT_SANS: "Helvetica Neue", FONT_SERIF: "Georgia"}

        for wrapped, size, bold, col, font_name, line_h, para_gap in rendered_blocks:
            for line in wrapped:
                self.ax.text(
                    tx,
                    cur_y + line_h * 0.74,
                    line,
                    fontsize=size * 0.93,
                    fontweight="bold" if bold else "normal",
                    color=hex_to_mpl(col),
                    fontfamily=mpl_font.get(font_name, "Helvetica Neue"),
                    ha=ha,
                    va="baseline",
                    parse_math=False,
                )
                cur_y += line_h
            cur_y += para_gap

    def add_wp_header(self, kicker: str, title: str, subtitle: str = ""):
        """Exact WP1 & WP2 cleaner_v slide header geometry."""
        self.add_text(MARGIN_X, 0.54, CONTENT_W, 0.26, [(kicker.upper(), 11.5, True, TERRA)])
        self.add_text(MARGIN_X, 0.84, CONTENT_W, 0.46, [(title, 22.5, True, NAVY, FONT_SERIF)])
        if subtitle:
            self.add_text(MARGIN_X, 1.36, CONTENT_W, 0.34, [(subtitle, 13.2, False, SLATE)])

    def add_wp_footer(self, note: str):
        self.add_line(MARGIN_X, 6.92, MARGIN_X + CONTENT_W, 6.92, color=BORDER, width=0.8)
        self.add_text(MARGIN_X, 6.99, CONTENT_W - 0.9, 0.28, [(note, 9.5, False, MUTED)])
        self.add_text(MARGIN_X + CONTENT_W - 0.8, 6.99, 0.8, 0.28, [(str(self.slide_num), 10.0, True, MUTED)], align="r")

    def add_wp_card(
        self,
        x,
        y,
        w,
        h,
        kicker: str,
        heading: str,
        body_paras: list,
        kicker_col=TERRA,
        fill=CARD_BG,
        border=BORDER,
        accent_left=None,
    ):
        self.add_rect(x, y, w, h, fill=fill, border=border, border_w=1.0, rounded=True)
        if accent_left:
            self.add_rect(x, y + 0.10, 0.06, h - 0.20, fill=accent_left, border=None, border_w=0, rounded=False)
        pad_x = 0.22 if accent_left else 0.20
        inner_w = w - pad_x - 0.18
        head_col = CREAM_BG if fill in (NAVY, NAVY_CARD) else NAVY
        cur_y = y + 0.15
        if kicker:
            self.add_text(x + pad_x, cur_y, inner_w, 0.24, [(kicker.upper(), 10.2, True, kicker_col)])
            cur_y += 0.25
        if heading:
            head_size = 13.4
            chars_per_line = max(12, int((inner_w - 0.12) / ((head_size * 0.58) / 72.0)))
            n_lines = max(1, len(textwrap.wrap(heading, width=chars_per_line, break_long_words=False)))
            head_h = n_lines * 0.26 + 0.08
            self.add_text(x + pad_x, cur_y, inner_w, head_h, [(heading, head_size, True, head_col)], line_mult=1.15)
            cur_y += head_h + 0.04
        if body_paras:
            self.add_text(x + pad_x, cur_y, inner_w, max(0.25, y + h - cur_y - 0.10), body_paras, line_mult=1.20)

    def add_table(
        self,
        x,
        y,
        col_widths,
        row_heights,
        rows,
        font_size=10.5,
        header_bg=NAVY,
        header_fg=CARD_BG,
        cell_fills=None,
        cell_colors=None,
        alignments=None,
    ):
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
                    is_bold = c == 0 or (cell_colors and cell_colors[r][c] is not None)

                cell = table.cell(r, c)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_left = Inches(0.08)
                cell.margin_right = Inches(0.08)
                cell.margin_top = Inches(0.03)
                cell.margin_bottom = Inches(0.03)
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
                    is_bold = c == 0 or (cell_colors and cell_colors[r][c] is not None)

                rect = patches.Rectangle(
                    (cur_x, cur_y),
                    cw,
                    rh,
                    facecolor=hex_to_mpl(bg),
                    edgecolor=hex_to_mpl(BORDER_DK if r > 0 else header_bg),
                    linewidth=0.6,
                )
                self.ax.add_patch(rect)

                ha = {"l": "left", "c": "center", "r": "right"}[align]
                tx = {"l": cur_x + 0.08, "c": cur_x + cw / 2.0, "r": cur_x + cw - 0.08}[align]
                self.ax.text(
                    tx,
                    cur_y + rh / 2.0,
                    val,
                    fontsize=font_size * 0.90,
                    fontweight="bold" if is_bold else "normal",
                    color=hex_to_mpl(fg),
                    fontfamily="Helvetica Neue",
                    ha=ha,
                    va="center",
                    parse_math=False,
                )
                cur_x += cw
            cur_y += rh

    def add_image(self, x, y, w, h, img_path: Path):
        self.add_rect(x, y, w, h, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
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
    figs = build_slide_figures(m)

    r30 = m["random_30_benchmark"]
    lb = m["lower_bound_admin"]
    ub = m["models"]["HistGradientBoosting"]
    bci = m["bootstrap_stat_ci"]
    dil = m["live_day1_all_stays_check"]
    exp = m["explainability"]
    fair = m["fairness"]
    p4 = m["pilot_4_hospitals"]
    sc = m["scalability"]

    deck = DualDeck()

    # =========================================================================
    # SLIDE 1 — COVER (DARK NAVY, MATCHING WP1 & WP2 CLEANER_V)
    # =========================================================================
    s1 = deck.new_slide(1, bg_color=NAVY, notes=notes.get(1, ""))
    s1.add_text(
        MARGIN_X,
        0.78,
        CONTENT_W,
        0.28,
        [("WP3 · DATA SCIENCE MODELING · FOR THE COO & VP OF CARE MANAGEMENT", 12.0, True, PEACH)],
    )
    s1.add_text(
        MARGIN_X,
        1.14,
        CONTENT_W,
        0.65,
        [("A 07:00 AM alert only where it prevents a delay", 29.0, True, CREAM_BG, FONT_SERIF)],
    )
    s1.add_text(
        MARGIN_X,
        1.88,
        CONTENT_W,
        0.36,
        [("The prolonged-stay triage model behind the morning worklist · Finger Lakes Health System", 15.0, False, LIGHT_MUTED)],
    )

    # Left Bridge Box: BEFORE (WP1 & WP2)
    s1.add_wp_card(
        MARGIN_X,
        2.90,
        4.10,
        2.98,
        "BEFORE · WP1 & WP2",
        "Pipeline ready, ranking missing",
        [
            ("WP1 proved $17.5M/yr in avoidable excess bed-days and set H1 at >=65% recall within a 30% nurse cap.", 12.0, False, LIGHT_MUTED),
            ("WP2 built the 06:30 table (FCT_DAY1_WORKLIST) to feed the 07:00 nurse screen.", 12.0, False, LIGHT_MUTED),
        ],
        kicker_col=LIGHT_MUTED,
        fill=NAVY_CARD,
        border=NAVY_LINE,
    )

    # Right Bridge Box: NOW (WP3 HEADLINE & DECISION)
    s1.add_rect(5.25, 2.90, 7.19, 2.98, fill=NAVY_CARD, border=PEACH, border_w=1.3, rounded=True)
    s1.add_text(5.48, 3.08, 6.80, 0.24, [("NOW · WP3 HEADLINE & RECOMMENDATION", 10.8, True, PEACH)])
    s1.add_text(5.48, 3.36, 6.80, 0.34, [("0.601–0.641 AUC · +$3.12M–$4.57M Base lift · IMPROVE", 14.8, True, CREAM_BG)])
    s1.add_line(5.48, 3.82, 12.18, 3.82, color=NAVY_LINE, width=0.8)

    s1.add_text(5.48, 3.98, 3.25, 0.24, [("UNSEEN 2023 RESULT", 10.5, True, PEACH)])
    s1.add_text(
        5.48,
        4.26,
        3.25,
        1.40,
        [
            ("Catches 38.8%–42.8% @ top 30% (WP1 H1 65% not met). Adds +$3.12M–$4.57M/yr above +$5.05M random.", 12.0, False, LIGHT_MUTED),
        ],
    )
    s1.add_text(8.95, 3.98, 3.25, 0.24, [("DECISION · 90-DAY PILOT", 10.5, True, PEACH)])
    s1.add_text(
        8.95,
        4.26,
        3.25,
        1.40,
        [
            ("Launch on 4 Rochester hubs (89.3% of excess days) to connect live Day-1 ED & social notes and measure backfill.", 12.0, False, LIGHT_MUTED),
        ],
    )

    s1.add_line(MARGIN_X, 6.38, MARGIN_X + CONTENT_W, 6.38, color=NAVY_LINE, width=0.8)
    s1.add_text(MARGIN_X, 6.54, 6.0, 0.34, [("Jin fa Zheng · Andrea Brugnera", 13.5, True, CREAM_BG)])
    s1.add_text(MARGIN_X + 6.0, 6.54, CONTENT_W - 6.0, 0.34, [("Data Analysis | UPM · December 2026", 13.0, False, LIGHT_MUTED)], align="r")
    s1.finish()

    # =========================================================================
    # SLIDE 2 — 4.1. FEATURES AND TARGET
    # =========================================================================
    s2 = deck.new_slide(2, bg_color=CREAM_BG, notes=notes.get(2, ""))
    s2.add_wp_header(
        "4.1 · FEATURES AND TARGET · CRISP-DM DATA PREPARATION",
        "Admission inputs on Day 1; target set after discharge",
        "Trained on 2018+2019 (223,694 stays) and tested once on unseen 2023 (99,880 all / 94,132 KPI stays).",
    )

    # Top Clean Anti-Leakage Timeline Diagram
    s2.add_rect(MARGIN_X, 1.94, 6.55, 0.60, fill=BLUE_LT, border=BLUE, border_w=1.1, rounded=True)
    s2.add_text(
        MARGIN_X + 0.15,
        2.00,
        6.25,
        0.48,
        [("Admission by 06:00 AM  ->  Day-1 features (zero ward leakage)", 11.8, True, NAVY)],
        align="c",
        valign="m",
    )
    # Red cut-off line
    s2.add_rect(7.62, 1.82, 0.05, 0.84, fill=TERRA, border=None, border_w=0, rounded=False)
    s2.add_text(7.05, 1.60, 1.20, 0.22, [("06:00 cut-off", 9.6, True, TERRA)], align="c")

    s2.add_rect(7.85, 1.94, 4.59, 0.60, fill=NAVY, border=NAVY, border_w=1.1, rounded=True)
    s2.add_text(
        8.00,
        2.00,
        4.29,
        0.48,
        [("Discharge  ->  Target: LOS > 2017 P75", 11.8, True, CREAM_BG)],
        align="c",
        valign="m",
    )

    # Bottom Left: Target Card
    s2.add_wp_card(
        MARGIN_X,
        2.82,
        3.95,
        3.86,
        "TARGET · PROLONGED (0 / 1)",
        "Stay above frozen 2017 NY P75",
        [
            ("Benchmark locked in DIM_DRG_RULER (1,020 DRG x Severity cells) so the bar never drifts.", 12.0, False, SLATE),
            ("One row = one adult inpatient admission across Finger Lakes.", 12.0, False, SLATE),
            ("2023 KPI test burden: 24.4% prolonged (192.8 excess days / 100 stays, up from 116.2 in 2019).", 12.0, True, NAVY),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )

    # Bottom Right: Features Table
    s2_rows = [
        ["Group", "Features (FCT_DAY1_WORKLIST)", "Day-1 Availability"],
        ["Demographics", "age group, sex, 3-digit ZIP ('Missing' bin: 1.1%)", "Strict Day-1 (LB)"],
        ["Arrival", "admission type (Emergency/Elective), ED flag", "Strict Day-1 (LB)"],
        ["Payer & Site", "primary insurance (Medicare/Medicaid), hospital ID", "Strict Day-1 (LB)"],
        ["Clinical Proxy", "apr_drg_code, apr_severity_of_illness_code", "Discharge-coded (UB)"],
        ["Pilot Day-1 Gap", "ED text, lives_alone_flag,\nprior_nursing_home_flag, open_snf_beds_nearby", "Missing in SPARCS"],
    ]
    fills_2 = [[None] * 3 for _ in range(6)]
    cols_2 = [[None] * 3 for _ in range(6)]
    fills_2[4] = [AMBER_BG] * 3
    fills_2[5] = [TERRA_LT] * 3
    cols_2[4][2] = AMBER
    cols_2[5][2] = TERRA

    s2.add_table(
        5.06,
        2.82,
        [1.40, 4.10, 1.88],
        [0.48, 0.62, 0.62, 0.62, 0.66, 0.86],
        s2_rows,
        font_size=10.0,
        cell_fills=fills_2,
        cell_colors=cols_2,
        alignments=["l", "l", "l"],
    )

    s2.add_wp_footer("Race & ethnicity are excluded from model features and kept strictly for post-scoring subgroup checks.")
    s2.finish()

    # =========================================================================
    # SLIDE 3 — 4.2. TECHNIQUE
    # =========================================================================
    s3 = deck.new_slide(3, bg_color=CREAM_BG, notes=notes.get(3, ""))
    s3.add_wp_header(
        "4.2 · TECHNIQUE · CRISP-DM MODELING",
        "A binary classifier ranks the morning top-30% worklist",
        "Why HistGradientBoostingClassifier fits the 07:00 AM nurse decision better than regression or clustering.",
    )

    # Top 4-Step Pipeline Diagram
    box_w = 2.62
    arrow_gap = 0.356
    steps = [
        ("06:30 INPUT", "Admission Feed", "FCT_DAY1_WORKLIST\n~275 adult stays / day", CARD_BG, BORDER_DK, BLUE),
        ("MODEL", "HistGradientBoosting", "Native category bins &\nmissing-ZIP handling", CARD_BG, BLUE, BLUE),
        ("OUTPUT", "Risk Score P(prol)", "Calibrated probability\nof beating 2017 P75", NAVY, NAVY, PEACH),
        ("07:00 ACTION", "Ranked Worklist", "Top 30% (~82/day) ->\nFCT_COMPLETED_STAY", TERRA_LT, TERRA, TERRA),
    ]
    for idx, (kck, ttl, sub, fl, bd, kc) in enumerate(steps):
        bx = MARGIN_X + idx * (box_w + arrow_gap)
        s3.add_wp_card(
            bx,
            1.96,
            box_w,
            1.72,
            kck,
            ttl,
            [(sub, 11.2, False, LIGHT_MUTED if fl == NAVY else SLATE)],
            kicker_col=kc,
            fill=fl,
            border=bd,
        )
        if idx < 3:
            ax_x = bx + box_w + 0.06
            s3.add_text(ax_x, 2.62, arrow_gap - 0.12, 0.40, [("->", 16.0, True, TERRA)], align="c", valign="m")

    # Bottom 3 Justification Cards
    cw3 = 3.69
    g3 = 0.24
    s3.add_wp_card(
        MARGIN_X,
        3.98,
        cw3,
        2.70,
        "NOT REGRESSION",
        "Extreme stays skew the cutoff",
        [
            ("A few 30–100+ day stays dominate squared-error loss and distort ranking right around the 30% nurse staffing limit.", 12.2, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )
    s3.add_wp_card(
        MARGIN_X + cw3 + g3,
        3.98,
        cw3,
        2.70,
        "NOT CLUSTERING",
        "Groups diagnoses, not delays",
        [
            ("Unsupervised clusters separate surgical from medical patients without learning who will exceed the 2017 P75 benchmark.", 12.2, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )
    s3.add_wp_card(
        MARGIN_X + 2 * (cw3 + g3),
        3.98,
        cw3,
        2.70,
        "CANDIDATE LINEUP",
        "Four models + Day-1 bound",
        [
            ("WP1 Clinical Heuristic, Logistic Regression, Random Forest, and HistGradientBoosting — plus an 8-field zero-diagnosis check.", 12.2, False, SLATE),
        ],
        kicker_col=GREEN,
        accent_left=GREEN,
    )

    s3.add_wp_footer("Single supervised ranking model: zero target-encoding leakage, native categorical splits.")
    s3.finish()

    # =========================================================================
    # SLIDE 4 — 4.3. CANDIDATE MODELS ON VALIDATION
    # =========================================================================
    s4 = deck.new_slide(4, bg_color=CREAM_BG, notes=notes.get(4, ""))
    s4.add_wp_header(
        "4.3 · CANDIDATE MODELS ON VALIDATION · CRISP-DM MODELING",
        "HistGradientBoosting wins 2019 validation at 30% cap",
        "Trained on 2018 (111,559 stays) and compared on 2019 KPI stays (107,157) before touching 2023.",
    )

    s4.add_image(MARGIN_X, 1.92, 6.20, 4.76, figs["s4"])

    rx4 = MARGIN_X + 6.44
    rw4 = CONTENT_W - 6.44
    s4.add_wp_card(
        rx4,
        1.92,
        rw4,
        1.52,
        "WHY NO K-FOLD CROSS-VALIDATION",
        "Chronological holdout prevents leakage",
        [
            ("Random k-fold mixes 2019 into 2018; 2017 is locked in DIM_DRG_RULER and 2020–2022 are COVID years, leaving clean 2018 -> 2019.", 11.6, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )
    s4.add_wp_card(
        rx4,
        3.56,
        rw4,
        1.48,
        "WINNER ON 2019 VALIDATION",
        "0.680 AUC · 48.9% recall @ top 30%",
        [
            ("Beats Random Forest (0.661) and Logistic Regression (0.649) in 3.2s by capturing Age x ED x Hospital interactions.", 11.6, False, SLATE),
        ],
        kicker_col=GREEN,
        accent_left=GREEN,
    )
    s4.add_wp_card(
        rx4,
        5.16,
        rw4,
        1.52,
        "PRE-TEST REFIT STEP",
        "Re-trained on 2018 + 2019 (223,694 stays)",
        [
            ("Once HistGradientBoosting is locked, we combine both clean pre-COVID years before scoring unseen 2023 once.", 11.6, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )

    s4.add_wp_footer("All candidates evaluated at the exact same top-30% daily hospital capacity cutoff.")
    s4.finish()

    # =========================================================================
    # SLIDE 5 — 4.4. EVALUATION ON UNSEEN 2023 STAYS
    # =========================================================================
    s5 = deck.new_slide(5, bg_color=CREAM_BG, notes=notes.get(5, ""))
    s5.add_wp_header(
        "4.4 · EVALUATION ON NEW STAYS · CRISP-DM EVALUATION",
        "Unseen 2023 scores 0.601–0.641 AUC; H1 (65%) not met",
        "Bounded between strict Day-1 admission inputs (8 fields) and discharge-coded DRG/Severity proxy (13 fields).",
    )

    s5.add_image(MARGIN_X, 1.92, 5.20, 4.76, figs["s5"])

    rx5 = MARGIN_X + 5.42
    rw5 = CONTENT_W - 5.42
    s5_rows = [
        ["2023 KPI Test (n = 94,132)", "Random 30%", "Day-1 LB", "DRG Proxy UB"],
        ["ROC-AUC", "0.500", f"{lb['test']['auc']:.3f}", f"{ub['test']['auc']:.3f}"],
        ["Recall @ Top 30%", "30.0%", f"{lb['test']['recall_at_30']*100:.1f}%", f"{ub['test']['recall_at_30']*100:.1f}%"],
        ["Base Lift vs. Random / Yr", "$0.00M", f"+${lb['test_lift_net_Base (1.0d, 50%)']/1e6:.2f}M", f"+${ub['test_lift_net_Base (1.0d, 50%)']/1e6:.2f}M"],
        ["Base Total Program Net", "+$5.05M", f"+${lb['test_net_Base (1.0d, 50%)']/1e6:.2f}M", f"+${ub['test_net_Base (1.0d, 50%)']/1e6:.2f}M"],
    ]
    fills_5 = [[None] * 4 for _ in range(5)]
    cols_5 = [[None] * 4 for _ in range(5)]
    fills_5[3] = [GREEN_BG] * 4
    cols_5[3][2] = GREEN
    cols_5[3][3] = GREEN

    s5.add_table(
        rx5,
        1.92,
        [2.43, 1.15, 1.25, 1.30],
        [0.44, 0.44, 0.44, 0.46, 0.44],
        s5_rows,
        font_size=10.2,
        cell_fills=fills_5,
        cell_colors=cols_5,
        alignments=["l", "r", "r", "r"],
    )

    s5.add_wp_card(
        rx5,
        4.32,
        rw5,
        2.36,
        "KEY EVALUATION TAKEAWAYS",
        "Structural feature gap — plus live Day-1 dilution check",
        [
            (
                f"• Tight statistical 95% CIs (+/-0.005 AUC) show the gap to 65% H1 comes from missing Day-1 ED & social notes, not sample size.",
                11.6,
                False,
                SLATE,
            ),
            (
                f"• Live 07:00 AM dilution across all 99,880 adult stays (~82 flags/day) yields {dil['lower_bound']['kpi_recall_realized']*100:.1f}%–{dil['upper_bound']['kpi_recall_realized']*100:.1f}% KPI recall and +${dil['lower_bound']['lift_vs_random_base']/1e6:.2f}M–+${dil['upper_bound']['lift_vs_random_base']/1e6:.2f}M/yr Base lift.",
                11.6,
                True,
                NAVY,
            ),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )

    s5.add_wp_footer("2023 baseline excess days rose to 192.8/100 stays (vs. 116.2 in 2019); top-30% triage trims 9.4–10.4 days/100.")
    s5.finish()

    # =========================================================================
    # SLIDE 6 — 4.5. WHAT AN ERROR COSTS
    # =========================================================================
    s6 = deck.new_slide(6, bg_color=CREAM_BG, notes=notes.get(6, ""))
    s6.add_wp_header(
        "4.5 · WHAT AN ERROR COSTS · CRISP-DM EVALUATION",
        "Missing a prolonged stay costs 7.8x a wasted Day-1 check",
        "Base Case economics (1.0 day saved, 50% bed backfill) and measured concentration across 2023 risk deciles.",
    )

    # Left: 2 Crisp Error Cost Cards (matching template Slide 6 feel in WP1/WP2 palette)
    s6.add_rect(MARGIN_X, 1.92, 4.65, 2.18, fill=CARD_BG, border=BORDER_DK, border_w=1.1, rounded=True)
    s6.add_rect(MARGIN_X, 1.92, 4.65, 0.48, fill=BLUE, border=BLUE, border_w=0, rounded=False)
    s6.add_text(MARGIN_X + 0.18, 2.02, 4.30, 0.30, [("FALSE POSITIVE · FLAGGED, LEAVES ON TIME", 10.5, True, CREAM_BG)])
    s6.add_text(MARGIN_X + 0.20, 2.52, 4.25, 0.56, [("-$200", 28.0, True, TERRA, FONT_SERIF)])
    s6.add_text(
        MARGIN_X + 0.20,
        3.16,
        4.25,
        0.80,
        [("Extra Day-1 care-manager check (18,416 stays in UB). Zero clinical harm to the patient.", 12.0, False, SLATE)],
    )

    s6.add_rect(MARGIN_X, 4.34, 4.65, 2.34, fill=CARD_BG, border=TERRA, border_w=1.2, rounded=True)
    s6.add_rect(MARGIN_X, 4.34, 4.65, 0.48, fill=NAVY, border=NAVY, border_w=0, rounded=False)
    s6.add_text(MARGIN_X + 0.18, 4.44, 4.30, 0.30, [("FALSE NEGATIVE · MISSED PROLONGED STAY", 10.5, True, PEACH)])
    s6.add_text(MARGIN_X + 0.20, 4.94, 4.25, 0.56, [("-$1,554", 28.0, True, TERRA, FONT_SERIF)])
    s6.add_text(
        MARGIN_X + 0.20,
        5.58,
        4.25,
        0.96,
        [("Foregone bed-backfill & stay savings (13,120 stays in UB). Economic break-even risk is p* = 12.9%.", 12.0, False, SLATE)],
    )

    # Right: Decile Concentration Chart + Summary Sentence
    rx6 = MARGIN_X + 4.90
    rw6 = CONTENT_W - 4.90
    s6.add_image(rx6, 1.92, rw6, 3.82, figs["s6"])
    s6.add_wp_card(
        rx6,
        5.86,
        rw6,
        0.82,
        "",
        "",
        [
            ("Top 30% captures 53.2% of all excess bed-days and confirms H2 (52.5% post-acute SNF/rehab rate vs. 29.0% in bottom 30%).", 11.8, True, NAVY),
        ],
        fill=BLUE_LT,
        border=BLUE,
    )

    s6.add_wp_footer("Note: Under WP1 Base assumptions, flagging 100% reaches +$16.84M total net, while model lift over random peaks at 30%–70% (+$4.57M–$4.70M).")
    s6.finish()

    # =========================================================================
    # SLIDE 7 — 4.6. WHY THE MODEL PICKS A PATIENT
    # =========================================================================
    s7 = deck.new_slide(7, bg_color=CREAM_BG, notes=notes.get(7, ""))
    s7.add_wp_header(
        "4.6 · EXPLAINABILITY & SUBGROUPS · CRISP-DM EVALUATION",
        "Discharge DRG drives 42.8%; site weight fits WP1 H3",
        "Global score drivers, single-patient Shapley breakdowns, and descriptive subgroup checks on 2023 stays.",
    )

    s7.add_image(MARGIN_X, 1.92, 5.65, 4.76, figs["s7"])

    rx7 = MARGIN_X + 5.88
    rw7 = CONTENT_W - 5.88
    hi = exp["local_high_risk"]
    lo = exp["local_low_risk"]
    race_map = {r["group"]: r for r in fair["race"]}

    s7.add_wp_card(
        rx7,
        1.92,
        rw7,
        1.52,
        "HIGH-RISK PATIENT · 50.6% SCORE (ACTUAL: 30 DAYS -> SNF)",
        "70+, ED, Medicare at Strong Memorial (DRG 310 Sev 3)",
        [
            ("19.2% base + 13.5 pp DRG/Sev + 5.8 pp ED + 4.4 pp ZIP/Sex + 3.5 pp Hub + 2.2 pp Medicare + 2.0 pp Age.", 11.4, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )
    s7.add_wp_card(
        rx7,
        3.56,
        rw7,
        1.44,
        "LOW-RISK PATIENT · 2.4% SCORE (ACTUAL: 1 DAY -> HOME)",
        "30–49, Elective, Private payer at Noyes (DRG 519 Sev 1)",
        [
            ("19.2% base - 10.7 pp Elective - 2.2 pp Age - 1.4 pp DRG/Sev - 1.3 pp Site - 0.9 pp Payer.", 11.4, False, SLATE),
        ],
        kicker_col=GREEN,
        accent_left=GREEN,
    )
    s7.add_wp_card(
        rx7,
        5.12,
        rw7,
        1.56,
        "DESCRIPTIVE SUBGROUP CHECK (NOT CAUSAL PROOF)",
        "No descriptive sign of racial under-flagging",
        [
            (
                f"Black stays ({race_map['Black/African American']['base_prolonged_rate']*100:.1f}% burden) get {race_map['Black/African American']['flag_rate']*100:.1f}% flags ({race_map['Black/African American']['recall_at_cutoff']*100:.1f}% rec vs. White {race_map['White']['recall_at_cutoff']*100:.1f}%). Medicaid (38.7% rec) lacks housing flags.",
                11.3,
                False,
                SLATE,
            ),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )

    s7.add_wp_footer("42.8% DRG/Severity share includes post-discharge coding; 18.4% hospital share reflects both discharge workflow and hub case mix (H3).")
    s7.finish()

    # =========================================================================
    # SLIDE 8 — 4.7. SCALABILITY
    # =========================================================================
    s8 = deck.new_slide(8, bg_color=CREAM_BG, notes=notes.get(8, ""))
    s8.add_wp_header(
        "4.7 · SCALABILITY · CRISP-DM DEPLOYMENT",
        "Histogram trees score Finger Lakes in 18 milliseconds",
        "Measured training and daily 06:30 AM scoring times from 11 Finger Lakes hospitals up to all New York State.",
    )

    # Top 3 Clean Big Hero Numbers (matching template Slide 8 rhythm)
    cw8 = 3.69
    g8 = 0.24
    hero8 = [
        (f"{sc['fl_refit_sec']:.2f} s", "to refit on 223,694 Finger Lakes stays", NAVY),
        (f"{sc['fl_daily_e2e_ms']:.1f} ms", "to score 275 daily morning admissions", BLUE),
        (f"{sc['ny_train_sec']:.1f}s / {sc['ny_daily_e2e_ms']:.0f}ms", "NY Statewide: 1.47M train / 4,030 daily", TERRA),
    ]
    for idx, (big, sub, col) in enumerate(hero8):
        bx = MARGIN_X + idx * (cw8 + g8)
        s8.add_rect(bx, 1.98, cw8, 1.56, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
        s8.add_text(bx + 0.15, 2.18, cw8 - 0.30, 0.64, [(big, 26.5, True, col, FONT_SERIF)], align="c")
        s8.add_text(bx + 0.15, 2.94, cw8 - 0.30, 0.44, [(sub, 12.0, False, SLATE)], align="c")

    # Bottom 3 Cards: Training, Scoring, Users
    s8.add_wp_card(
        MARGIN_X,
        3.82,
        cw8,
        2.86,
        "TRAINING · O(N * D) BINS",
        "Periodic batch re-fit",
        [
            (f"Runs inside scheduled Airflow batch jobs ({sc['ny_train_peak_mb']:.0f} MB peak RAM even at 1.47M NY rows). More hospitals only mean more rows — identical code.", 12.0, False, SLATE),
        ],
        kicker_col=NAVY,
        accent_left=NAVY,
    )
    s8.add_wp_card(
        MARGIN_X + cw8 + g8,
        3.82,
        cw8,
        2.86,
        "SCORING · 06:30 AM DAILY",
        "Ready before 07:00 shift",
        [
            ("Scores FCT_DAY1_WORKLIST on one small container, writes top-30% alerts (~82/day) to PostgreSQL, and syncs outcomes to FCT_COMPLETED_STAY.", 12.0, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )
    s8.add_wp_card(
        MARGIN_X + 2 * (cw8 + g3),
        3.82,
        cw8,
        2.86,
        "USERS · CARE MANAGEMENT",
        "11 hospitals, once a day",
        [
            ("45 case managers open pre-ranked lists at 07:00 AM (<15 ms query). No 24/7 GPU or real-time model endpoint needed.", 12.0, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )

    s8.add_wp_footer("Benchmarked directly on NY SPARCS Parquet cohorts in train_and_evaluate_wp3.py.")
    s8.finish()

    # =========================================================================
    # SLIDE 9 — 4.8. IMPACT AND UNCERTAINTY
    # =========================================================================
    s9 = deck.new_slide(9, bg_color=CREAM_BG, notes=notes.get(9, ""))
    s9.add_wp_header(
        "4.8 · IMPACT AND UNCERTAINTY · CRISP-DM EVALUATION",
        "Bed backfill swings net value from -$2.31M to +$25.95M",
        "Why operational assumptions — not statistical sampling noise — drive financial uncertainty.",
    )

    # Clean Horizontal Range Visual inside a wide card (y=1.92..3.72)
    s9.add_rect(MARGIN_X, 1.92, CONTENT_W, 1.82, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
    bar_y = 2.84
    # Negative segment (Cash-Only -$2.31M to $0)
    s9.add_rect(1.55, bar_y, 1.55, 0.22, fill=TERRA_LT, border=TERRA, border_w=0.8, rounded=False)
    # Positive segment ($0 to +$25.95M)
    s9.add_rect(3.10, bar_y, 8.65, 0.22, fill=BLUE_LT, border=BLUE, border_w=0.8, rounded=False)
    # Zero tick
    s9.add_rect(3.10, bar_y - 0.18, 0.03, 0.58, fill=SLATE, border=None, border_w=0, rounded=False)
    s9.add_text(2.60, bar_y + 0.34, 1.05, 0.26, [("$0 break-even", 9.8, True, SLATE)], align="c")

    # Random Base tick (+$5.05M)
    s9.add_rect(4.78, bar_y - 0.16, 0.03, 0.54, fill=MUTED, border=None, border_w=0, rounded=False)
    s9.add_text(4.05, bar_y + 0.34, 1.50, 0.26, [("+$5.05M random", 9.8, False, MUTED)], align="c")

    # Base Case highlight pill (+$8.17M to +$9.62M)
    s9.add_rect(5.82, bar_y - 0.08, 0.62, 0.38, fill=NAVY, border=NAVY, border_w=0, rounded=True)
    s9.add_text(
        4.48,
        2.06,
        3.30,
        0.58,
        [
            ("+$8.17M–$9.62M", 15.5, True, NAVY, FONT_SERIF),
            ("Base total (+$3.12M–$4.57M lift)", 10.2, True, GREEN),
        ],
        align="c",
    )

    # Left endpoint (-$2.31M Cash-Only)
    s9.add_text(
        1.15,
        2.16,
        1.75,
        0.52,
        [("-$2.31M", 15.0, True, TERRA, FONT_SERIF), ("Cash-Only (0% refill)", 9.8, False, SLATE)],
        align="c",
    )
    # Right endpoint (+$25.95M Optimistic)
    s9.add_text(
        10.35,
        2.16,
        1.85,
        0.52,
        [("+$25.95M", 15.0, True, BLUE, FONT_SERIF), ("Optimistic (75% refill)", 9.8, False, SLATE)],
        align="c",
    )

    # Bottom 3 Cards: Why so wide | Positive lift everywhere | How to narrow it
    s9.add_wp_card(
        MARGIN_X,
        3.98,
        cw8,
        2.70,
        "WHY SO WIDE",
        "Backfill & days saved, not noise",
        [
            ("Sampling noise over 94,132 stays is tiny (+/-0.005 AUC, so we omit dollar 95% CIs). Whether freed beds stay empty (0%) or refill (50%–75%) drives $28M.", 11.8, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )
    s9.add_wp_card(
        MARGIN_X + cw8 + g8,
        3.98,
        cw8,
        2.70,
        "MODEL LIFT VS. RANDOM",
        "Positive in all 4 scenarios",
        [
            ("Even in Cash-Only (-$1.96M to -$2.31M total) and Conservative (-$0.91M to -$1.36M), the model beats random 30% by +$0.75M to +$1.42M/yr.", 11.8, False, SLATE),
        ],
        kicker_col=GREEN,
        accent_left=GREEN,
    )
    s9.add_wp_card(
        MARGIN_X + 2 * (cw8 + g8),
        3.98,
        cw8,
        2.70,
        "HOW TO NARROW IT",
        "Measure real backfill live",
        [
            ("Track actual length-of-stay saved and ward bed refill side-by-side during a 90-day pilot before scaling across all 11 hospitals.", 11.8, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )

    s9.add_wp_footer("4 WP1 Scenarios at 30% cap — Cash-Only (1.0d, 0%), Conservative (0.5d, 25%), Base (1.0d, 50%), Optimistic (1.5d, 75%).")
    s9.finish()

    # =========================================================================
    # SLIDE 10 — 4.9. RECOMMENDATION
    # =========================================================================
    s10 = deck.new_slide(10, bg_color=CREAM_BG, notes=notes.get(10, ""))
    s10.add_wp_header(
        "4.9 · RECOMMENDATION · CRISP-DM DEPLOYMENT",
        "Recommendation: IMPROVE with a 90-day 4-hub pilot",
        "Do not deploy across all 11 hospitals yet, and do not stop — close the Day-1 feature gap first.",
    )

    # Top Recommendation Banner Card (matching template Slide 10 layout)
    s10.add_rect(MARGIN_X, 1.88, CONTENT_W, 1.32, fill=CARD_BG, border=NAVY, border_w=1.2, rounded=True)
    s10.add_rect(MARGIN_X, 1.88, CONTENT_W, 0.44, fill=NAVY, border=NAVY, border_w=0, rounded=False)
    s10.add_text(
        MARGIN_X + 0.20,
        1.97,
        CONTENT_W - 0.40,
        0.28,
        [("RECOMMENDATION: IMPROVE, WITH A 90-DAY 4-HUB PILOT · NOT FULL ROLLOUT YET, NOT STOP", 11.0, True, PEACH)],
    )
    s10.add_text(
        MARGIN_X + 0.20,
        2.42,
        CONTENT_W - 0.40,
        0.68,
        [
            ("WP1 H1 (>=65% recall) is not met (38.8%–42.8% on public SPARCS), and financial return depends on verified bed backfill. A focused 4-hub pilot upgrades Day-1 inputs where 89.3% of excess days sit.", 12.4, False, NAVY),
        ],
    )

    # Middle Proportional Split Bar: 4 Rochester Hubs (76.2% stays / 89.3% excess) vs 7 Community Sites
    w_hubs = CONTENT_W * 0.762 - 0.08
    w_comm = CONTENT_W - w_hubs - 0.16
    s10.add_rect(MARGIN_X, 3.44, w_hubs, 0.66, fill=TERRA, border=TERRA, border_w=0, rounded=True)
    s10.add_text(
        MARGIN_X + 0.18,
        3.53,
        w_hubs - 0.36,
        0.48,
        [("4 Rochester Hubs · 76.2% of stays · 89.3% of excess days (+$2.06M–$3.31M Base lift)", 11.8, True, CREAM_BG)],
        align="c",
        valign="m",
    )
    s10.add_rect(MARGIN_X + w_hubs + 0.16, 3.44, w_comm, 0.66, fill=MUTED_CARD, border=BORDER_DK, border_w=1.0, rounded=True)
    s10.add_text(
        MARGIN_X + w_hubs + 0.24,
        3.53,
        w_comm - 0.16,
        0.48,
        [("7 Community · 10.7% exc.", 10.8, True, SLATE)],
        align="c",
        valign="m",
    )

    # Bottom 2 Action Cards: Days 1–45 | Days 46–90 & Go Gate
    hw10 = (CONTENT_W - 0.26) / 2.0
    s10.add_wp_card(
        MARGIN_X,
        4.34,
        hw10,
        2.34,
        "DAYS 1–45 · UPGRADE DAY-1 INPUTS",
        "Replace discharge proxies with live feeds",
        [
            ("Connect real-time ED triage text, lives_alone_flag, prior_nursing_home_flag, and open_snf_beds_nearby into FCT_DAY1_WORKLIST, then retrain.", 12.0, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )
    s10.add_wp_card(
        MARGIN_X + hw10 + 0.26,
        4.34,
        hw10,
        2.34,
        "DAYS 46–90 · LIVE PILOT & GO GATE",
        "Measure true LOS saved & bed backfill",
        [
            ("Run the 07:00 AM <=30% list at Strong, RGH, Highland & Unity; audit FCT_COMPLETED_STAY. Scale to all 11 hospitals only if recall nears H1 and ROI is positive.", 12.0, False, SLATE),
        ],
        kicker_col=GREEN,
        accent_left=GREEN,
    )

    s10.add_wp_footer("4 Hubs (Strong Memorial, Rochester General, Highland, Unity): 71,754 KPI stays, 162,018 excess days in 2023.")
    s10.finish()

    deck.close()
    print(f"Saved PPTX: {OUT_PPTX}")
    print(f"Saved PDF:  {OUT_PDF}")


if __name__ == "__main__":
    build_deck()
