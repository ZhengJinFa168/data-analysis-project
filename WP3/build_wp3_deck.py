"""
Build WP3 – Data Science Modeling.pptx (and .pdf preview) with:
  - Simple, natural university-student English (zero code/SQL jargon or unexplained acronyms)
  - Inline **bold** highlights in both PPTX and PDF (exact Matplotlib glyph-width layout)
  - Larger, comfortable body font sizes (13.8–15pt) filling cards cleanly
  - Exact WP1 & WP2 cleaner_v visual style (Source Serif 4 + Public Sans, Navy & Cream)
  - 10-slide presentation order (Cover -> 4.1..4.9) synchronized with WP3/results/wp3_metrics.json
"""

from pathlib import Path
import json
import re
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
CONTENT_W = 11.55  # 0.89 -> 12.44, matching WP1 & WP2 cleaner_v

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

FONT_SANS = "Public Sans"
FONT_SERIF = "Source Serif 4"


def hex_to_rgb(hex_str: str) -> RGBColor:
    return RGBColor(int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16))


def hex_to_mpl(hex_str: str) -> str:
    return "#" + hex_str


def parse_bold_runs(text: str, base_bold: bool) -> list[tuple[str, bool]]:
    """Parse 'plain **bold** plain' into [(segment, is_bold), ...]."""
    parts = re.split(r"(\*\*.*?\*\*)", text)
    out = []
    for p in parts:
        if not p:
            continue
        if p.startswith("**") and p.endswith("**") and len(p) > 4:
            out.append((p[2:-2], True))
        else:
            out.append((p, base_bold))
    return out if out else [("", base_bold)]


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
    """Generate super-clear, acronym-free charts for Slides 4, 5, 6, 7."""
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
    dec = m["deciles_compact"]
    exp = m["explainability"]

    # -------------------------------------------------------------------------
    # Slide 4 Figure: 2019 Validation Comparison (Plain Names, No Acronyms)
    # -------------------------------------------------------------------------
    p4 = SLIDE_FIG_DIR / "slide4_val_candidates.png"
    fig, ax = plt.subplots(figsize=(6.2, 4.55), dpi=220)
    fig.patch.set_facecolor(hex_to_mpl(CARD_BG))
    ax.set_facecolor(hex_to_mpl(CARD_BG))

    labels = [
        "Random\n(30%)",
        "Simple Rule\n(from WP1)",
        "Day-1 Only\n(8 features)",
        "Logistic\nRegression",
        "Random\nForest",
        "Gradient\nBoosting",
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
        0.50,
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
    bars = ax.bar(x, rec_vals, width=0.56, color=bar_cols, edgecolor="none", zorder=3)
    ax.axhline(30.0, color=hex_to_mpl(MUTED), linestyle="--", linewidth=1.0, zorder=2)

    for b, rv, av in zip(bars, rec_vals, auc_vals):
        is_win = rv == max(rec_vals)
        ax.text(
            b.get_x() + b.get_width() / 2,
            rv + 1.2,
            f"{rv:.1f}%",
            ha="center",
            va="bottom",
            fontsize=11.0,
            fontweight="bold",
            color=hex_to_mpl(NAVY if is_win else SLATE),
        )
        ax.text(
            b.get_x() + b.get_width() / 2,
            rv - 4.5,
            f"AUC\n{av:.2f}",
            ha="center",
            va="top",
            fontsize=8.8,
            fontweight="bold" if is_win else "normal",
            color="#FFFFFF" if is_win else hex_to_mpl(NAVY),
        )

    ax.set_ylim(0, 58)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.6, color=hex_to_mpl(NAVY), fontweight="bold")
    ax.set_ylabel("% of Prolonged Stays Caught", fontsize=10.5, color=hex_to_mpl(SLATE))
    ax.set_title(
        "Prolonged Stays Caught in Top 30% (2019 Validation)",
        fontsize=11.8,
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
    # Slide 5 Figure: Unseen 2023 Test Interval vs Random & 65% Goal
    # -------------------------------------------------------------------------
    p5 = SLIDE_FIG_DIR / "slide5_test_eval.png"
    fig, ax = plt.subplots(figsize=(5.2, 4.55), dpi=220)
    fig.patch.set_facecolor(hex_to_mpl(CARD_BG))
    ax.set_facecolor(hex_to_mpl(CARD_BG))

    cats = ["Random\n30% List", "Day-1 Only\n(Lower Bound)", "With Diagnosis\n(Upper Bound)"]
    vals = [
        30.0,
        lb["test"]["recall_at_30"] * 100,
        ub["test"]["recall_at_30"] * 100,
    ]
    cols5 = [hex_to_mpl(BORDER_DK), hex_to_mpl(BLUE), hex_to_mpl(NAVY)]
    x5 = np.arange(3)
    bars5 = ax.bar(x5, vals, width=0.50, color=cols5, zorder=3)

    ax.axhline(65.0, color=hex_to_mpl(TERRA), linestyle="--", linewidth=1.8, zorder=2)
    ax.text(
        2.42,
        66.5,
        "WP1 Goal: 65% (Not Met)",
        ha="right",
        va="bottom",
        fontsize=10.2,
        fontweight="bold",
        color=hex_to_mpl(TERRA),
    )

    sub_lbls = ["AUC 0.50", f"AUC {lb['test']['auc']:.2f}", f"AUC {ub['test']['auc']:.2f}"]
    for b, v, sl, idx in zip(bars5, vals, sub_lbls, range(3)):
        ax.text(
            b.get_x() + b.get_width() / 2,
            v + 1.5,
            f"{v:.0f}%",
            ha="center",
            va="bottom",
            fontsize=13.0,
            fontweight="bold",
            color=hex_to_mpl(NAVY if idx > 0 else SLATE),
        )
        ax.text(
            b.get_x() + b.get_width() / 2,
            v - 5.5,
            sl,
            ha="center",
            va="top",
            fontsize=9.6,
            fontweight="bold",
            color="#FFFFFF" if idx > 0 else hex_to_mpl(NAVY),
        )

    ax.set_ylim(0, 75)
    ax.set_xticks(x5)
    ax.set_xticklabels(cats, fontsize=10.0, fontweight="bold", color=hex_to_mpl(NAVY))
    ax.set_ylabel("% of Prolonged Stays Caught", fontsize=10.5, color=hex_to_mpl(SLATE))
    ax.set_title(
        "Unseen 2023 Test: Share of Prolonged Stays Caught",
        fontsize=11.5,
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
    # Slide 6 Figure: Plain-English Excess Bed-Days by Predicted Risk Group
    # -------------------------------------------------------------------------
    p6 = SLIDE_FIG_DIR / "slide6_decile_cost.png"
    fig, ax = plt.subplots(figsize=(6.6, 3.82), dpi=220)
    fig.patch.set_facecolor(hex_to_mpl(CARD_BG))
    ax.set_facecolor(hex_to_mpl(CARD_BG))

    b_names = [
        "Lowest 30%\nrisk",
        "Middle 40%\nrisk",
        "Top 20–30%\n(Flagged)",
        "Top 10–20%\n(Flagged)",
        "Top 10%\nhighest risk",
    ]
    dec_rev = list(reversed(dec))
    exc_vals = [d["excess_per_100"] for d in dec_rev]
    cols6 = [
        hex_to_mpl(BORDER_DK),
        "#C5CDD8",
        hex_to_mpl(BLUE),
        hex_to_mpl(NAVY_CARD),
        hex_to_mpl(TERRA),
    ]

    # Soft highlight behind the 3 flagged groups (Top 30%)
    ax.axvspan(1.52, 4.48, color=hex_to_mpl(TERRA_LT), alpha=0.55, zorder=1)
    ax.axvline(1.52, color=hex_to_mpl(TERRA), linestyle="--", linewidth=1.4, zorder=2)
    ax.text(
        1.64,
        552,
        "Flagged for 07:00 AM Nurse Review (Top 30%)",
        ha="left",
        va="top",
        fontsize=9.8,
        fontweight="bold",
        color=hex_to_mpl(TERRA),
        zorder=4,
    )

    x6 = np.arange(len(b_names))
    bars6 = ax.bar(x6, exc_vals, width=0.52, color=cols6, zorder=3)
    for b, ev, idx in zip(bars6, exc_vals, range(len(b_names))):
        ax.text(
            b.get_x() + b.get_width() / 2,
            ev + 10,
            f"{ev:.0f} days",
            ha="center",
            va="bottom",
            fontsize=10.8,
            fontweight="bold",
            color=hex_to_mpl(TERRA if idx == 4 else NAVY),
        )

    ax.set_ylim(0, 585)
    ax.set_xticks(x6)
    ax.set_xticklabels(b_names, fontsize=9.5, fontweight="bold", color=hex_to_mpl(NAVY))
    ax.set_ylabel("Excess Bed-Days per 100 Patients", fontsize=10.0, color=hex_to_mpl(SLATE))
    ax.set_title(
        "Actual Excess Bed-Days Across Predicted Risk Groups",
        fontsize=11.5,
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
    # Slide 7 Figure: Plain-English Feature Importance (%)
    # -------------------------------------------------------------------------
    p7 = SLIDE_FIG_DIR / "slide7_drivers.png"
    fig, ax = plt.subplots(figsize=(5.7, 4.55), dpi=220)
    fig.patch.set_facecolor(hex_to_mpl(CARD_BG))
    ax.set_facecolor(hex_to_mpl(CARD_BG))

    gg = list(reversed(exp["global_groups"]))
    plain_map = {
        "Discharge-Coded DRG & Severity (Proxy)": "Diagnosis & severity\n(coded at discharge)",
        "Arrival Channel (ED / Admission Type)": "How patient arrives\n(Emergency vs. planned)",
        "Hospital Identity (Site / Process Effect)": "Which hospital\nadmits the patient",
        "Patient Age Group": "Patient age",
        "Insurance / Payer": "Health insurance",
        "3-Digit ZIP & Sex": "Home area (ZIP) & sex",
    }
    g_names = [plain_map.get(g["group"], g["group"]) for g in gg]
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
    bars7 = ax.barh(y7, g_shares, height=0.56, color=cols7, zorder=3)
    for b, sv, idx in zip(bars7, g_shares, range(len(g_names))):
        ax.text(
            sv + 1.0,
            b.get_y() + b.get_height() / 2,
            f"{sv:.0f}%",
            va="center",
            ha="left",
            fontsize=11.2,
            fontweight="bold",
            color=hex_to_mpl(TERRA if idx == len(g_names) - 1 else NAVY),
        )

    ax.set_xlim(0, 52)
    ax.set_yticks(y7)
    ax.set_yticklabels(g_names, fontsize=9.8, fontweight="bold", color=hex_to_mpl(NAVY))
    ax.set_xlabel("Share of Model Importance (%)", fontsize=10.2, color=hex_to_mpl(SLATE))
    ax.set_title(
        "What Weighs Most in the Risk Score",
        fontsize=11.8,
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
        self.fig.canvas.draw()
        self._renderer = self.fig.canvas.get_renderer()

    def finish(self):
        self.deck.pdf.savefig(self.fig, facecolor=self.fig.get_facecolor())
        plt.close(self.fig)

    def _measure_text_in(self, s: str, mpl_size: float, is_bold: bool, mpl_family: str) -> float:
        if not s:
            return 0.0
        # Pad with 'I' anchors so Matplotlib never strips leading/trailing spaces
        t1 = self.ax.text(
            0,
            0,
            f"I{s}I",
            fontsize=mpl_size,
            fontweight="bold" if is_bold else "normal",
            fontfamily=mpl_family,
            parse_math=False,
        )
        t0 = self.ax.text(
            0,
            0,
            "II",
            fontsize=mpl_size,
            fontweight="bold" if is_bold else "normal",
            fontfamily=mpl_family,
            parse_math=False,
        )
        w1 = t1.get_window_extent(renderer=self._renderer).width
        w0 = t0.get_window_extent(renderer=self._renderer).width
        t1.remove()
        t0.remove()
        return max(0.0, (w1 - w0) / self.fig.dpi)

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

    def add_text(self, x, y, w, h, paragraphs, align="l", valign="t", line_mult=1.24):
        """
        Render paragraphs with inline **bold** markup cleanly in both PPTX and PDF.
        Each item in paragraphs is (text, font_pt, base_bold, color_hex[, font_name]).
        """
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
            para.space_after = Pt(size * 0.30)
            for seg_txt, seg_bold in parse_bold_runs(txt, bold):
                run = para.add_run()
                run.text = seg_txt
                run.font.name = font_name
                run.font.size = Pt(size)
                run.font.bold = seg_bold
                run.font.color.rgb = hex_to_rgb(col)

        # Matplotlib PDF rendering with exact word measurement and inline bold runs
        mpl_font_map = {FONT_SANS: "Helvetica Neue", FONT_SERIF: "Georgia"}
        max_w = max(0.30, w - 0.08)
        rendered_paras = []

        for p in paragraphs:
            txt, size, bold, col = p[:4]
            font_name = p[4] if len(p) > 4 else FONT_SANS
            mpl_family = mpl_font_map.get(font_name, "Helvetica Neue")
            mpl_size = size * 0.92
            line_h = (size * line_mult) / 72.0
            para_gap = (size * 0.30) / 72.0

            para_lines = []
            for raw_line in txt.split("\n"):
                runs = parse_bold_runs(raw_line, bold)
                tokens = []
                for seg_txt, seg_bold in runs:
                    # Keep spaces attached as separate tokens so word wrap works cleanly
                    parts = re.findall(r"\S+|\s+", seg_txt)
                    for tok in parts:
                        tokens.append((tok, seg_bold))

                if not tokens:
                    para_lines.append([])
                    continue

                cur_line = []
                cur_w = 0.0
                for tok, tok_b in tokens:
                    if tok.isspace() and not cur_line:
                        continue
                    tw = self._measure_text_in(tok, mpl_size, tok_b, mpl_family)
                    if cur_line and (not tok.isspace()) and (cur_w + tw > max_w):
                        # Trim trailing space on wrapped line
                        while cur_line and cur_line[-1][0].isspace():
                            cur_w -= cur_line[-1][2]
                            cur_line.pop()
                        para_lines.append(cur_line)
                        cur_line = [(tok, tok_b, tw)]
                        cur_w = tw
                    else:
                        cur_line.append((tok, tok_b, tw))
                        cur_w += tw
                while cur_line and cur_line[-1][0].isspace():
                    cur_line.pop()
                para_lines.append(cur_line)

            rendered_paras.append((para_lines, mpl_size, col, mpl_family, line_h, para_gap))

        total_h = sum(len(pl[0]) * pl[4] + pl[5] for pl in rendered_paras)
        if rendered_paras:
            total_h -= rendered_paras[-1][5]

        if valign == "m":
            cur_y = y + max(0.02, (h - total_h) / 2.0)
        elif valign == "b":
            cur_y = y + max(0.02, h - total_h - 0.02)
        else:
            cur_y = y + 0.02

        for para_lines, mpl_size, col, mpl_family, line_h, para_gap in rendered_paras:
            for line_tokens in para_lines:
                # Merge consecutive tokens of identical boldness so kerning stays natural
                merged = []
                for tok, tok_b, _ in line_tokens:
                    if merged and merged[-1][1] == tok_b:
                        merged[-1] = (merged[-1][0] + tok, tok_b)
                    else:
                        merged.append((tok, tok_b))
                measured_runs = [
                    (s, b, self._measure_text_in(s, mpl_size, b, mpl_family)) for s, b in merged
                ]
                line_w = sum(r[2] for r in measured_runs)
                if align == "c":
                    cur_x = x + (w - line_w) / 2.0
                elif align == "r":
                    cur_x = x + w - 0.03 - line_w
                else:
                    cur_x = x + 0.03

                baseline_y = cur_y + line_h * 0.75
                for s, b, rw in measured_runs:
                    self.ax.text(
                        cur_x,
                        baseline_y,
                        s,
                        fontsize=mpl_size,
                        fontweight="bold" if b else "normal",
                        color=hex_to_mpl(col),
                        fontfamily=mpl_family,
                        ha="left",
                        va="baseline",
                        parse_math=False,
                    )
                    cur_x += rw
                cur_y += line_h
            cur_y += para_gap

    def add_wp_header(self, kicker: str, title: str, subtitle: str = ""):
        self.add_text(MARGIN_X, 0.52, CONTENT_W, 0.26, [(kicker.upper(), 11.5, True, TERRA)])
        self.add_text(MARGIN_X, 0.82, CONTENT_W, 0.46, [(title, 22.5, True, NAVY, FONT_SERIF)])
        if subtitle:
            self.add_text(MARGIN_X, 1.34, CONTENT_W, 0.36, [(subtitle, 13.8, False, SLATE)])

    def add_wp_footer(self, note: str):
        self.add_line(MARGIN_X, 6.92, MARGIN_X + CONTENT_W, 6.92, color=BORDER, width=0.8)
        self.add_text(MARGIN_X, 6.99, CONTENT_W - 0.9, 0.28, [(note, 10.0, False, MUTED)])
        self.add_text(MARGIN_X + CONTENT_W - 0.8, 6.99, 0.8, 0.28, [(str(self.slide_num), 10.2, True, MUTED)], align="r")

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
        pad_x = 0.24 if accent_left else 0.22
        inner_w = w - pad_x - 0.20
        head_col = CREAM_BG if fill in (NAVY, NAVY_CARD) else NAVY
        cur_y = y + 0.17
        if kicker:
            self.add_text(x + pad_x, cur_y, inner_w, 0.24, [(kicker.upper(), 10.5, True, kicker_col)])
            cur_y += 0.27
        if heading:
            head_size = 14.5
            hw_in = self._measure_text_in(heading, head_size * 0.92, True, "Helvetica Neue")
            n_lines = max(1, int(np.ceil(hw_in / max(0.5, inner_w - 0.10))))
            head_h = n_lines * 0.28 + 0.06
            self.add_text(x + pad_x, cur_y, inner_w, head_h, [(heading, head_size, True, head_col)], line_mult=1.16)
            cur_y += head_h + 0.06
        if body_paras:
            self.add_text(x + pad_x, cur_y, inner_w, max(0.25, y + h - cur_y - 0.12), body_paras, line_mult=1.26)

    def add_table(
        self,
        x,
        y,
        col_widths,
        row_heights,
        rows,
        font_size=11.8,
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
                cell.margin_left = Inches(0.10)
                cell.margin_right = Inches(0.10)
                cell.margin_top = Inches(0.04)
                cell.margin_bottom = Inches(0.04)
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
                tx = {"l": cur_x + 0.10, "c": cur_x + cw / 2.0, "r": cur_x + cw - 0.10}[align]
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

    lb = m["lower_bound_admin"]
    ub = m["models"]["HistGradientBoosting"]

    deck = DualDeck()

    # =========================================================================
    # SLIDE 1 — COVER (PROFESSIONAL TITLE + LARGER, CLEARER CARDS)
    # =========================================================================
    s1 = deck.new_slide(1, bg_color=NAVY, notes=notes.get(1, ""))
    s1.add_text(
        MARGIN_X,
        0.74,
        CONTENT_W,
        0.28,
        [("WP3 · DATA SCIENCE MODELING · FOR HOSPITAL LEADERSHIP", 12.0, True, PEACH)],
    )
    s1.add_text(
        MARGIN_X,
        1.10,
        CONTENT_W,
        0.65,
        [("Predicting prolonged hospital stays at admission", 30.0, True, CREAM_BG, FONT_SERIF)],
    )
    s1.add_text(
        MARGIN_X,
        1.82,
        CONTENT_W,
        0.36,
        [("Finger Lakes Health System · Risk model for the 07:00 AM discharge-planning worklist", 15.2, False, LIGHT_MUTED)],
    )

    # Left Card: Context from WP1 & WP2 (Larger 13.8pt text filling space cleanly)
    s1.add_wp_card(
        MARGIN_X,
        2.56,
        4.35,
        3.48,
        "FROM WP1 & WP2",
        "The problem and the pipeline",
        [
            ("WP1 found **$17.5M/year** in avoidable bed-days and set a goal to catch **65%** of prolonged stays by reviewing the **top 30%** of admissions (~82/day).", 13.8, False, LIGHT_MUTED),
            ("WP2 built the daily pipeline that delivers that morning list by **07:00 AM**.", 13.8, False, LIGHT_MUTED),
        ],
        kicker_col=LIGHT_MUTED,
        fill=NAVY_CARD,
        border=NAVY_LINE,
    )

    # Right Card: WP3 Headline & Decision (Larger 13.8pt text with clear bolding)
    s1.add_rect(5.48, 2.56, 6.96, 3.48, fill=NAVY_CARD, border=PEACH, border_w=1.4, rounded=True)
    s1.add_text(5.74, 2.75, 6.44, 0.26, [("WP3 RESULTS & DECISION", 11.2, True, PEACH)])
    s1.add_text(5.74, 3.06, 6.44, 0.36, [("Useful lift over random, but needs a 90-day pilot first", 16.0, True, CREAM_BG)])
    s1.add_line(5.74, 3.54, 12.18, 3.54, color=NAVY_LINE, width=0.8)

    s1.add_text(5.74, 3.72, 3.05, 0.26, [("2023 TEST RESULT", 11.2, True, PEACH)])
    s1.add_text(
        5.74,
        4.04,
        3.05,
        1.85,
        [
            ("Catches **39%–43%** of prolonged stays (below our **65% goal**) and adds **+$3.1M to +$4.6M/year** over random selection (**0.60–0.64 AUC**).", 13.6, False, LIGHT_MUTED),
        ],
        line_mult=1.28,
    )
    s1.add_text(9.08, 3.72, 3.10, 0.26, [("DECISION · IMPROVE", 11.2, True, PEACH)])
    s1.add_text(
        9.08,
        4.04,
        3.10,
        1.85,
        [
            ("Run a **90-day pilot** in the **4 main Rochester hospitals** to connect live **Emergency and social notes** before full rollout.", 13.6, False, LIGHT_MUTED),
        ],
        line_mult=1.28,
    )

    s1.add_line(MARGIN_X, 6.38, MARGIN_X + CONTENT_W, 6.38, color=NAVY_LINE, width=0.8)
    s1.add_text(MARGIN_X, 6.54, 6.0, 0.34, [("Jin fa Zheng · Andrea Brugnera", 13.5, True, CREAM_BG)])
    s1.add_text(MARGIN_X + 6.0, 6.54, CONTENT_W - 6.0, 0.34, [("Data Analysis | UPM · December 2026", 13.0, False, LIGHT_MUTED)], align="r")
    s1.finish()

    # =========================================================================
    # SLIDE 2 — 4.1. FEATURES AND TARGET (MATCHING QUOTE 1, TIMELINE REMOVED)
    # =========================================================================
    s2 = deck.new_slide(2, bg_color=CREAM_BG, notes=notes.get(2, ""))
    s2.add_wp_header(
        "4.1 · FEATURES AND TARGET · CRISP-DM DATA PREPARATION",
        "Target definition and the Day-1 data limit",
        "Trained on **2018–2019** (224,000 stays) and tested once on unseen **2023** stays (94,000 stays).",
    )

    # Left Card: Target Definition
    s2.add_wp_card(
        MARGIN_X,
        1.92,
        4.15,
        4.76,
        "THE TARGET · PROLONGED STAY",
        "Longer than the fixed 2017 benchmark",
        [
            ("Equals **1** if a stay exceeds the **75th percentile** of New York stays in **2017** for the same condition and severity.", 13.8, False, SLATE),
            ("Frozen across **1,020 clinical groups** from WP1 so our measuring stick never shifts over time.", 13.8, False, SLATE),
            ("In 2023, **24.4%** of stays are prolonged.", 14.0, False, NAVY),
        ],
        kicker_col=NAVY,
        accent_left=NAVY,
    )

    # Right Top Card: The Limit in Public SPARCS Data
    rx2 = MARGIN_X + 4.40
    rw2 = CONTENT_W - 4.40
    s2.add_wp_card(
        rx2,
        1.92,
        rw2,
        2.16,
        "KEY LIMIT OF PUBLIC HOSPITAL DATA",
        "Missing Day-1 notes & late diagnosis coding",
        [
            ("Public records lack **Day-1 Emergency notes** and **social factors** (living alone, prior nursing home, open nursing-home beds nearby). Also, **diagnosis and severity** are coded **at discharge** — and severity rises if complications happen during the stay.", 13.4, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )

    # Right Bottom 2 Cards: How We Handled It -> Reporting an Interval (Lower vs Upper Bound)
    hw2 = (rw2 - 0.24) / 2.0
    s2.add_wp_card(
        rx2,
        4.28,
        hw2,
        2.40,
        "LOWER BOUND · 8 DAY-1 FEATURES",
        "Only true admission data",
        [
            ("**Age, sex, arrival type, Emergency entry, insurance, hospital, and 3-digit ZIP** — with **zero diagnosis**.", 13.4, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )
    s2.add_wp_card(
        rx2 + hw2 + 0.24,
        4.28,
        hw2,
        2.40,
        "UPPER BOUND · 13 FEATURES",
        "Adds discharge diagnosis proxy",
        [
            ("Adds **discharge diagnosis (DRG) and severity** as an optimistic proxy -> we always report **both bounds as a range**.", 13.4, False, SLATE),
        ],
        kicker_col=AMBER,
        fill=AMBER_BG,
        border=PEACH,
        accent_left=AMBER,
    )

    s2.add_wp_footer("Race and ethnicity are never used as model inputs — they are kept strictly to check fairness across groups.")
    s2.finish()

    # =========================================================================
    # SLIDE 3 — 4.2. TECHNIQUE (MATCHING QUOTE 2 CLEARLY)
    # =========================================================================
    s3 = deck.new_slide(3, bg_color=CREAM_BG, notes=notes.get(3, ""))
    s3.add_wp_header(
        "4.2 · TECHNIQUE · CRISP-DM MODELING",
        "Why we chose binary classification with Gradient Boosting",
        "Every morning at **07:00 AM**, nurses have capacity to review only the **top 30%** of new admissions (~82 patients/day).",
    )

    # Top Choice Card
    s3.add_rect(MARGIN_X, 1.92, CONTENT_W, 1.38, fill=NAVY, border=NAVY, border_w=1.0, rounded=True)
    s3.add_text(MARGIN_X + 0.26, 2.08, CONTENT_W - 0.52, 0.26, [("OUR CHOICE · SUPERVISED BINARY CLASSIFICATION (HISTGRADIENTBOOSTING)", 10.8, True, PEACH)])
    s3.add_text(
        MARGIN_X + 0.26,
        2.40,
        CONTENT_W - 0.52,
        0.78,
        [
            ("Outputs a **probability P(prolonged)** for every overnight admission so we can **rank patients from highest to lowest risk** and take the **top 30%**.", 14.5, False, CREAM_BG),
        ],
    )

    # Bottom 3 Cards: Why Not Regression | Why Not Clustering | Keeping It Simple
    cw3 = 3.69
    g3 = 0.24
    s3.add_wp_card(
        MARGIN_X,
        3.54,
        cw3,
        3.14,
        "WHY NOT REGRESSION?",
        "Extreme stays hurt the ranking",
        [
            ("Predicting exact excess days gets pulled off track by a few **very long stays (30–100+ days)**, which **worsens the ordering** right around our **30% cutoff**.", 13.6, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )
    s3.add_wp_card(
        MARGIN_X + cw3 + g3,
        3.54,
        cw3,
        3.14,
        "WHY NOT CLUSTERING?",
        "Groups illnesses, not delays",
        [
            ("Unsupervised clustering **groups similar patients** together, but **does not learn** who is at risk of exceeding the **2017 benchmark**.", 13.6, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )
    s3.add_wp_card(
        MARGIN_X + 2 * (cw3 + g3),
        3.54,
        cw3,
        3.14,
        "SIMPLIFICATION MADE",
        "One model, native categories",
        [
            ("**One main model** (no parallel models or complex target encoding) because Gradient Boosting handles **categories** and **missing ZIPs (~1%)** directly.", 13.6, False, SLATE),
        ],
        kicker_col=GREEN,
        accent_left=GREEN,
    )

    s3.add_wp_footer("Compared against three benchmarks: WP1 Simple Clinical Rule, Logistic Regression, and Random Forest.")
    s3.finish()

    # =========================================================================
    # SLIDE 4 — 4.3. CANDIDATE MODELS ON VALIDATION
    # =========================================================================
    s4 = deck.new_slide(4, bg_color=CREAM_BG, notes=notes.get(4, ""))
    s4.add_wp_header(
        "4.3 · CANDIDATE MODELS ON VALIDATION · CRISP-DM MODELING",
        "Comparing candidate models on the 2019 validation set",
        "Trained on **2018** and compared at the same **30% nurse cap** on **2019** (107,000 stays) before touching 2023.",
    )

    s4.add_image(MARGIN_X, 1.92, 6.20, 4.76, figs["s4"])

    rx4 = MARGIN_X + 6.44
    rw4 = CONTENT_W - 6.44
    s4.add_wp_card(
        rx4,
        1.92,
        rw4,
        1.52,
        "WHY TIME SPLIT INSTEAD OF K-FOLD",
        "Past predicts future, zero leakage",
        [
            ("Random cross-validation would **mix 2019 into 2018**; **2017** is our fixed benchmark and **2020–2022** were COVID years.", 12.6, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )
    s4.add_wp_card(
        rx4,
        3.54,
        rw4,
        1.52,
        "BEST MODEL ON 2019",
        "Gradient Boosting wins (0.68 AUC)",
        [
            ("Catches **48.9%** of prolonged stays inside the top 30%, beating **Random Forest (0.66)** and **Logistic Regression (0.65)**.", 12.6, False, SLATE),
        ],
        kicker_col=GREEN,
        accent_left=GREEN,
    )
    s4.add_wp_card(
        rx4,
        5.16,
        rw4,
        1.52,
        "FINAL STEP BEFORE TEST",
        "Retrained on 2018 + 2019 together",
        [
            ("Once chosen, the model is retrained on all **224,000** pre-COVID stays before testing **once** on unseen **2023**.", 12.6, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )

    s4.add_wp_footer("With 107,000 validation stays in 2019 alone, statistical sampling noise is already minimal.")
    s4.finish()

    # =========================================================================
    # SLIDE 5 — 4.4. EVALUATION ON UNSEEN 2023 STAYS (SIMPLIFIED & READABLE)
    # =========================================================================
    s5 = deck.new_slide(5, bg_color=CREAM_BG, notes=notes.get(5, ""))
    s5.add_wp_header(
        "4.4 · EVALUATION ON NEW STAYS · CRISP-DM EVALUATION",
        "Unseen 2023 results: clear lift, below the 65% goal",
        "Tested once on **94,000** post-COVID stays — reported as a range between **Day-1 Only** and **With Diagnosis**.",
    )

    s5.add_image(MARGIN_X, 1.92, 5.15, 4.76, figs["s5"])

    rx5 = MARGIN_X + 5.40
    rw5 = CONTENT_W - 5.40
    s5_rows = [
        ["Unseen 2023 Test", "Random 30%", "Day-1 Only", "With Diagnosis"],
        ["AUC Score", "0.50", "0.60", "0.64"],
        ["Prolonged Stays Caught", "30%", "39%", "43%"],
        ["Extra Value vs. Random", "$0", "+$3.1M / yr", "+$4.6M / yr"],
    ]
    fills_5 = [[None] * 4 for _ in range(4)]
    cols_5 = [[None] * 4 for _ in range(4)]
    fills_5[3] = [GREEN_BG] * 4
    cols_5[2][2] = NAVY
    cols_5[2][3] = NAVY
    cols_5[3][2] = GREEN
    cols_5[3][3] = GREEN

    s5.add_table(
        rx5,
        1.92,
        [2.35, 1.20, 1.28, 1.32],
        [0.50, 0.52, 0.52, 0.54],
        s5_rows,
        font_size=11.4,
        cell_fills=fills_5,
        cell_colors=cols_5,
        alignments=["l", "c", "c", "c"],
    )

    s5.add_wp_card(
        rx5,
        4.22,
        rw5,
        2.46,
        "WHAT THIS MEANS IN PRACTICE",
        "Useful extra value, but missing Day-1 data caps recall",
        [
            ("• **Below the 65% goal:** Catching **39%–43%** beats random (**30%**), but misses our WP1 target because public data lacks **Emergency & social notes**.", 13.0, False, SLATE),
            ("• **Real value added:** Random 30% already earns **+$5.1M/yr** under WP1 assumptions; our model adds **+$3.1M to +$4.6M/yr** on top (**$8.2M–$9.6M** total).", 13.0, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )

    s5.add_wp_footer("Full exact intervals and live dilution checks across all arriving admissions are detailed in the technical report.")
    s5.finish()

    # =========================================================================
    # SLIDE 6 — 4.5. WHAT AN ERROR COSTS (PLAIN LABELS, ZERO ACRONYMS)
    # =========================================================================
    s6 = deck.new_slide(6, bg_color=CREAM_BG, notes=notes.get(6, ""))
    s6.add_wp_header(
        "4.5 · WHAT AN ERROR COSTS · CRISP-DM EVALUATION",
        "Missing a prolonged stay costs nearly 8x a false alarm",
        "Base-case error costs (1 day saved, 50% of freed beds reused) and how well the score concentrates delays.",
    )

    # Left: 2 Clear Error Cost Cards (Larger, natural text, zero UB/p* jargon)
    s6.add_rect(MARGIN_X, 1.92, 4.55, 2.22, fill=CARD_BG, border=BORDER_DK, border_w=1.1, rounded=True)
    s6.add_rect(MARGIN_X, 1.92, 4.55, 0.48, fill=BLUE, border=BLUE, border_w=0, rounded=False)
    s6.add_text(MARGIN_X + 0.20, 2.02, 4.15, 0.30, [("FALSE POSITIVE · FALSE ALARM", 10.8, True, CREAM_BG)])
    s6.add_text(MARGIN_X + 0.22, 2.50, 4.10, 0.56, [("-$200", 28.0, True, TERRA, FONT_SERIF)])
    s6.add_text(
        MARGIN_X + 0.22,
        3.14,
        4.10,
        0.90,
        [("A nurse reviews a patient on Day 1 who leaves on time anyway. **Low cost, zero harm** to the patient.", 13.2, False, SLATE)],
    )

    s6.add_rect(MARGIN_X, 4.36, 4.55, 2.32, fill=CARD_BG, border=TERRA, border_w=1.2, rounded=True)
    s6.add_rect(MARGIN_X, 4.36, 4.55, 0.48, fill=NAVY, border=NAVY, border_w=0, rounded=False)
    s6.add_text(MARGIN_X + 0.20, 4.46, 4.15, 0.30, [("FALSE NEGATIVE · MISSED DELAY", 10.8, True, PEACH)])
    s6.add_text(MARGIN_X + 0.22, 4.94, 4.10, 0.56, [("-$1,554", 28.0, True, TERRA, FONT_SERIF)])
    s6.add_text(
        MARGIN_X + 0.22,
        5.58,
        4.10,
        0.98,
        [("We skip a prolonged stay and **miss the chance to free up a bed** early (**7.8x costlier** than a false alarm).", 13.2, False, SLATE)],
    )

    # Right: Plain-English Risk Group Chart + Clear Callout Box
    rx6 = MARGIN_X + 4.80
    rw6 = CONTENT_W - 4.80
    s6.add_image(rx6, 1.92, rw6, 3.74, figs["s6"])
    s6.add_rect(rx6, 5.78, rw6, 0.90, fill=BLUE_LT, border=BLUE, border_w=1.0, rounded=True)
    s6.add_text(
        rx6 + 0.20,
        5.86,
        rw6 - 0.40,
        0.74,
        [
            ("The **top 30%** captures **53% of all excess bed-days** — and **over half (53%)** of flagged patients need a **nursing home or rehab** after discharge (vs. **29%** in the lowest-risk group).", 12.6, False, NAVY),
        ],
        valign="m",
    )

    s6.add_wp_footer("Patients in the top 10% carry nearly 7 times more excess bed-days (476 vs. 71 per 100 patients) than the lowest-risk 30%.")
    s6.finish()

    # =========================================================================
    # SLIDE 7 — 4.6. EXPLAINABILITY & SUBGROUPS (PLAIN NAMES & SIMPLE CARDS)
    # =========================================================================
    s7 = deck.new_slide(7, bg_color=CREAM_BG, notes=notes.get(7, ""))
    s7.add_wp_header(
        "4.6 · EXPLAINABILITY & FAIRNESS · CRISP-DM EVALUATION",
        "What drives the score — and how it treats patient groups",
        "Clear reasons nurses can check on every patient, plus a descriptive check across race and insurance.",
    )

    s7.add_image(MARGIN_X, 1.92, 5.60, 4.76, figs["s7"])

    rx7 = MARGIN_X + 5.84
    rw7 = CONTENT_W - 5.84

    s7.add_wp_card(
        rx7,
        1.92,
        rw7,
        1.52,
        "MAIN LIMIT · WHY DIAGNOSIS WEIGHS 43%",
        "Diagnosis is coded at discharge",
        [
            ("Severity rises with ward complications, so **43%** is **not fully known on Day 1**. The **18% hospital weight** reflects discharge speed and hub case mix.", 12.2, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )
    s7.add_wp_card(
        rx7,
        3.54,
        rw7,
        1.52,
        "TWO REAL PATIENT EXAMPLES",
        "High risk (51%) vs. Low risk (2%)",
        [
            ("**70+ Emergency patient** on Medicare at Strong scored **51%** (stayed 30 days -> nursing home). **Planned surgery** aged 30–49 scored **2%** (home in 1 day).", 12.2, False, SLATE),
        ],
        kicker_col=GREEN,
        accent_left=GREEN,
    )
    s7.add_wp_card(
        rx7,
        5.16,
        rw7,
        1.52,
        "SUBGROUP FAIRNESS CHECK",
        "No sign of racial under-flagging",
        [
            ("**Black patients** have more delays (**28%**) and are flagged **more often (36%)** than White patients (**29%**). **Medicaid** needs missing **housing flags**.", 12.2, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )

    s7.add_wp_footer("Hospital identity (18%) is consistent with WP1's finding that both hospital workflows and complex hub referrals shape stay length.")
    s7.finish()

    # =========================================================================
    # SLIDE 8 — 4.7. SCALABILITY (BIG TEXT, ZERO TECH CLUTTER)
    # =========================================================================
    s8 = deck.new_slide(8, bg_color=CREAM_BG, notes=notes.get(8, ""))
    s8.add_wp_header(
        "4.7 · SCALABILITY · CRISP-DM DEPLOYMENT",
        "Fast enough for 11 hospitals today — and all of NY tomorrow",
        "Measured training and morning scoring times on standard hardware, with no expensive 24/7 servers.",
    )

    cw8 = 3.69
    g8 = 0.24
    hero8 = [
        ("< 7 seconds", "to train on **224,000** regional stays", NAVY),
        ("< 0.02 seconds", "to score **~275** morning admissions", BLUE),
        ("~1.5 minutes", "to train on all **1.5M** New York stays", TERRA),
    ]
    for idx, (big, sub, col) in enumerate(hero8):
        bx = MARGIN_X + idx * (cw8 + g8)
        s8.add_rect(bx, 1.96, cw8, 1.56, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
        s8.add_text(bx + 0.15, 2.14, cw8 - 0.30, 0.64, [(big, 27.0, True, col, FONT_SERIF)], align="c")
        s8.add_text(bx + 0.15, 2.92, cw8 - 0.30, 0.44, [(sub, 13.0, False, SLATE)], align="c")

    s8.add_wp_card(
        MARGIN_X,
        3.78,
        cw8,
        2.90,
        "TRAINING · ONCE A YEAR",
        "Fast and cheap to update",
        [
            ("Re-training on two full years of stays takes **under 7 seconds** (**1.5 minutes** for all of New York). Adding more hospitals simply adds rows.", 13.6, False, SLATE),
        ],
        kicker_col=NAVY,
        accent_left=NAVY,
    )
    s8.add_wp_card(
        MARGIN_X + cw8 + g8,
        3.78,
        cw8,
        2.90,
        "SCORING · 06:30 AM DAILY",
        "Ready before the 07:00 shift",
        [
            ("Scoring all overnight arrivals takes **milliseconds**, so the **top 30% list (~82 patients/day)** is always waiting when nurses start.", 13.6, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )
    s8.add_wp_card(
        MARGIN_X + 2 * (cw8 + g8),
        3.78,
        cw8,
        2.90,
        "USERS · 45 CARE MANAGERS",
        "One daily batch, low cost",
        [
            ("Nurses open **one morning list** per day — no millisecond real-time traffic and **no costly 24/7 AI servers** required.", 13.6, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )

    s8.add_wp_footer("Even at full New York State scale (4,030 admissions/day), morning scoring takes 0.05 seconds under 1 GB of memory.")
    s8.finish()

    # =========================================================================
    # SLIDE 9 — 4.8. IMPACT AND UNCERTAINTY (SIMPLE, READABLE, CLEAR BOLDING)
    # =========================================================================
    s9 = deck.new_slide(9, bg_color=CREAM_BG, notes=notes.get(9, ""))
    s9.add_wp_header(
        "4.8 · IMPACT AND UNCERTAINTY · CRISP-DM EVALUATION",
        "Net value ranges from -$2.3M to +$26M based on bed reuse",
        "Why operational bed reuse — not statistical noise — drives the financial range.",
    )

    # Clean Horizontal Range Visual
    s9.add_rect(MARGIN_X, 1.92, CONTENT_W, 1.84, fill=CARD_BG, border=BORDER, border_w=1.0, rounded=True)
    bar_y = 2.86
    s9.add_rect(1.55, bar_y, 1.55, 0.22, fill=TERRA_LT, border=TERRA, border_w=0.8, rounded=False)
    s9.add_rect(3.10, bar_y, 8.65, 0.22, fill=BLUE_LT, border=BLUE, border_w=0.8, rounded=False)

    s9.add_rect(3.10, bar_y - 0.18, 0.03, 0.58, fill=SLATE, border=None, border_w=0, rounded=False)
    s9.add_text(2.55, bar_y + 0.34, 1.15, 0.26, [("$0 break-even", 10.2, True, SLATE)], align="c")

    s9.add_rect(4.78, bar_y - 0.16, 0.03, 0.54, fill=MUTED, border=None, border_w=0, rounded=False)
    s9.add_text(3.98, bar_y + 0.34, 1.65, 0.26, [("+$5.1M random", 10.2, False, MUTED)], align="c")

    s9.add_rect(5.82, bar_y - 0.09, 0.64, 0.40, fill=NAVY, border=NAVY, border_w=0, rounded=True)
    s9.add_text(
        4.30,
        2.04,
        3.70,
        0.62,
        [
            ("+$8.2M–$9.6M Base Case", 16.0, True, NAVY, FONT_SERIF),
            ("Model adds **+$3.1M–$4.6M/yr** over random", 10.8, False, GREEN),
        ],
        align="c",
    )

    s9.add_text(
        1.05,
        2.12,
        2.05,
        0.56,
        [("-$2.3M", 16.0, True, TERRA, FONT_SERIF), ("Worst: empty beds (0%)", 10.2, False, SLATE)],
        align="c",
    )
    s9.add_text(
        10.10,
        2.12,
        2.20,
        0.56,
        [("+$26.0M", 16.0, True, BLUE, FONT_SERIF), ("Best: 75% beds reused", 10.2, False, SLATE)],
        align="c",
    )

    # Bottom 3 Clear, Large-Font Cards
    s9.add_wp_card(
        MARGIN_X,
        3.98,
        cw8,
        2.70,
        "WHY THE RANGE IS WIDE",
        "Depends on reusing freed beds",
        [
            ("Statistical noise is tiny across 94,000 stays. The **$28M spread** depends on whether freed beds are **filled by waiting patients (50%–75%)** or **stay empty (0%)**.", 13.0, False, SLATE),
        ],
        kicker_col=TERRA,
        accent_left=TERRA,
    )
    s9.add_wp_card(
        MARGIN_X + cw8 + g8,
        3.98,
        cw8,
        2.70,
        "VALUE OF THE MODEL",
        "Beats random in all 4 scenarios",
        [
            ("Even in the **worst case** where empty beds create an overall loss, ranking with the model **cuts losses by ~$1M/year** vs. random selection.", 13.0, False, SLATE),
        ],
        kicker_col=GREEN,
        accent_left=GREEN,
    )
    s9.add_wp_card(
        MARGIN_X + 2 * (cw8 + g8),
        3.98,
        cw8,
        2.70,
        "HOW WE NARROW IT",
        "Measure bed reuse in a pilot",
        [
            ("Instead of guessing on paper, we run a **live ward test** to measure **real days saved** and **how often freed beds get refilled** on actual shifts.", 13.0, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )

    s9.add_wp_footer("Evaluated across all 4 WP1 scenarios: Cash-Only (0% reuse), Conservative (25%), Base (50%), and Optimistic (75%).")
    s9.finish()

    # =========================================================================
    # SLIDE 10 — 4.9. RECOMMENDATION (SIMPLE, CLEAR, ZERO SNAKE_CASE)
    # =========================================================================
    s10 = deck.new_slide(10, bg_color=CREAM_BG, notes=notes.get(10, ""))
    s10.add_wp_header(
        "4.9 · RECOMMENDATION · CRISP-DM DEPLOYMENT",
        "Recommendation: IMPROVE via a 90-day pilot in 4 hubs",
        "Do not roll out to all 11 hospitals yet — add missing Day-1 data and verify bed reuse first.",
    )

    # Top Decision Banner Card
    s10.add_rect(MARGIN_X, 1.88, CONTENT_W, 1.36, fill=CARD_BG, border=NAVY, border_w=1.2, rounded=True)
    s10.add_rect(MARGIN_X, 1.88, CONTENT_W, 0.44, fill=NAVY, border=NAVY, border_w=0, rounded=False)
    s10.add_text(
        MARGIN_X + 0.22,
        1.97,
        CONTENT_W - 0.44,
        0.28,
        [("DECISION: IMPROVE WITH A 90-DAY PILOT · NOT FULL ROLLOUT YET, NOT STOP", 11.2, True, PEACH)],
    )
    s10.add_text(
        MARGIN_X + 0.22,
        2.42,
        CONTENT_W - 0.44,
        0.72,
        [
            ("The model adds **+$3.1M–$4.6M/year** over random in the base case, **but catches only 39%–43%** of prolonged stays (below our **65% goal**). We upgrade and test it first where almost all delays happen.", 13.4, False, NAVY),
        ],
    )

    # Middle Proportional Split Bar
    w_hubs = CONTENT_W * 0.762 - 0.08
    w_comm = CONTENT_W - w_hubs - 0.16
    s10.add_rect(MARGIN_X, 3.46, w_hubs, 0.64, fill=TERRA, border=TERRA, border_w=0, rounded=True)
    s10.add_text(
        MARGIN_X + 0.18,
        3.54,
        w_hubs - 0.36,
        0.48,
        [("4 Main Rochester Hospitals · **76% of patients** · **89% of all excess bed-days**", 12.6, False, CREAM_BG)],
        align="c",
        valign="m",
    )
    s10.add_rect(MARGIN_X + w_hubs + 0.16, 3.46, w_comm, 0.64, fill=MUTED_CARD, border=BORDER_DK, border_w=1.0, rounded=True)
    s10.add_text(
        MARGIN_X + w_hubs + 0.22,
        3.54,
        w_comm - 0.12,
        0.48,
        [("7 Smaller Sites · **11%**", 11.8, False, SLATE)],
        align="c",
        valign="m",
    )

    # Bottom 2 Simple, High-Readability Cards
    hw10 = (CONTENT_W - 0.26) / 2.0
    s10.add_wp_card(
        MARGIN_X,
        4.32,
        hw10,
        2.36,
        "DAYS 1–45 · ADD REAL DAY-1 DATA",
        "Connect hospital notes & re-train",
        [
            ("Add **live Emergency notes**, whether the patient **lives alone**, **prior nursing-home stays**, and **open nursing-home beds nearby** — removing discharge proxies.", 13.2, False, SLATE),
        ],
        kicker_col=BLUE,
        accent_left=BLUE,
    )
    s10.add_wp_card(
        MARGIN_X + hw10 + 0.26,
        4.32,
        hw10,
        2.36,
        "DAYS 46–90 · LIVE TEST & GO / NO-GO",
        "Verify real savings on the ward",
        [
            ("Use the **07:00 AM top-30% list** in the **4 main hubs** and measure **actual days saved** and **bed reuse**. Scale to all 11 sites **only if** accuracy nears **65%** and ROI is positive.", 13.2, False, SLATE),
        ],
        kicker_col=GREEN,
        accent_left=GREEN,
    )

    s10.add_wp_footer("4 Main Rochester Hospitals: Strong Memorial, Rochester General, Highland, and Unity.")
    s10.finish()

    deck.close()
    print(f"Saved PPTX: {OUT_PPTX}")
    print(f"Saved PDF:  {OUT_PDF}")


if __name__ == "__main__":
    build_deck()
