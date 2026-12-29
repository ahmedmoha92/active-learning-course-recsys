"""Build a polished 16:9 12-slide PowerPoint deck for EduAL-KG (RQ2).

Run with:
    uv run --with python-pptx --with pillow python presentation/build_pptx.py
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "article" / "figures"
OUT_PATH = ROOT / "presentation" / "EduAL-KG_RQ2_Presentation.pptx"

# Palette — modern academic navy + royal blue + teal
NAVY = RGBColor(0x0F, 0x17, 0x2A)       # Dark title / header text
NAVY_SOFT = RGBColor(0x1E, 0x29, 0x3B)  # Secondary dark surface
BLUE = RGBColor(0x25, 0x63, 0xEB)       # Primary accent (AL-EIG)
BLUE_LIGHT = RGBColor(0xEF, 0xF6, 0xFF) # Soft blue card fill
BLUE_BORDER = RGBColor(0xBF, 0xDB, 0xFE)
TEAL = RGBColor(0x0D, 0x94, 0x88)       # Highlight / positive delta
TEAL_LIGHT = RGBColor(0xF0, 0xFD, 0xFA)
AMBER = RGBColor(0xD9, 0x77, 0x06)      # Warning / negative finding
AMBER_LIGHT = RGBColor(0xFF, 0xFB, 0xEB)
RED_SOFT = RGBColor(0xFE, 0xF2, 0xF2)
RED = RGBColor(0xDC, 0x26, 0x26)
SLATE = RGBColor(0x47, 0x55, 0x69)      # Body muted
MUTED = RGBColor(0x64, 0x74, 0x8B)      # Footer / caption
BORDER = RGBColor(0xE2, 0xE8, 0xF0)     # Card border
CARD = RGBColor(0xF8, 0xFA, 0xFC)       # Light card surface
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT_HEAD = "Segoe UI"
FONT_BODY = "Segoe UI"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def set_slide_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill=CARD, line=BORDER, radius=False, line_pt=1.0):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, x, y, w, h)
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_pt)
    if radius and len(sh.adjustments) > 0:
        sh.adjustments[0] = 0.04
    sh.shadow.inherit = False
    return sh


def add_text(
    slide,
    x,
    y,
    w,
    h,
    text: str,
    size: int = 16,
    color: RGBColor = NAVY,
    bold: bool = False,
    italic: bool = False,
    align=PP_ALIGN.LEFT,
    font_name: str = FONT_BODY,
    valign=MSO_ANCHOR.TOP,
    line_spacing: float = 1.18,
):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic
    return tb


def add_bullets(
    slide,
    x,
    y,
    w,
    h,
    items: list[tuple[str, str]],
    size: int = 15,
    space_after: int = 9,
    bullet_char: str = "▸ ",
    bullet_color: RGBColor = BLUE,
    body_color: RGBColor = NAVY_SOFT,
    line_spacing: float = 1.16,
):
    """items: list of (bold_prefix, rest_of_text). bold_prefix may be ''."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for i, (lead, rest) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
        r_b = p.add_run()
        r_b.text = bullet_char
        r_b.font.name = FONT_BODY
        r_b.font.size = Pt(size)
        r_b.font.color.rgb = bullet_color
        r_b.font.bold = True
        if lead:
            r_l = p.add_run()
            r_l.text = lead + " "
            r_l.font.name = FONT_BODY
            r_l.font.size = Pt(size)
            r_l.font.color.rgb = NAVY
            r_l.font.bold = True
        if rest:
            r_r = p.add_run()
            r_r.text = rest
            r_r.font.name = FONT_BODY
            r_r.font.size = Pt(size)
            r_r.font.color.rgb = body_color
    return tb


def add_picture_fit(slide, path: Path, x, y, box_w, box_h, border=True):
    with Image.open(path) as im:
        iw, ih = im.size
    ratio_img = iw / ih
    ratio_box = box_w / box_h
    if ratio_img >= ratio_box:
        w = box_w
        h = box_w / ratio_img
        ox = x
        oy = y + (box_h - h) / 2
    else:
        h = box_h
        w = box_h * ratio_img
        ox = x + (box_w - w) / 2
        oy = y
    if border:
        pad = Inches(0.04)
        add_rect(slide, ox - pad, oy - pad, w + 2 * pad, h + 2 * pad, fill=WHITE, line=BORDER, line_pt=1.0)
    slide.shapes.add_picture(str(path), ox, oy, width=w, height=h)
    return ox, oy, w, h


