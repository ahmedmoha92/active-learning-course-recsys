"""Génère une présentation PowerPoint 16:9 de 12 diapositives en français pour EduAL-KG (RQ2).

Exécution :
    uv run --with python-pptx --with pillow python presentation/build_pptx_fr.py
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
OUT_PATH = ROOT / "presentation" / "EduAL-KG_RQ2_Presentation_FR.pptx"

# Palette — bleu nuit académique + bleu royal + sarcelle
NAVY = RGBColor(0x0F, 0x17, 0x2A)
NAVY_SOFT = RGBColor(0x1E, 0x29, 0x3B)
BLUE = RGBColor(0x25, 0x63, 0xEB)
BLUE_LIGHT = RGBColor(0xEF, 0xF6, 0xFF)
BLUE_BORDER = RGBColor(0xBF, 0xDB, 0xFE)
TEAL = RGBColor(0x0D, 0x94, 0x88)
TEAL_LIGHT = RGBColor(0xF0, 0xFD, 0xFA)
AMBER = RGBColor(0xD9, 0x77, 0x06)
AMBER_LIGHT = RGBColor(0xFF, 0xFB, 0xEB)
RED_SOFT = RGBColor(0xFE, 0xF2, 0xF2)
RED = RGBColor(0xDC, 0x26, 0x26)
SLATE = RGBColor(0x47, 0x55, 0x69)
MUTED = RGBColor(0x64, 0x74, 0x8B)
BORDER = RGBColor(0xE2, 0xE8, 0xF0)
CARD = RGBColor(0xF8, 0xFA, 0xFC)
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
    add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(0.08), fill=BLUE, line=None)
    add_text(slide, Inches(0.65), Inches(0.28), Inches(7.5), Inches(0.32), section.upper(), size=11, color=BLUE, bold=True)
    pill_text = f"{speaker}  ·  {timing}"
    add_rect(slide, Inches(9.35), Inches(0.24), Inches(3.33), Inches(0.34), fill=BLUE_LIGHT, line=BLUE_BORDER, radius=True, line_pt=0.75)
    add_text(slide, Inches(9.35), Inches(0.24), Inches(3.33), Inches(0.34), pill_text, size=10, color=BLUE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_text(slide, Inches(0.65), Inches(0.56), Inches(12.0), Inches(0.62), title, size=27, color=NAVY, bold=True, font_name=FONT_HEAD)
    add_rect(slide, Inches(0.65), Inches(1.22), Inches(12.03), Inches(0.02), fill=BORDER, line=None)
    add_rect(slide, Inches(0.65), Inches(7.00), Inches(12.03), Inches(0.015), fill=BORDER, line=None)
    add_text(slide, Inches(0.65), Inches(7.06), Inches(9.5), Inches(0.30), "EduAL-KG (RQ2)  ·  Université Cadi Ayyad  ·  Mohati Ahmed & En-Naqadi Anas", size=10, color=MUTED)
    add_text(slide, Inches(11.30), Inches(7.06), Inches(1.38), Inches(0.30), f"{slide_num} / {total}", size=10, color=MUTED, bold=True, align=PP_ALIGN.RIGHT)


def set_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


def build_deck():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]
    TOTAL = 12

    # ------------------------------------------------------------------
    # SLIDE 1 — Titre & Équipe
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, NAVY)
    add_rect(s1, Inches(10.15), Inches(0), Inches(3.183), SLIDE_H, fill=NAVY_SOFT, line=None)
    add_rect(s1, Inches(0), Inches(0), Inches(0.14), SLIDE_H, fill=BLUE, line=None)
    add_rect(s1, Inches(10.15), Inches(0), Inches(0.05), SLIDE_H, fill=TEAL, line=None)

    add_rect(s1, Inches(0.90), Inches(1.05), Inches(4.55), Inches(0.42), fill=RGBColor(0x1D, 0x4E, 0xD8), line=None, radius=True)
    add_text(s1, Inches(0.90), Inches(1.05), Inches(4.55), Inches(0.42), "SYSTÈMES DE RECOMMANDATION  ·  FOCUS RQ2", size=11, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_text(
        s1, Inches(0.90), Inches(1.78), Inches(8.6), Inches(2.15),
        "Questionnement Pédagogique Proactif\npour la Recommandation Éducative\nen Démarrage à Froid",
        size=36, color=WHITE, bold=True, line_spacing=1.20, font_name=FONT_HEAD
    )
    add_text(
        s1, Inches(0.90), Inches(4.32), Inches(8.4), Inches(0.55),
        "Qualité de classement & robustesse au bruit déclaratif  ·  EduAL-KG",
        size=18, color=RGBColor(0x93, 0xC5, 0xFD)
    )

    add_rect(s1, Inches(0.90), Inches(5.12), Inches(2.0), Inches(0.045), fill=TEAL, line=None)
    add_text(s1, Inches(0.90), Inches(5.40), Inches(8.5), Inches(0.42), "Mohati Ahmed   &   En-Naqadi Anas", size=18, color=WHITE, bold=True)
    add_text(s1, Inches(0.90), Inches(5.88), Inches(8.5), Inches(0.36), "Université Cadi Ayyad, Marrakech, Maroc", size=14, color=RGBColor(0xCB, 0xD5, 0xE1))
    add_text(s1, Inches(0.90), Inches(6.36), Inches(8.8), Inches(0.34), "a.mohati1193@uca.ac.ma  ·  a.ennaqadi5021@uca.ac.ma", size=12, color=RGBColor(0x94, 0xA3, 0xB8), font_name="Consolas")

    kpis = [
        ("+120,9 %", "NDCG@5 vs. Passif", TEAL),
        ("+135,5 %", "MRR vs. Passif", RGBColor(0x60, 0xA5, 0xFA)),
        ("49,3 %", "Hit@1 strict (de 12 %)", RGBColor(0x34, 0xD3, 0x99)),
        ("0–15 %", "Bruit où AL-EIG domine", RGBColor(0x93, 0xC5, 0xFD)),
    ]
    for i, (val, lbl, col) in enumerate(kpis):
        yy = Inches(1.25 + i * 1.32)
        add_text(s1, Inches(10.55), yy, Inches(2.4), Inches(0.58), val, size=31, color=col, bold=True)
        add_text(s1, Inches(10.55), yy + Inches(0.58), Inches(2.4), Inches(0.34), lbl, size=12, color=RGBColor(0xCB, 0xD5, 0xE1))

    set_notes(s1, "Bonjour à tous. Je suis Mohati Ahmed, accompagné d'En-Naqadi Anas. Notre projet EduAL-KG étudie comment le questionnement actif résout le démarrage à froid complet en recommandation de cours — strictement centré sur la question RQ2 : qualité de classement et robustesse au bruit des auto-évaluations.")

    # ------------------------------------------------------------------
    # SLIDE 2 — Contexte & Démarrage à Froid
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_chrome(s2, "Contexte & Démarrage à Froid Complet", "Motivation", 2, TOTAL, "Mohati Ahmed", "0:30–1:20")

    add_rect(s2, Inches(0.65), Inches(1.55), Inches(7.15), Inches(2.45), fill=CARD, line=BORDER, radius=True)
    add_text(s2, Inches(0.95), Inches(1.78), Inches(6.6), Inches(0.40), "Spécificité de l’éducation", size=19, color=NAVY, bold=True)
    add_bullets(s2, Inches(0.95), Inches(2.30), Inches(6.55), Inches(1.50), [
        ("Orientation, pas pénurie :", "Adapter le niveau plutôt que la popularité."),
        ("Prérequis stricts :", "Manquer SQL/Python provoque l’abandon."),
        ("Démarrage à froid total :", "Zéro inscription, clic ou historique de quiz."),
    ], size=16, space_after=14, line_spacing=1.22)

    add_rect(s2, Inches(0.65), Inches(4.28), Inches(7.15), Inches(1.40), fill=BLUE_LIGHT, line=BLUE_BORDER, radius=True)
    add_text(s2, Inches(0.95), Inches(4.46), Inches(6.6), Inches(0.28), "REQUÊTE INITIALE AMBIGUË", size=10, color=BLUE, bold=True)
    add_text(s2, Inches(0.95), Inches(4.82), Inches(6.55), Inches(0.68), "« Je veux apprendre le data engineering ;\nje maîtrise Python de base, mais pas SQL. »", size=18.5, color=NAVY, italic=True, bold=True, line_spacing=1.22)

    add_rect(s2, Inches(8.15), Inches(1.55), Inches(4.53), Inches(2.05), fill=RED_SOFT, line=RGBColor(0xFE, 0xCA, 0xCA), radius=True)
    add_text(s2, Inches(8.45), Inches(1.80), Inches(4.0), Inches(0.38), "✗  RecSys passifs", size=18, color=RED, bold=True)
    add_text(s2, Inches(8.45), Inches(2.32), Inches(3.95), Inches(1.00), "Devinent à l’aveugle.\nNe peuvent pas sonder les prérequis.", size=15, color=NAVY_SOFT, line_spacing=1.35)

    add_rect(s2, Inches(8.15), Inches(3.90), Inches(4.53), Inches(2.05), fill=AMBER_LIGHT, line=RGBColor(0xFD, 0xE6, 0x8A), radius=True)
    add_text(s2, Inches(8.45), Inches(4.15), Inches(4.0), Inches(0.38), "⚠  LLM zero-shot", size=18, color=AMBER, bold=True)
    add_text(s2, Inches(8.45), Inches(4.67), Inches(3.95), Inches(1.00), "Dialogue fluide, mais aucun critère\nformel pour choisir la meilleure question.", size=15, color=NAVY_SOFT, line_spacing=1.35)

    add_rect(s2, Inches(0.65), Inches(5.96), Inches(7.15), Inches(0.76), fill=TEAL_LIGHT, line=RGBColor(0x99, 0xF6, 0xE4), radius=True)
    add_text(s2, Inches(0.95), Inches(6.02), Inches(6.6), Inches(0.64), "✓  Objectif : séparer le langage du questionnement mathématique.", size=15, color=TEAL, bold=True, valign=MSO_ANCHOR.MIDDLE)

    set_notes(s2, "Sur les plateformes MOOC, la difficulté n'est pas de trouver des cours, mais de choisir le bon niveau. Contrairement au cinéma, les cours ont des chaînes strictes de prérequis. Les systèmes passifs devinent à l'aveugle, tandis que les LLM posent des questions heuristiques sans garantie mathématique de réduire l'incertitude.")

    # ------------------------------------------------------------------
    # SLIDE 3 — Question de Recherche (RQ2) & Contributions
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_chrome(s3, "Question de Recherche (RQ2) & Contributions", "Objectifs", 3, TOTAL, "Mohati Ahmed", "1:20–2:00")

    add_rect(s3, Inches(0.65), Inches(1.55), Inches(12.03), Inches(1.48), fill=NAVY, line=None, radius=True)
    add_text(s3, Inches(0.95), Inches(1.76), Inches(11.4), Inches(0.28), "QUESTION DE RECHERCHE 2 (RQ2)", size=11, color=RGBColor(0x93, 0xC5, 0xFD), bold=True)
    add_text(
        s3, Inches(0.95), Inches(2.12), Inches(11.4), Inches(0.70),
        "« Dans quelle mesure le questionnement pédagogique proactif améliore-t-il le classement à froid — et quelle est sa robustesse au bruit déclaratif ? »",
        size=18.5, color=WHITE, italic=True, line_spacing=1.28
    )

    cards = [
        ("01", "Boucle EduAL-KG", "Parseur d’intention + DAG de prérequis + EIG exact.", BLUE),
        ("02", "Benchmark RQ2", "N = 150 apprenants, 6 politiques, Hit@1 strict & Wilcoxon.", TEAL),
        ("03", "Ablation de bruit", "Bruit symétrique η ∈ {0 %, 5 %, 8 %, 15 %, 25 %}.", AMBER),
        ("04", "Application web", "Prototype local FastAPI + React avec télémétrie en direct.", NAVY_SOFT),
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

    set_notes(s3, "Pour évaluer RQ2 rigoureusement, nous gardons le moteur de scoring hybride constant et ne faisons varier que deux facteurs : la politique de sélection des questions et le taux de bruit déclaratif êta.")

    # ------------------------------------------------------------------
    # SLIDE 4 — Positionnement vs. État de l'art
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_chrome(s4, "Positionnement par Rapport à l’État de l’Art", "Revue de littérature", 4, TOTAL, "Mohati Ahmed", "2:00–2:50")

    rows = [
        ["Approche", "Paradigme", "Critère de requête", "Logs requis ?", "DAG prérequis", "Éval. bruit"],
        ["RecSys statiques (CF / MF)", "Passif", "Aucun", "Oui (matrice)", "Rarement", "Non"],
        ["CRM (Sun & Zhang, 2018)", "Actif (RL)", "Récompense RL", "Oui (logs RL)", "Non", "Non"],
        ["EAR / CPR (Lei et al., 2020)", "Actif (RL + KG)", "Raisonnement KG", "Oui (graphe)", "KG générique", "Non"],
        ["QSBPS (Zou & Kanoulas, 2019)", "Bayésien", "Entropie / EIG exact", "Non (zéro log)", "Non", "Non"],
        ["LLM zero-shot (He et al., 2023)", "CRS prompté", "Heuristique", "Non (zero-shot)", "Non", "Non"],
        ["EduAL-KG (Notre)", "Boucle active", "EIG exact + DAG", "Non (tour 0)", "Oui (42 nœuds)", "Oui (0–25 %)"],
    ]
    tbl_shape = s4.shapes.add_table(len(rows), 6, Inches(0.65), Inches(1.62), Inches(12.03), Inches(4.25))
    tbl = tbl_shape.table
    col_widths = [Inches(2.85), Inches(1.75), Inches(2.05), Inches(1.95), Inches(1.88), Inches(1.55)]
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
    add_text(s4, Inches(0.95), Inches(6.14), Inches(11.4), Inches(0.56), "Apport clé : EduAL-KG étend l’EIG bayésien exact (QSBPS) à la propagation sur un DAG de prérequis, sans logs d’entraînement et avec test de bruit 0–25 %.", size=14, color=TEAL, bold=True, valign=MSO_ANCHOR.MIDDLE)

    set_notes(s4, "Les approches RL comme CRM, EAR et CPR exigent des logs historiques pour entraîner leur politique de dialogue. QSBPS utilise l'entropie bayésienne mais sans graphe de prérequis. EduAL-KG étend l'EIG exact à un DAG pédagogique et fonctionne dès le tour zéro sans données d'entraînement.")

    # ------------------------------------------------------------------
    # SLIDE 5 — Architecture EduAL-KG
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_chrome(s5, "Architecture EduAL-KG : Boucle Fermée en 4 Étapes", "Méthodologie", 5, TOTAL, "Mohati Ahmed", "2:50–3:50")

    stages = [
        ("ÉTAPE 1", "Extraction d’intention", "Parseur de négation (« Python, pas SQL ») → état de croyance bₜ.", BLUE),
        ("ÉTAPE 2", "Scoring hybride", "Évalue les 60 cours (prérequis, ZPD, domaine, attributs, TF-IDF).", TEAL),
        ("ÉTAPE 3", "Sélection EIG exacte", "Calcule la baisse d’entropie attendue et choisit le maximum.", RGBColor(0x4F, 0x46, 0xE5)),
        ("ÉTAPE 4", "Propagation DAG", "Met à jour ancêtres (oui) et descendants (non) de façon asymétrique.", AMBER),
    ]
    sw = Inches(2.74)
    gap = Inches(0.35)
    for i, (tag, head, desc, col) in enumerate(stages):
        sx = Inches(0.65) + i * (sw + gap)
        sy = Inches(1.85)
        add_rect(s5, sx, sy, sw, Inches(2.55), fill=CARD, line=BORDER, radius=True)
        add_rect(s5, sx, sy, sw, Inches(0.46), fill=col, line=None)
        add_text(s5, sx, sy, sw, Inches(0.46), tag, size=11, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_text(s5, sx + Inches(0.20), sy + Inches(0.62), sw - Inches(0.40), Inches(0.40), head, size=17, color=NAVY, bold=True)
        add_text(s5, sx + Inches(0.20), sy + Inches(1.10), sw - Inches(0.40), Inches(1.22), desc, size=13.5, color=SLATE, line_spacing=1.25)
        if i < 3:
            ax = sx + sw + Inches(0.05)
            arr = s5.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, ax, sy + Inches(1.12), Inches(0.25), Inches(0.30))
            arr.fill.solid()
            arr.fill.fore_color.rgb = BLUE
            arr.line.fill.background()

    add_rect(s5, Inches(0.65), Inches(4.65), Inches(12.03), Inches(0.46), fill=BLUE_LIGHT, line=BLUE_BORDER, radius=True)
    add_text(s5, Inches(0.65), Inches(4.65), Inches(12.03), Inches(0.46), "↺   Itérer jusqu’à T = 6 tours (ou arrêt anticipé)  →  Recommander le Top-K + cours passerelles", size=13, color=BLUE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_rect(s5, Inches(0.65), Inches(5.38), Inches(12.03), Inches(1.30), fill=WHITE, line=BORDER, radius=True)
    add_text(s5, Inches(0.95), Inches(5.54), Inches(11.4), Inches(0.30), "EXEMPLE CONCRET DE PROPAGATION", size=10, color=TEAL, bold=True)
    add_text(s5, Inches(0.95), Inches(5.88), Inches(11.4), Inches(0.65), "L’apprenant répond « Non » à SQL  →  La croyance baisse (ρ = 0,78) sur les concepts dépendants : Bases de données, ETL et Entrepôts de données — bien plus d’information par question qu’un simple formulaire.", size=14.5, color=NAVY_SOFT, line_spacing=1.25)

    set_notes(s5, "Nous séparons volontairement le langage de la décision mathématique. Chaque réponse met à jour l'état de croyance b_t. Grâce au DAG de prérequis, une seule réponse se propage vers les ancêtres si maîtrisée, ou vers les descendants si non maîtrisée.")

    # ------------------------------------------------------------------
    # SLIDE 6 — Modèle mathématique
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_chrome(s6, "Modèle Mathématique : Score Hybride & EIG Exact", "Formulation", 6, TOTAL, "En-Naqadi Anas", "3:50–4:50")

    eq_cards = [
        ("1. Utilité pédagogique hybride",
         "U_hyb = 0.30 R + 0.16 Z + 0.24 D + 0.14 A + 0.12 S + 0.04 Q",
         "Prérequis · Nouveauté ZPD · Domaine · Attributs · TF-IDF · Qualité  (fixée pour toutes les politiques)",
         NAVY_SOFT, BLUE),
        ("2. Postérieur de Boltzmann & entropie  (τ = 0,14)",
         "Pₜ(c | bₜ) ∝ exp(U_hyb / τ)      H(Pₜ) = − ∑ Pₜ(c) log₂ Pₜ(c)",
         "Quantifie l’incertitude globale sur les 60 cours à l’instant t",
         NAVY_SOFT, TEAL),
        ("3. Gain d’information attendu exact  (AL-EIG)",
         "EIG(q) = H(Pₜ) − ∑ P(y | bₜ, q) · H(P_{t+1})",
         "Vectorisé en NumPy — choisit la question réduisant le plus l’entropie",
         BLUE, BLUE),
        ("4. Variante pondérée par le risque  (AL-PEIG, λ = 0,32)",
         "PEIG(q) = EIG(q) + λ · ΔRisk(q)",
         "Teste si un bonus de risque de décrochage améliore la sélection",
         AMBER, AMBER),
    ]
    for i, (lbl, eq, desc, eq_col, bar_col) in enumerate(eq_cards):
        yy = Inches(1.50 + i * 1.33)
        add_rect(s6, Inches(0.65), yy, Inches(12.03), Inches(1.16), fill=CARD, line=BORDER, radius=True)
        add_rect(s6, Inches(0.65), yy, Inches(0.10), Inches(1.16), fill=bar_col, line=None)
        add_text(s6, Inches(0.98), yy + Inches(0.12), Inches(11.3), Inches(0.26), lbl, size=11.5, color=MUTED, bold=True)
        add_text(s6, Inches(0.98), yy + Inches(0.40), Inches(11.3), Inches(0.38), eq, size=18, color=eq_col, bold=True, font_name="Consolas")
        add_text(s6, Inches(0.98), yy + Inches(0.82), Inches(11.3), Inches(0.26), desc, size=12, color=SLATE)

    set_notes(s6, "Passage de relais à En-Naqadi Anas. Le score hybride équilibre maîtrise des prérequis, nouveauté ZPD, domaine, attributs et TF-IDF. Nous convertissons ces scores en distribution de Boltzmann, mesurons l'entropie de Shannon et sélectionnons la question maximisant la baisse d'entropie attendue.")

    # ------------------------------------------------------------------
    # SLIDE 7 — Protocole expérimental
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_chrome(s7, "Protocole Expérimental : Benchmark EduPath-KG", "Évaluation", 7, TOTAL, "En-Naqadi Anas", "4:50–5:35")

    stats = [
        ("60", "Cours\n6 domaines", BLUE),
        ("42", "Concepts\nDAG 5 niveaux", TEAL),
        ("150", "Apprenants\ngrain 2026", NAVY_SOFT),
        ("T = 6", "Budget tours\nbruit 5 %", AMBER),
    ]
    for i, (big, sub, col) in enumerate(stats):
        sx = Inches(0.65 + i * 3.07)
        add_rect(s7, sx, Inches(1.55), Inches(2.82), Inches(1.42), fill=CARD, line=BORDER, radius=True)
        add_rect(s7, sx, Inches(1.55), Inches(2.82), Inches(0.08), fill=col, line=None)
        add_text(s7, sx, Inches(1.75), Inches(2.82), Inches(0.55), big, size=32, color=col, bold=True, align=PP_ALIGN.CENTER)
        add_text(s7, sx, Inches(2.33), Inches(2.82), Inches(0.52), sub, size=12.5, color=SLATE, align=PP_ALIGN.CENTER)

    add_rect(s7, Inches(0.65), Inches(3.28), Inches(5.85), Inches(3.38), fill=CARD, line=BORDER, radius=True)
    add_text(s7, Inches(0.95), Inches(3.52), Inches(5.2), Inches(0.36), "Apprenants & Vérité Terrain", size=18, color=NAVY, bold=True)
    add_bullets(s7, Inches(0.95), Inches(4.06), Inches(5.25), Inches(2.35), [
        ("Schémas :", "DAG MOOCCubeX + attributs ITM-Rec."),
        ("Profils :", "42 % débutants · 38 % interm. · 20 % avancés."),
        ("Prompts flous :", "55 % omettent le domaine cible."),
        ("Hit@1 strict :", "Cible uniquement le cours optimal n°1."),
        ("Prérequis manqué :", "Pénalité d’utilité ×0,45."),
    ], size=15, space_after=13, line_spacing=1.20)

    add_rect(s7, Inches(6.83), Inches(3.28), Inches(5.85), Inches(3.38), fill=CARD, line=BORDER, radius=True)
    add_text(s7, Inches(7.13), Inches(3.52), Inches(5.2), Inches(0.36), "Politiques & Reproductibilité", size=18, color=NAVY, bold=True)
    add_bullets(s7, Inches(7.13), Inches(4.06), Inches(5.25), Inches(2.35), [
        ("Références :", "Passif · Aléatoire · Statique · Greedy LLM."),
        ("Proposées :", "AL-EIG (λ = 0)  vs.  AL-PEIG (λ = 0,32)."),
        ("Statistiques :", "Bootstrap 800 (IC 95 %) + Wilcoxon."),
        ("Déterminisme :", "PYTHONHASHSEED = 0  ·  seed = 2026."),
        ("Exécution :", "~99 s hors ligne (httpx==0.29.0)."),
    ], size=15, space_after=13, line_spacing=1.20)

    set_notes(s7, "Nous évaluons 150 apprenants simulés dont la maîtrise suit topologiquement le DAG. L'utilité réelle pénalise fortement les prérequis manquants. Toute l'expérience est reproductible hors ligne en ~99 secondes avec PYTHONHASHSEED=0.")

    # ------------------------------------------------------------------
    # SLIDE 8 — Résultats principaux RQ2
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_chrome(s8, "Résultats Principaux RQ2 : Moteur Hybride (T = 6, Bruit 5 %)", "Résultats empiriques", 8, TOTAL, "En-Naqadi Anas", "5:35–6:45")

    kpis8 = [
        ("0,7635", "NDCG@5  (+120,9 % vs. Passif)", BLUE),
        ("0,6556", "MRR  (+135,5 % vs. Passif)", TEAL),
        ("49,3 %", "Hit@1 strict  (de 12,0 %)", RGBColor(0x05, 0x96, 0x69)),
        ("0,928", "Ratio d’utilité  (de 0,656)", NAVY),
    ]
    for i, (val, sub, col) in enumerate(kpis8):
        kx = Inches(0.65 + i * 3.07)
        add_rect(s8, kx, Inches(1.42), Inches(2.82), Inches(0.95), fill=BLUE_LIGHT if i == 0 else CARD, line=BLUE_BORDER if i == 0 else BORDER, radius=True)
        add_text(s8, kx, Inches(1.50), Inches(2.82), Inches(0.45), val, size=24, color=col, bold=True, align=PP_ALIGN.CENTER)
        add_text(s8, kx, Inches(1.98), Inches(2.82), Inches(0.30), sub, size=10.5, color=SLATE, bold=True, align=PP_ALIGN.CENTER)

    add_picture_fit(s8, FIG_DIR / "fig1_rq2_final_metrics.png", Inches(0.65), Inches(2.55), Inches(7.75), Inches(4.25), border=True)

    add_rect(s8, Inches(8.62), Inches(2.55), Inches(4.06), Inches(4.25), fill=CARD, line=BORDER, radius=True)
    add_text(s8, Inches(8.88), Inches(2.75), Inches(3.55), Inches(0.36), "Tests de Wilcoxon (appariés)", size=16.5, color=NAVY, bold=True)
    add_bullets(s8, Inches(8.88), Inches(3.22), Inches(3.55), Inches(3.40), [
        ("vs. Passif :", "Gains majeurs sur NDCG@5 (+0,4179, p=5,4e−21, d=1,201), MRR (+0,3772), Hit@1 (+37,3 pts)."),
        ("vs. Aléatoire :", "Supériorité nette partout (NDCG@5 +0,3058, p=1,1e−15)."),
        ("vs. Statique :", "NDCG@5 équivalent (p=0,876) ; gains sur Hit@1 (+16,7 pts, p=0,002), MRR (p=0,010), U-Ratio (p=0,001)."),
        ("vs. Greedy LLM :", "Avantage modeste sur NDCG@5 (+0,0480, p=0,021 non corrigé) ; non significatif sur MRR/Hit@1."),
    ], size=12.5, space_after=10, line_spacing=1.20)

    set_notes(s8, "C'est notre résultat central RQ2. En 6 questions, AL-EIG fait plus que doubler le NDCG@5 et le MRR par rapport au démarrage passif, atteignant 92,8 % de l'utilité optimale. Face à l'heuristique Greedy LLM, nous notons un avantage modeste sur NDCG@5 (p=0,021 non corrigé) sans sur-interpréter compte tenu des tests multiples.")

    # ------------------------------------------------------------------
    # SLIDE 9 — Courbes par tour & résultat AL-PEIG
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_chrome(s9, "Progression par Tour & Résultat Négatif AL-PEIG", "Dynamique du budget", 9, TOTAL, "En-Naqadi Anas", "6:45–7:35")

    add_picture_fit(s9, FIG_DIR / "fig2_rq2_ranking_curves.png", Inches(0.65), Inches(1.52), Inches(8.15), Inches(5.15), border=True)

    add_rect(s9, Inches(9.05), Inches(1.52), Inches(3.63), Inches(2.25), fill=BLUE_LIGHT, line=BLUE_BORDER, radius=True)
    add_text(s9, Inches(9.30), Inches(1.72), Inches(3.15), Inches(0.36), "Efficacité dès le tour 1", size=16, color=BLUE, bold=True)
    add_bullets(s9, Inches(9.30), Inches(2.15), Inches(3.15), Inches(1.45), [
        ("Saut immédiat :", "Les politiques informées se détachent dès la 1re question."),
        ("Meilleur MRR :", "AL-EIG reste en tête jusqu’au tour 6."),
    ], size=13, space_after=8)

    add_rect(s9, Inches(9.05), Inches(4.02), Inches(3.63), Inches(2.65), fill=AMBER_LIGHT, line=RGBColor(0xFD, 0xE6, 0x8A), radius=True)
    add_text(s9, Inches(9.30), Inches(4.22), Inches(3.15), Inches(0.36), "⚠  Pourquoi AL-PEIG recule", size=16, color=AMBER, bold=True)
    add_bullets(s9, Inches(9.30), Inches(4.65), Inches(3.15), Inches(1.85), [
        ("Poids excessif :", "Avec λ = 0,32, ΔRisk rivalise avec l’EIG."),
        ("Sondage prématuré :", "Interroge les prérequis avant de cerner le domaine."),
        ("Coût mesuré :", "−0,0620 NDCG@5 (p=0,023) et −0,0886 MRR (p=0,010)."),
    ], size=12.5, space_after=8, bullet_color=AMBER)

    set_notes(s9, "Tour par tour, les gains les plus forts surviennent dès la première question. Résultat négatif intéressant : AL-PEIG avec lambda = 0,32 dégrade le classement car un bonus de risque trop élevé détourne l'agent vers les prérequis avant d'avoir identifié le domaine.")

    # ------------------------------------------------------------------
    # SLIDE 10 — Robustesse au bruit déclaratif
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    add_chrome(s10, "Robustesse au Bruit Déclaratif (η = 0 %–25 %)", "Ablation de bruit", 10, TOTAL, "En-Naqadi Anas", "7:35–8:30")

    add_picture_fit(s10, FIG_DIR / "fig3_rq2_noise_robustness.png", Inches(0.65), Inches(1.52), Inches(8.15), Inches(5.15), border=True)

    regime_cards = [
        ("η = 0 %  (Sans bruit)", "AL-EIG : 0,810 NDCG@5\n0,707 MRR  ·  0,540 Hit@1", TEAL_LIGHT, RGBColor(0x99, 0xF6, 0xE4), TEAL),
        ("η = 15 %  (Modéré)", "AL-EIG : 0,696 NDCG@5\n0,617 MRR  (+0,071 vs. Statique)", BLUE_LIGHT, BLUE_BORDER, BLUE),
        ("η = 25 %  (Extrême)", "Statique devance légèrement\n(0,615 vs. 0,606 ; Hit@1 = 0,220)", AMBER_LIGHT, RGBColor(0xFD, 0xE6, 0x8A), AMBER),
    ]
    for i, (head, body, bgc, bdc, tc) in enumerate(regime_cards):
        yy = Inches(1.52 + i * 1.38)
        add_rect(s10, Inches(9.05), yy, Inches(3.63), Inches(1.18), fill=bgc, line=bdc, radius=True)
        add_text(s10, Inches(9.30), yy + Inches(0.16), Inches(3.15), Inches(0.32), head, size=14.5, color=tc, bold=True)
        add_text(s10, Inches(9.30), yy + Inches(0.50), Inches(3.15), Inches(0.58), body, size=12.5, color=NAVY_SOFT, line_spacing=1.22)

    add_rect(s10, Inches(9.05), Inches(5.68), Inches(3.63), Inches(0.99), fill=NAVY, line=None, radius=True)
    add_text(s10, Inches(9.28), Inches(5.78), Inches(3.2), Inches(0.79), "À retenir : AL-EIG domine tous les régimes réalistes (0 %–15 %).", size=13, color=WHITE, bold=True, valign=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)

    set_notes(s10, "Les apprenants réels se trompent parfois sur leur niveau. Jusqu'à 15 % de réponses inversées, AL-EIG conserve nettement la première place en NDCG@5 et MRR. Ce n'est qu'à 25 % de bruit extrême qu'un script statique rigide le rattrape sur NDCG@5.")

    # ------------------------------------------------------------------
    # SLIDE 11 — Prototype web interactif
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_chrome(s11, "Prototype Web Interactif (100 % Local)", "Implémentation", 11, TOTAL, "Mohati Ahmed", "8:30–9:25")

    shots = [
        ("ui_live_recommender.png", "1. Recommandeur en direct", "Entropie, tableau EIG par question, badges de prérequis & passerelles"),
        ("ui_dag_explorer.png", "2. Explorateur DAG", "42 concepts × 5 niveaux colorés selon la maîtrise propagée"),
        ("ui_eval_dashboard.png", "3. Labo d’évaluation RQ2", "Graphiques Monte Carlo en direct (0,7635 NDCG@5, 49,3 % Hit@1, 99,31 s)"),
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
    add_text(s11, Inches(0.65), Inches(6.22), Inches(12.03), Inches(0.54), "Stack :  FastAPI + NumPy + scikit-learn  ·  React + TypeScript + Vite + Recharts  ·  Zéro clé API externe", size=13, color=BLUE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    set_notes(s11, "Retour à Mohati Ahmed. Pour valider l'applicabilité, nous avons développé une application web fonctionnant 100 % hors ligne : recommandeur conversationnel à gauche, DAG interactif de 42 concepts au centre, et tableau de bord RQ2 à droite.")

    # ------------------------------------------------------------------
    # SLIDE 12 — Conclusion, Limites & Perspectives
    # ------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_chrome(s12, "Conclusion, Limites & Perspectives", "Conclusion", 12, TOTAL, "Les deux", "9:25–10:00")

    add_rect(s12, Inches(0.65), Inches(1.52), Inches(12.03), Inches(1.38), fill=NAVY, line=None, radius=True)
    add_text(s12, Inches(0.95), Inches(1.68), Inches(11.4), Inches(0.28), "RÉPONSE À RQ2", size=11, color=RGBColor(0x60, 0xA5, 0xFA), bold=True)
    add_text(
        s12, Inches(0.95), Inches(1.98), Inches(11.4), Inches(0.76),
        "L’apprentissage actif par EIG exact (AL-EIG) fait plus que doubler la qualité de classement à froid vs. passif (NDCG@5 : +120,9 %, MRR : +135,5 %, Hit@1 strict : 12,0 % → 49,3 %, U-Ratio : 92,8 %) et domine jusqu’à 15 % de bruit — sans aucun log d’entraînement.",
        size=15.5, color=WHITE, line_spacing=1.22
    )

    add_rect(s12, Inches(0.65), Inches(3.20), Inches(5.85), Inches(2.50), fill=AMBER_LIGHT, line=RGBColor(0xFD, 0xE6, 0x8A), radius=True)
    add_text(s12, Inches(0.95), Inches(3.40), Inches(5.2), Inches(0.36), "Limites", size=18, color=AMBER, bold=True)
    add_bullets(s12, Inches(0.95), Inches(3.86), Inches(5.25), Inches(1.65), [
        ("Échelle :", "60 cours simulés vs. des milliers sur MOOC."),
        ("Bruit symétrique :", "Biais de surconfiance réel (Dunning–Kruger)."),
        ("Éval. hors ligne :", "Pas encore d’étude utilisateur humaine."),
    ], size=14, space_after=10, bullet_color=AMBER)

    add_rect(s12, Inches(6.83), Inches(3.20), Inches(5.85), Inches(2.50), fill=TEAL_LIGHT, line=RGBColor(0x99, 0xF6, 0xE4), radius=True)
    add_text(s12, Inches(7.13), Inches(3.40), Inches(5.2), Inches(0.36), "Perspectives", size=18, color=TEAL, bold=True)
    add_bullets(s12, Inches(7.13), Inches(3.86), Inches(5.25), Inches(1.65), [
        ("MOOCCubeX :", "EIG approché sur des milliers de cours."),
        ("Micro-diagnostics :", "Mini-quiz + BKT pour corriger le biais."),
        ("Étude utilisateur :", "Charge cognitive, confiance et complétion."),
    ], size=14, space_after=10, bullet_color=TEAL)

    add_rect(s12, Inches(0.65), Inches(5.98), Inches(12.03), Inches(0.78), fill=BLUE_LIGHT, line=BLUE_BORDER, radius=True)
    add_text(s12, Inches(0.95), Inches(6.08), Inches(6.5), Inches(0.58), "Merci pour votre attention !   Questions ?", size=21, color=NAVY, bold=True, valign=MSO_ANCHOR.MIDDLE)
    add_text(s12, Inches(7.30), Inches(6.08), Inches(5.1), Inches(0.58), "github.com/ahmedmoha92/active-learning-course-recsys", size=12, color=BLUE, bold=True, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE, font_name="Consolas")

    set_notes(s12, "En conclusion, l'EIG exact répond efficacement à RQ2 : gains majeurs dès le tour zéro sans historique et forte robustesse jusqu'à 15 % de bruit. Les prochaines étapes sont le passage à l'échelle MOOCCubeX, les micro-quiz diagnostiques et une étude utilisateur. Merci pour votre attention !")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    print(f"Saved {OUT_PATH} ({len(prs.slides)} slides, {OUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_deck()