def add_chrome(slide, title: str, section: str, slide_num: int, total: int, speaker: str, timing: str):
    set_slide_bg(slide, WHITE)
    # Top slim accent bar
    add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(0.08), fill=BLUE, line=None)
    # Section kicker
    add_text(slide, Inches(0.65), Inches(0.28), Inches(7.5), Inches(0.32), section.upper(), size=11, color=BLUE, bold=True)
    # Timing + speaker pill (top right)
    pill_text = f"{speaker}  ·  {timing}"
    add_rect(slide, Inches(9.35), Inches(0.24), Inches(3.33), Inches(0.34), fill=BLUE_LIGHT, line=BLUE_BORDER, radius=True, line_pt=0.75)
    add_text(slide, Inches(9.35), Inches(0.24), Inches(3.33), Inches(0.34), pill_text, size=10, color=BLUE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    # Title
    add_text(slide, Inches(0.65), Inches(0.56), Inches(12.0), Inches(0.62), title, size=28, color=NAVY, bold=True, font_name=FONT_HEAD)
    # Thin divider
    add_rect(slide, Inches(0.65), Inches(1.22), Inches(12.03), Inches(0.02), fill=BORDER, line=None)
    # Footer
    add_rect(slide, Inches(0.65), Inches(7.00), Inches(12.03), Inches(0.015), fill=BORDER, line=None)
    add_text(slide, Inches(0.65), Inches(7.06), Inches(9.0), Inches(0.30), "EduAL-KG (RQ2)  ·  Cadi Ayyad University  ·  Mohati Ahmed & En-naqadi Anas", size=10, color=MUTED)
    add_text(slide, Inches(11.30), Inches(7.06), Inches(1.38), Inches(0.30), f"{slide_num} / {total}", size=10, color=MUTED, bold=True, align=PP_ALIGN.RIGHT)


def set_notes(slide, text: str):
    notes = slide.notes_slide.notes_text_frame
    notes.text = text


def build_deck():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]
    TOTAL = 12

    # ------------------------------------------------------------------
    # SLIDE 1 — Title & Team
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, NAVY)
    # Decorative right vertical glow panels
    add_rect(s1, Inches(10.15), Inches(0), Inches(3.183), SLIDE_H, fill=NAVY_SOFT, line=None)
    add_rect(s1, Inches(0), Inches(0), Inches(0.14), SLIDE_H, fill=BLUE, line=None)
    add_rect(s1, Inches(10.15), Inches(0), Inches(0.05), SLIDE_H, fill=TEAL, line=None)

    # Kicker badge
    add_rect(s1, Inches(0.90), Inches(1.05), Inches(4.20), Inches(0.42), fill=RGBColor(0x1D, 0x4E, 0xD8), line=None, radius=True)
    add_text(s1, Inches(0.90), Inches(1.05), Inches(4.20), Inches(0.42), "RECOMMENDER SYSTEMS  ·  RQ2 FOCUS", size=11, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_text(
        s1, Inches(0.90), Inches(1.78), Inches(8.6), Inches(2.15),
        "Proactive Pedagogical Querying\nfor Cold-Start Educational\nRecommendation",
        size=38, color=WHITE, bold=True, line_spacing=1.18, font_name=FONT_HEAD
    )
    add_text(
        s1, Inches(0.90), Inches(4.28), Inches(8.4), Inches(0.65),
        "Ranking Quality & Robustness to Self-Report Noise  ·  EduAL-KG",
        size=18, color=RGBColor(0x93, 0xC5, 0xFD), bold=False
    )

    add_rect(s1, Inches(0.90), Inches(5.12), Inches(2.0), Inches(0.045), fill=TEAL, line=None)
    add_text(s1, Inches(0.90), Inches(5.40), Inches(8.5), Inches(0.42), "Mohati Ahmed   &   En-naqadi Anas", size=18, color=WHITE, bold=True)
    add_text(s1, Inches(0.90), Inches(5.88), Inches(8.5), Inches(0.36), "Cadi Ayyad University, Marrakech, Morocco", size=14, color=RGBColor(0xCB, 0xD5, 0xE1))
    add_text(s1, Inches(0.90), Inches(6.36), Inches(8.5), Inches(0.34), "github.com/ahmedmoha92/active-learning-course-recsys", size=12, color=RGBColor(0x94, 0xA3, 0xB8), font_name="Consolas")

    # Right column headline KPI preview
    kpis = [
        ("+120.9%", "NDCG@5 vs. Passive", TEAL),
        ("+135.5%", "MRR vs. Passive", RGBColor(0x60, 0xA5, 0xFA)),
        ("49.3%", "Strict Hit@1 (from 12%)", RGBColor(0x34, 0xD3, 0x99)),
        ("0–15%", "Noise Range AL-EIG Leads", RGBColor(0x93, 0xC5, 0xFD)),
    ]
    for i, (val, lbl, col) in enumerate(kpis):
        yy = Inches(1.25 + i * 1.32)
        add_text(s1, Inches(10.55), yy, Inches(2.4), Inches(0.58), val, size=32, color=col, bold=True)
        add_text(s1, Inches(10.55), yy + Inches(0.58), Inches(2.4), Inches(0.34), lbl, size=12, color=RGBColor(0xCB, 0xD5, 0xE1))

    set_notes(s1, "Good morning/afternoon everyone. I'm Mohati Ahmed, presenting with En-naqadi Anas. Our project, EduAL-KG, studies how proactive active-learning questioning solves the complete cold-start problem in educational course recommendation — strictly focused on RQ2: ranking quality and robustness to learner self-report noise.")

    # ------------------------------------------------------------------
    # SLIDE 2 — Context & Cold-Start Problem
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_chrome(s2, "Context & The Complete Cold-Start Problem", "Motivation", 2, TOTAL, "Mohati Ahmed", "0:30–1:20")

    add_rect(s2, Inches(0.65), Inches(1.55), Inches(7.15), Inches(2.45), fill=CARD, line=BORDER, radius=True)
    add_text(s2, Inches(0.95), Inches(1.78), Inches(6.6), Inches(0.40), "Why Education Is Different", size=19, color=NAVY, bold=True)
    add_bullets(s2, Inches(0.95), Inches(2.30), Inches(6.55), Inches(1.50), [
        ("Navigation, not scarcity:", "Match learner level, not popularity."),
        ("Strict prerequisites:", "Missing SQL/Python causes drop-out."),
        ("Complete cold-start:", "Zero enrollments, clicks, or quiz logs."),
    ], size=16, space_after=14, line_spacing=1.22)

    # Opening prompt quote card
    add_rect(s2, Inches(0.65), Inches(4.28), Inches(7.15), Inches(1.40), fill=BLUE_LIGHT, line=BLUE_BORDER, radius=True)
    add_text(s2, Inches(0.95), Inches(4.46), Inches(6.6), Inches(0.28), "TYPICAL COLD-START PROMPT", size=10, color=BLUE, bold=True)
    add_text(s2, Inches(0.95), Inches(4.82), Inches(6.55), Inches(0.68), "“I want to learn data engineering;\nI know basic Python, but no SQL.”", size=19, color=NAVY, italic=True, bold=True, line_spacing=1.22)

    # Right column: two failing paradigms
    add_rect(s2, Inches(8.15), Inches(1.55), Inches(4.53), Inches(2.05), fill=RED_SOFT, line=RGBColor(0xFE, 0xCA, 0xCA), radius=True)
    add_text(s2, Inches(8.45), Inches(1.80), Inches(4.0), Inches(0.38), "✗  Passive RecSys", size=18, color=RED, bold=True)
    add_text(s2, Inches(8.45), Inches(2.32), Inches(3.95), Inches(1.00), "Guesses blindly from sparse text.\nCannot probe missing goals or skills.", size=15, color=NAVY_SOFT, line_spacing=1.35)

    add_rect(s2, Inches(8.15), Inches(3.90), Inches(4.53), Inches(2.05), fill=AMBER_LIGHT, line=RGBColor(0xFD, 0xE6, 0x8A), radius=True)
    add_text(s2, Inches(8.45), Inches(4.15), Inches(4.0), Inches(0.38), "⚠  Zero-Shot LLMs", size=18, color=AMBER, bold=True)
    add_text(s2, Inches(8.45), Inches(4.67), Inches(3.95), Inches(1.00), "Fluent dialogue, but no formal criterion\nfor which question helps most.", size=15, color=NAVY_SOFT, line_spacing=1.35)

    add_rect(s2, Inches(0.65), Inches(5.96), Inches(7.15), Inches(0.76), fill=TEAL_LIGHT, line=RGBColor(0x99, 0xF6, 0xE4), radius=True)
    add_text(s2, Inches(0.95), Inches(6.02), Inches(6.6), Inches(0.64), "✓  Goal: Separate language from information-theoretic querying.", size=15, color=TEAL, bold=True, valign=MSO_ANCHOR.MIDDLE)

    set_notes(s2, "On MOOC platforms, the problem isn't finding courses — it's picking the right one for a learner's actual level. Unlike movies, education has hard prerequisite chains. When a new learner arrives with zero history and a vague prompt, passive recommenders guess blindly, while standalone LLMs ask heuristic questions with no mathematical guarantee that the question actually reduces uncertainty.")

    # ------------------------------------------------------------------
    # SLIDE 3 — Research Question (RQ2) & Contributions
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_chrome(s3, "Research Question (RQ2) & Contributions", "Scope & Objectives", 3, TOTAL, "Mohati Ahmed", "1:20–2:00")

    add_rect(s3, Inches(0.65), Inches(1.55), Inches(12.03), Inches(1.48), fill=NAVY, line=None, radius=True)
    add_text(s3, Inches(0.95), Inches(1.76), Inches(11.4), Inches(0.28), "RESEARCH QUESTION 2 (RQ2)", size=11, color=RGBColor(0x93, 0xC5, 0xFD), bold=True)
    add_text(
        s3, Inches(0.95), Inches(2.12), Inches(11.4), Inches(0.70),
        "“How much does proactive pedagogical querying improve cold-start ranking quality — and how robust is it to learner self-report noise?”",
        size=19, color=WHITE, italic=True, line_spacing=1.28
    )

    cards = [
        ("01", "EduAL-KG Loop", "Intent parser + prerequisite DAG + exact EIG querying.", BLUE),
        ("02", "RQ2 Benchmark", "N = 150 learners, 6 policies, strict Hit@1 & Wilcoxon tests.", TEAL),
        ("03", "Noise Ablation", "Slip/guess noise η ∈ {0%, 5%, 8%, 15%, 25%}.", AMBER),
        ("04", "Live Web App", "100% local FastAPI + React prototype with telemetry.", NAVY_SOFT),
    ]
    for i, (num, heading, body, col) in enumerate(cards):
        col_i = i % 2
        row_i = i // 2
        cx = Inches(0.65 + col_i * 6.18)
        cy = Inches(3.42 + row_i * 1.68)
        add_rect(s3, cx, cy, Inches(5.85), Inches(1.40), fill=CARD, line=BORDER, radius=True)
        add_rect(s3, cx, cy, Inches(0.10), Inches(1.40), fill=col, line=None)
        add_text(s3, cx + Inches(0.32), cy + Inches(0.22), Inches(0.75), Inches(0.42), num, size=24, color=col, bold=True)
        add_text(s3, cx + Inches(1.00), cy + Inches(0.26), Inches(4.55), Inches(0.38), heading, size=19, color=NAVY, bold=True)
        add_text(s3, cx + Inches(0.32), cy + Inches(0.78), Inches(5.20), Inches(0.42), body, size=14.5, color=SLATE, line_spacing=1.25)

    set_notes(s3, "To evaluate RQ2 cleanly, we hold the underlying hybrid scoring engine constant and vary only two things: the query selection policy and the learner self-report noise rate eta.")

    # ------------------------------------------------------------------
    # SLIDE 4 — Positioning vs. Related Work
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_chrome(s4, "Positioning vs. Related Work", "Literature Review", 4, TOTAL, "Mohati Ahmed", "2:00–2:50")

    rows = [
        ["Approach", "Paradigm", "Query Criterion", "Needs Training Logs?", "Prereq. DAG", "Noise Eval"],
        ["Static RecSys (CF / MF)", "Passive", "None", "Yes (warm matrix)", "Rarely", "No"],
        ["CRM (Sun & Zhang, 2018)", "Active (RL)", "Implicit RL reward", "Yes (RL logs)", "No", "No"],
        ["EAR / CPR (Lei et al., 2020)", "Active (RL + KG)", "KG path reasoning", "Yes (user–item graph)", "Generic KG", "No"],
        ["QSBPS (Zou & Kanoulas, 2019)", "Active (Bayesian)", "Exact entropy / EIG", "No (zero-training)", "No", "No"],
        ["Zero-Shot LLM (He et al., 2023)", "Prompted CRS", "Heuristic phrasing", "No (zero-shot)", "No", "No"],
        ["EduAL-KG (Ours)", "Closed-Loop AL", "Exact EIG + DAG", "No (turn-0 ready)", "Yes (42 nodes)", "Yes (0–25%)"],
    ]
    tbl_shape = s4.shapes.add_table(len(rows), 6, Inches(0.65), Inches(1.62), Inches(12.03), Inches(4.25))
    tbl = tbl_shape.table
    col_widths = [Inches(2.85), Inches(1.75), Inches(2.05), Inches(2.10), Inches(1.73), Inches(1.55)]
    for ci, cw in enumerate(col_widths):
        tbl.columns[ci].width = cw

    for ri, row in enumerate(rows):
        tbl.rows[ri].height = Inches(0.56 if ri == 0 else 0.61)
        is_header = ri == 0
        is_ours = ri == len(rows) - 1
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if is_header:
                cell.fill.fore_color.rgb = NAVY
            elif is_ours:
                cell.fill.fore_color.rgb = BLUE_LIGHT
            else:
                cell.fill.fore_color.rgb = WHITE if ri % 2 == 1 else CARD
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if ci in (0, 2) else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = val
            run.font.name = FONT_BODY
            run.font.size = Pt(13 if is_header or is_ours else 12.5)
            run.font.bold = is_header or is_ours or ci == 0
            if is_header:
                run.font.color.rgb = WHITE
            elif is_ours:
                run.font.color.rgb = BLUE if ci >= 3 else NAVY
            else:
                run.font.color.rgb = NAVY_SOFT

    add_rect(s4, Inches(0.65), Inches(6.08), Inches(12.03), Inches(0.68), fill=TEAL_LIGHT, line=RGBColor(0x99, 0xF6, 0xE4), radius=True)
    add_text(s4, Inches(0.95), Inches(6.14), Inches(11.4), Inches(0.56), "Key Gap Filled: EduAL-KG extends exact Bayesian EIG (QSBPS) to prerequisite-DAG belief propagation with zero historical training logs and explicit 0–25% self-report noise evaluation.", size=14, color=TEAL, bold=True, valign=MSO_ANCHOR.MIDDLE)

    set_notes(s4, "RL-based conversational recommenders like CRM, EAR, and CPR require historical logs to train their dialogue policy. QSBPS introduced Bayesian entropy querying for product search, but without prerequisite dependencies. EduAL-KG extends exact Expected Information Gain to a prerequisite DAG and works from turn zero with zero training logs.")

    # ------------------------------------------------------------------
    # SLIDE 5 — EduAL-KG Architecture (4-Stage Loop)
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_chrome(s5, "EduAL-KG Architecture: 4-Stage Closed Loop", "Methodology", 5, TOTAL, "Mohati Ahmed", "2:50–3:50")

    stages = [
        ("STAGE 1", "Intent Extraction", "Clause-aware negation parser (“basic Python, no SQL”) maps text → belief state bₜ.", BLUE),
        ("STAGE 2", "Hybrid Scoring", "Scores all 60 courses on readiness, ZPD novelty, domain, attributes & TF-IDF.", TEAL),
        ("STAGE 3", "Exact EIG Query", "Computes expected entropy drop for every candidate probe; picks argmax.", RGBColor(0x4F, 0x46, 0xE5)),
        ("STAGE 4", "DAG Propagation", "Updates ancestors (if known) & descendants (if missing) asymmetrically.", AMBER),
    ]
    sw = Inches(2.74)
    gap = Inches(0.35)
    for i, (tag, head, desc, col) in enumerate(stages):
        sx = Inches(0.65) + i * (sw + gap)
        sy = Inches(1.85)
        add_rect(s5, sx, sy, sw, Inches(2.55), fill=CARD, line=BORDER, radius=True)
        add_rect(s5, sx, sy, sw, Inches(0.46), fill=col, line=None)
        add_text(s5, sx, sy, sw, Inches(0.46), tag, size=11, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_text(s5, sx + Inches(0.20), sy + Inches(0.62), sw - Inches(0.40), Inches(0.40), head, size=18, color=NAVY, bold=True)
        add_text(s5, sx + Inches(0.20), sy + Inches(1.08), sw - Inches(0.40), Inches(1.25), desc, size=13.5, color=SLATE, line_spacing=1.25)
        if i < 3:
            ax = sx + sw + Inches(0.05)
            arr = s5.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, ax, sy + Inches(1.12), Inches(0.25), Inches(0.30))
            arr.fill.solid()
            arr.fill.fore_color.rgb = BLUE
            arr.line.fill.background()

    # Loop-back bar
    add_rect(s5, Inches(0.65), Inches(4.65), Inches(12.03), Inches(0.46), fill=BLUE_LIGHT, line=BLUE_BORDER, radius=True)
    add_text(s5, Inches(0.65), Inches(4.65), Inches(12.03), Inches(0.46), "↺   Iterate for budget T = 6 turns (or stop early on diminishing information gain)  →  Recommend Top-K Courses + Bridge Suggestions", size=13, color=BLUE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # DAG propagation example
    add_rect(s5, Inches(0.65), Inches(5.38), Inches(12.03), Inches(1.30), fill=WHITE, line=BORDER, radius=True)
    add_text(s5, Inches(0.95), Inches(5.54), Inches(11.4), Inches(0.30), "CONCRETE DAG PROPAGATION EXAMPLE", size=10, color=TEAL, bold=True)
    add_text(s5, Inches(0.95), Inches(5.88), Inches(11.4), Inches(0.65), "Learner answers “No” to SQL  →  Belief drops asymmetrically (ρ = 0.78) across downstream concepts: Databases, ETL Pipelines, and Data Warehousing — gaining far more signal per turn than independent slot-filling.", size=15, color=NAVY_SOFT, line_spacing=1.25)

    set_notes(s5, "Our design deliberately decouples language from decision-making. Every user answer updates a structured belief state b_t. Because concepts sit in a directed prerequisite DAG, answering one question propagates logically upward if known, or downward if unknown — giving us much more signal per turn.")

    # ------------------------------------------------------------------
    # SLIDE 6 — Core Math: Hybrid Score & Exact EIG
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_chrome(s6, "Core Math: Hybrid Score & Exact EIG", "Formulation", 6, TOTAL, "En-naqadi Anas", "3:50–4:50")

    eq_cards = [
        ("1. Hybrid Pedagogical Utility",
         "U_hyb = 0.30 R + 0.16 Z + 0.24 D + 0.14 A + 0.12 S + 0.04 Q",
         "Readiness · ZPD Novelty · Domain · Attributes · TF-IDF · Quality  (fixed for all policies)",
         NAVY_SOFT, BLUE),
        ("2. Boltzmann Posterior & Entropy  (τ = 0.14)",
         "Pₜ(c | bₜ) ∝ exp(U_hyb / τ)      H(Pₜ) = − ∑ Pₜ(c) log₂ Pₜ(c)",
         "Measures uncertainty across all 60 courses from the current belief state",
         NAVY_SOFT, TEAL),
        ("3. Exact Expected Information Gain  (AL-EIG)",
         "EIG(q) = H(Pₜ) − ∑ P(y | bₜ, q) · H(P_{t+1})",
         "Vectorized in NumPy — picks the single query maximizing expected entropy drop",
         BLUE, BLUE),
        ("4. Risk-Weighted Variant  (AL-PEIG, λ = 0.32)",
         "PEIG(q) = EIG(q) + λ · ΔRisk(q)",
         "Tests whether adding a prerequisite drop-out risk bonus helps early querying",
         AMBER, AMBER),
    ]
    for i, (lbl, eq, desc, eq_col, bar_col) in enumerate(eq_cards):
        yy = Inches(1.50 + i * 1.33)
        add_rect(s6, Inches(0.65), yy, Inches(12.03), Inches(1.16), fill=CARD, line=BORDER, radius=True)
        add_rect(s6, Inches(0.65), yy, Inches(0.10), Inches(1.16), fill=bar_col, line=None)
        add_text(s6, Inches(0.98), yy + Inches(0.12), Inches(11.3), Inches(0.26), lbl, size=11.5, color=MUTED, bold=True)
        add_text(s6, Inches(0.98), yy + Inches(0.40), Inches(11.3), Inches(0.38), eq, size=18, color=eq_col, bold=True, font_name="Consolas")
        add_text(s6, Inches(0.98), yy + Inches(0.82), Inches(11.3), Inches(0.26), desc, size=12, color=SLATE)

    set_notes(s6, "Hand-off to En-naqadi Anas. The hybrid score balances prerequisite readiness (blending mean and minimum prerequisite mastery so a single missing bottleneck hurts), ZPD novelty, domain, attributes, and TF-IDF similarity. We convert utilities into a Boltzmann posterior, measure uncertainty with Shannon entropy, and choose the question maximizing exact expected entropy drop.")

    # ------------------------------------------------------------------
    # SLIDE 7 — Experimental Setup
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_chrome(s7, "Experimental Setup: EduPath-KG Benchmark", "Evaluation Protocol", 7, TOTAL, "En-naqadi Anas", "4:50–5:35")

    stats = [
        ("60", "Courses\n6 domains", BLUE),
        ("42", "Concepts\n5-tier DAG", TEAL),
        ("150", "Learners\nseed 2026", NAVY_SOFT),
        ("T = 6", "Query Budget\n5% default noise", AMBER),
    ]
    for i, (big, sub, col) in enumerate(stats):
        sx = Inches(0.65 + i * 3.07)
        add_rect(s7, sx, Inches(1.55), Inches(2.82), Inches(1.42), fill=CARD, line=BORDER, radius=True)
        add_rect(s7, sx, Inches(1.55), Inches(2.82), Inches(0.08), fill=col, line=None)
        add_text(s7, sx, Inches(1.75), Inches(2.82), Inches(0.55), big, size=32, color=col, bold=True, align=PP_ALIGN.CENTER)
        add_text(s7, sx, Inches(2.33), Inches(2.82), Inches(0.52), sub, size=12.5, color=SLATE, align=PP_ALIGN.CENTER)

    add_rect(s7, Inches(0.65), Inches(3.28), Inches(5.85), Inches(3.38), fill=CARD, line=BORDER, radius=True)
    add_text(s7, Inches(0.95), Inches(3.52), Inches(5.2), Inches(0.36), "Learner & Ground Truth", size=18, color=NAVY, bold=True)
    add_bullets(s7, Inches(0.95), Inches(4.06), Inches(5.25), Inches(2.35), [
        ("Schemas:", "MOOCCubeX DAG + ITM-Rec attributes."),
        ("Archetypes:", "42% novice · 38% inter. · 20% exp."),
        ("Vague starts:", "55% omit the target domain."),
        ("Strict Hit@1:", "Matches the single optimal course."),
        ("Missing prereq:", "×0.45 ground-truth penalty."),
    ], size=15, space_after=13, line_spacing=1.20)

    add_rect(s7, Inches(6.83), Inches(3.28), Inches(5.85), Inches(3.38), fill=CARD, line=BORDER, radius=True)
    add_text(s7, Inches(7.13), Inches(3.52), Inches(5.2), Inches(0.36), "Policies & Reproducibility", size=18, color=NAVY, bold=True)
    add_bullets(s7, Inches(7.13), Inches(4.06), Inches(5.25), Inches(2.35), [
        ("Baselines:", "Passive · Random · Static · Greedy LLM."),
        ("Ours:", "AL-EIG (λ = 0)  vs.  AL-PEIG (λ = 0.32)."),
        ("Stats:", "800 bootstrap CIs + Wilcoxon tests."),
        ("Seed:", "PYTHONHASHSEED = 0  ·  seed = 2026."),
        ("Runtime:", "~99 s offline (httpx==0.29.0 pinned)."),
    ], size=15, space_after=13, line_spacing=1.20)

    set_notes(s7, "To ensure zero data leakage and full reproducibility, we evaluate 150 simulated cold-start learners whose true mastery is sampled topologically along the DAG. Ground-truth utility heavily penalizes missing hard prerequisites. All code, seeds, and JSON outputs are reproducible offline in ~99 seconds with PYTHONHASHSEED=0.")

    # ------------------------------------------------------------------
    # SLIDE 8 — RQ2 Main Results
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_chrome(s8, "RQ2 Main Results: Hybrid Engine (T = 6, 5% Noise)", "Empirical Results", 8, TOTAL, "En-naqadi Anas", "5:35–6:45")

    kpis8 = [
        ("0.7635", "NDCG@5  (+120.9% vs. Passive)", BLUE),
        ("0.6556", "MRR  (+135.5% vs. Passive)", TEAL),
        ("49.3%", "Strict Hit@1  (from 12.0%)", RGBColor(0x05, 0x96, 0x69)),
        ("0.928", "Oracle Utility Ratio  (from 0.656)", NAVY),
    ]
    for i, (val, sub, col) in enumerate(kpis8):
        kx = Inches(0.65 + i * 3.07)
        add_rect(s8, kx, Inches(1.42), Inches(2.82), Inches(0.95), fill=BLUE_LIGHT if i == 0 else CARD, line=BLUE_BORDER if i == 0 else BORDER, radius=True)
        add_text(s8, kx, Inches(1.50), Inches(2.82), Inches(0.45), val, size=24, color=col, bold=True, align=PP_ALIGN.CENTER)
        add_text(s8, kx, Inches(1.98), Inches(2.82), Inches(0.30), sub, size=10.5, color=SLATE, bold=True, align=PP_ALIGN.CENTER)

    add_picture_fit(s8, FIG_DIR / "fig1_rq2_final_metrics.png", Inches(0.65), Inches(2.55), Inches(7.75), Inches(4.25), border=True)

    add_rect(s8, Inches(8.62), Inches(2.55), Inches(4.06), Inches(4.25), fill=CARD, line=BORDER, radius=True)
    add_text(s8, Inches(8.88), Inches(2.75), Inches(3.55), Inches(0.36), "Key Statistical Takeaways", size=16.5, color=NAVY, bold=True)
    add_bullets(s8, Inches(8.88), Inches(3.22), Inches(3.55), Inches(3.40), [
        ("vs. Passive:", "Massive gains on NDCG@5 (+0.4179, p=5.4e−21, d=1.201), MRR (+0.3772), Hit@1 (+37.3 pp)."),
        ("vs. Random:", "Large gains across every metric (NDCG@5 +0.3058, p=1.1e−15)."),
        ("vs. Static:", "Matches NDCG@5 (p=0.876; Static higher Hit@5), wins strict Hit@1 (+16.7 pp, p=0.002), MRR (p=0.010), U-Ratio (p=0.001)."),
        ("vs. Greedy LLM:", "Modest advantage on NDCG@5 (+0.0480, uncorrected p=0.021); non-significant on MRR & Hit@1."),
    ], size=12.5, space_after=10, line_spacing=1.20)

    set_notes(s8, "This is our core RQ2 result. Just 6 active-learning questions more than double NDCG@5 and MRR compared to passive cold-start, reaching 92.8% of the oracle optimal course's utility. Compared to static onboarding, AL-EIG wins significantly on strict Hit@1, MRR, and Utility Ratio. Against the greedy LLM heuristic, we observe a modest advantage on NDCG@5 (+0.0480, uncorrected p=0.021) — we are careful not to over-claim significance there given multiple comparisons.")

    # ------------------------------------------------------------------
    # SLIDE 9 — Query Budget Curves & AL-PEIG Lesson
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_chrome(s9, "Query Budget Curves & The AL-PEIG Negative Finding", "Turn-by-Turn Dynamics", 9, TOTAL, "En-naqadi Anas", "6:45–7:35")

    add_picture_fit(s9, FIG_DIR / "fig2_rq2_ranking_curves.png", Inches(0.65), Inches(1.52), Inches(8.15), Inches(5.15), border=True)

    add_rect(s9, Inches(9.05), Inches(1.52), Inches(3.63), Inches(2.25), fill=BLUE_LIGHT, line=BLUE_BORDER, radius=True)
    add_text(s9, Inches(9.30), Inches(1.72), Inches(3.15), Inches(0.36), "Early-Turn Efficiency", size=16, color=BLUE, bold=True)
    add_bullets(s9, Inches(9.30), Inches(2.15), Inches(3.15), Inches(1.45), [
        ("Turn 1 jump:", "Informed active policies separate sharply from passive & random immediately."),
        ("Top MRR:", "AL-EIG sustains the highest MRR through turn 6."),
    ], size=13, space_after=8)

    add_rect(s9, Inches(9.05), Inches(4.02), Inches(3.63), Inches(2.65), fill=AMBER_LIGHT, line=RGBColor(0xFD, 0xE6, 0x8A), radius=True)
    add_text(s9, Inches(9.30), Inches(4.22), Inches(3.15), Inches(0.36), "⚠  Why AL-PEIG Hurt", size=16, color=AMBER, bold=True)
    add_bullets(s9, Inches(9.30), Inches(4.65), Inches(3.15), Inches(1.85), [
        ("Over-weighting risk:", "With λ = 0.32, raw ΔRisk rivals EIG in magnitude."),
        ("Premature probing:", "Asks prerequisite skills before disambiguating the target domain."),
        ("Measured cost:", "−0.0620 NDCG@5 (p=0.023) and −0.0886 MRR (p=0.010) vs. pure AL-EIG."),
    ], size=12.5, space_after=8, bullet_color=AMBER)

    set_notes(s9, "Looking turn by turn, proactive querying delivers massive gains right away. One very interesting negative finding is that AL-PEIG with lambda = 0.32 actually hurt ranking quality compared to pure AL-EIG — because a heavy risk bonus distracts the agent into probing prerequisite skills before it even knows which domain the learner wants.")

    # ------------------------------------------------------------------
    # SLIDE 10 — Robustness to Self-Report Noise
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    add_chrome(s10, "Robustness to Self-Report Noise (η = 0%–25%)", "Noise Ablation", 10, TOTAL, "En-naqadi Anas", "7:35–8:30")

    add_picture_fit(s10, FIG_DIR / "fig3_rq2_noise_robustness.png", Inches(0.65), Inches(1.52), Inches(8.15), Inches(5.15), border=True)

    regime_cards = [
        ("η = 0%  (Clean)", "AL-EIG: 0.810 NDCG@5\n0.707 MRR  ·  0.540 Hit@1", TEAL_LIGHT, RGBColor(0x99, 0xF6, 0xE4), TEAL),
        ("η = 15%  (Moderate)", "AL-EIG: 0.696 NDCG@5\n0.617 MRR  (+0.071 vs. Static)", BLUE_LIGHT, BLUE_BORDER, BLUE),
        ("η = 25%  (Extreme)", "Static edges NDCG@5\n(0.615 vs. 0.606; Hit@1 = 0.220)", AMBER_LIGHT, RGBColor(0xFD, 0xE6, 0x8A), AMBER),
    ]
    for i, (head, body, bgc, bdc, tc) in enumerate(regime_cards):
        yy = Inches(1.52 + i * 1.38)
        add_rect(s10, Inches(9.05), yy, Inches(3.63), Inches(1.18), fill=bgc, line=bdc, radius=True)
        add_text(s10, Inches(9.30), yy + Inches(0.16), Inches(3.15), Inches(0.32), head, size=14.5, color=tc, bold=True)
        add_text(s10, Inches(9.30), yy + Inches(0.50), Inches(3.15), Inches(0.58), body, size=12.5, color=NAVY_SOFT, line_spacing=1.22)

    add_rect(s10, Inches(9.05), Inches(5.68), Inches(3.63), Inches(0.99), fill=NAVY, line=None, radius=True)
    add_text(s10, Inches(9.28), Inches(5.78), Inches(3.2), Inches(0.79), "Takeaway: AL-EIG leads across all realistic noise regimes (0%–15%).", size=13, color=WHITE, bold=True, valign=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)

    set_notes(s10, "Real learners sometimes overestimate or underestimate what they know. When we inject up to 15% random slip/guess noise, AL-EIG remains clearly on top on both NDCG@5 and MRR. Only when 1 in 4 answers is completely inverted does rigid static questioning slightly edge it on NDCG@5 — exactly what Bayesian active learning theory predicts.")

    # ------------------------------------------------------------------
    # SLIDE 11 — Live Prototype & Implementation
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_chrome(s11, "Live Prototype: 100% Local Full-Stack Web App", "Implementation", 11, TOTAL, "Mohati Ahmed", "8:30–9:25")

    shots = [
        ("ui_live_recommender.png", "1. Live Recommender", "Entropy gauge, next-query EIG table, prerequisite gap badges & bridge courses"),
        ("ui_dag_explorer.png", "2. Prerequisite DAG Explorer", "42 concepts × 5 tiers colored by live propagated mastery beliefs"),
        ("ui_eval_dashboard.png", "3. RQ2 Evaluation Lab", "Live Monte Carlo charts & KPIs (0.7635 NDCG@5, 49.3% Hit@1, 99.31s)"),
    ]
    cw = Inches(3.84)
    cgap = Inches(0.255)
    for i, (fname, title, cap) in enumerate(shots):
        cx = Inches(0.65) + i * (cw + cgap)
        add_rect(s11, cx, Inches(1.55), cw, Inches(4.45), fill=CARD, line=BORDER, radius=True)
        add_picture_fit(s11, FIG_DIR / fname, cx + Inches(0.10), Inches(1.68), cw - Inches(0.20), Inches(3.15), border=True)
        add_text(s11, cx + Inches(0.18), Inches(4.96), cw - Inches(0.36), Inches(0.34), title, size=14.5, color=NAVY, bold=True)
        add_text(s11, cx + Inches(0.18), Inches(5.30), cw - Inches(0.36), Inches(0.62), cap, size=11.5, color=SLATE, line_spacing=1.20)

    add_rect(s11, Inches(0.65), Inches(6.22), Inches(12.03), Inches(0.54), fill=BLUE_LIGHT, line=BLUE_BORDER, radius=True)
    add_text(s11, Inches(0.65), Inches(6.22), Inches(12.03), Inches(0.54), "Stack:  FastAPI + NumPy + scikit-learn  ·  React + TypeScript + Vite + Recharts  ·  Zero external API keys required", size=13, color=BLUE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    set_notes(s11, "Hand-off back to Mohati Ahmed. To prove practicality, we built a full-stack web testbed running completely offline. On the left is the live conversational recommender showing entropy and candidate EIG scores at each turn; in the middle is our interactive 42-concept DAG updated live as you answer; and on the right is the RQ2 Evaluation Lab reproducing every figure directly from our benchmark JSON.")

    # ------------------------------------------------------------------
    # SLIDE 12 — Conclusion, Limitations & Perspectives
    # ------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_chrome(s12, "Conclusion, Limitations & Future Perspectives", "Wrap-Up", 12, TOTAL, "Both", "9:25–10:00")

    add_rect(s12, Inches(0.65), Inches(1.52), Inches(12.03), Inches(1.38), fill=NAVY, line=None, radius=True)
    add_text(s12, Inches(0.95), Inches(1.68), Inches(11.4), Inches(0.28), "ANSWER TO RQ2", size=11, color=RGBColor(0x60, 0xA5, 0xFA), bold=True)
    add_text(
        s12, Inches(0.95), Inches(1.98), Inches(11.4), Inches(0.76),
        "Exact EIG active learning (AL-EIG) more than doubles cold-start ranking quality vs. passive (NDCG@5: +120.9%, MRR: +135.5%, strict Hit@1: 12.0% → 49.3%, U-Ratio: 92.8%) and remains the strongest policy up to 15% self-report noise — with zero training logs.",
        size=15.5, color=WHITE, bold=False, line_spacing=1.22
    )

    add_rect(s12, Inches(0.65), Inches(3.20), Inches(5.85), Inches(2.50), fill=AMBER_LIGHT, line=RGBColor(0xFD, 0xE6, 0x8A), radius=True)
    add_text(s12, Inches(0.95), Inches(3.40), Inches(5.2), Inches(0.36), "Limitations", size=18, color=AMBER, bold=True)
    add_bullets(s12, Inches(0.95), Inches(3.86), Inches(5.25), Inches(1.65), [
        ("Catalog scale:", "60 simulated courses vs. thousands in production MOOCs."),
        ("Symmetric noise:", "Real learners exhibit asymmetric overconfidence (Dunning–Kruger) bias."),
        ("Offline evaluation:", "No human user study yet on perceived effort & trust."),
    ], size=14, space_after=10, bullet_color=AMBER)

    add_rect(s12, Inches(6.83), Inches(3.20), Inches(5.85), Inches(2.50), fill=TEAL_LIGHT, line=RGBColor(0x99, 0xF6, 0xE4), radius=True)
    add_text(s12, Inches(7.13), Inches(3.40), Inches(5.2), Inches(0.36), "Future Perspectives", size=18, color=TEAL, bold=True)
    add_bullets(s12, Inches(7.13), Inches(3.86), Inches(5.25), Inches(1.65), [
        ("MOOCCubeX scale:", "Approximate EIG subsampling over thousands of courses."),
        ("Micro-diagnostics:", "Quick quiz items + BKT to counter self-report bias."),
        ("User study:", "Controlled evaluation of cognitive load, trust & completion."),
    ], size=14, space_after=10, bullet_color=TEAL)

    add_rect(s12, Inches(0.65), Inches(5.98), Inches(12.03), Inches(0.78), fill=BLUE_LIGHT, line=BLUE_BORDER, radius=True)
    add_text(s12, Inches(0.95), Inches(6.08), Inches(6.5), Inches(0.58), "Thank you for your attention!   Questions?", size=21, color=NAVY, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_text(s12, Inches(7.30), Inches(6.08), Inches(5.1), Inches(0.58), "github.com/ahmedmoha92/active-learning-course-recsys", size=12, color=BLUE, bold=True, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE, font_name="Consolas")

    set_notes(s12, "To conclude: in a complete cold-start setting, exact Expected Information Gain solves the core RQ2 challenge — delivering massive ranking gains with zero training logs and strong robustness up to 15% self-report noise. Next steps include scaling to real MOOCCubeX logs, modeling overconfidence bias with micro-quizzes, and running a human user study. Thank you for your attention — we're happy to take your questions!")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    print(f"Saved {OUT_PATH} ({len(prs.slides)} slides, {OUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_deck()
