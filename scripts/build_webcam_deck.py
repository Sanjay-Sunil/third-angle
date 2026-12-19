"""Build the webcam-bubble presentation deck (alternate video format).

    python scripts/build_webcam_deck.py

Produces submission/ThirdAngle_webcam_deck.pptx: a 12-slide, 16:9 deck meant to be shown on
screen while the presenter is recorded talking, with the webcam composited as a circle in
the bottom-right corner (see submission/VIDEO_SCRIPT_WEBCAM.md for the matching narration).
Every slide reserves that corner (a "webcam_zone" ring) with nothing else over it.

Visual style: flat, light (cream/ink), sharp corners, one accent color — a minimal
editorial-poster look, not a gradient/shadow deck.
Needs python-pptx (not a project dependency, same as scripts/build_deck.py).
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

CREAM = RGBColor(0xF3, 0xEE, 0xE3)
INK = RGBColor(0x1C, 0x1B, 0x18)
GREY = RGBColor(0x6E, 0x6A, 0x61)
LINE = RGBColor(0xC9, 0xC2, 0xB1)
ACCENT = RGBColor(0xDD, 0x6B, 0x20)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
HEAD, BODY = "Noto Sans Black", "Noto Sans"
ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "data" / "v4" / "images"
RESULTS = ROOT / "docs" / "results" / "v4"
FAMILY_THUMBS = {
    "Mirror": ROOT / "data" / "v2x" / "images" / "mirror-L5-0000.png",
    "Match → 3D": ROOT / "data" / "v2" / "images" / "match-L1-0000.png",
    "Count": ROOT / "data" / "v2" / "images" / "count-L1-0000.png",
    "Section A-A": ROOT / "data" / "v3" / "images" / "section-L1-0000.png",
    "Assembly fit": ROOT / "data" / "v3" / "images" / "assembly-L1-0000.png",
    "Bolt circle": IMAGES / "boltcircle-L1-0000.png",
    "Pipe routing": IMAGES / "routing-L1-0000.png",
    "Spot the error": IMAGES / "spot-L1-0000.png",
    "Scale": IMAGES / "scale-L1-0000.png",
    "Impossible figure": IMAGES / "impossible-L1-0000.png",
}

SLIDE_W, SLIDE_H = 13.333, 7.5
ZONE_D = 1.6
ZONE_X, ZONE_Y = SLIDE_W - ZONE_D - 0.4, SLIDE_H - ZONE_D - 0.4


def text(slide, x, y, w, h, runs, size=15, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None, line_spacing=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(6)
        if line_spacing:
            p.line_spacing = line_spacing
        for seg in (para if isinstance(para, list) else [(para, {})]):
            t, o = seg if isinstance(seg, tuple) else (seg, {})
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.color.rgb = o.get("color", color)
    return tb


def box(slide, x, y, w, h, fill=CREAM, line=None, line_w=1.0, shape=MSO_SHAPE.RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    s.shadow.inherit = False
    return s


def rule(slide, x, y, w, color=LINE, weight=1.0):
    ln = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x + w), Inches(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(weight)
    ln.shadow.inherit = False
    return ln


def remove_shape(shape):
    el = shape._element
    el.getparent().remove(el)


def add_webcam_zone(slide):
    box(slide, ZONE_X, ZONE_Y, ZONE_D, ZONE_D, fill=CREAM, line=INK, line_w=1.75,
        shape=MSO_SHAPE.OVAL, name="webcam_zone")


def badge(slide, n, heading):
    box(slide, 0.5, 0.42, 0.56, 0.56, fill=CREAM, line=INK, line_w=1.75, shape=MSO_SHAPE.OVAL)
    text(slide, 0.5, 0.42, 0.56, 0.56, [[(f"{n:02d}", {"size": 15, "bold": True, "color": INK})]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 1.24, 0.38, 10.3, 0.64, [[(heading.upper(), {"size": 25, "bold": True, "color": INK, "font": HEAD})]],
         anchor=MSO_ANCHOR.MIDDLE)
    rule(slide, 0.5, 1.2, 10.9, color=INK, weight=1.25)


def bullets(slide, x, y, w, h, items, size=16, gap=None):
    paras = []
    for t in items:
        paras.append([("—  ", {"size": size, "color": ACCENT, "bold": True}), (t, {"size": size, "color": INK})])
    text(slide, x, y, w, h, paras, size=size, line_spacing=gap or 1.2)


def chart_card(slide, path, x, y, max_w, max_h, pad=0.2):
    probe = slide.shapes.add_picture(str(path), Inches(100), Inches(100))
    iw, ih = probe.width, probe.height
    remove_shape(probe)
    scale = min(max_w / (iw / 914400), max_h / (ih / 914400))
    w_in, h_in = (iw / 914400) * scale, (ih / 914400) * scale
    box(slide, x - pad, y - pad, w_in + 2 * pad, h_in + 2 * pad, fill=WHITE, line=INK, line_w=1.25)
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y))
    pic.width, pic.height = Emu(int(w_in * 914400)), Emu(int(h_in * 914400))
    return pic


def add_image_fit_centered(slide, path, box_x, box_y, box_w, box_h):
    pic = slide.shapes.add_picture(str(path), Inches(box_x), Inches(box_y))
    scale = min(box_w / (pic.width / 914400), box_h / (pic.height / 914400))
    w_in, h_in = (pic.width / 914400) * scale, (pic.height / 914400) * scale
    pic.width, pic.height = Emu(int(pic.width * scale)), Emu(int(pic.height * scale))
    pic.left = Inches(box_x + (box_w - w_in) / 2)
    pic.top = Inches(box_y + (box_h - h_in) / 2)
    return pic


def stat(slide, x, y, w, value, caption, value_color=INK, value_size=46):
    rule(slide, x, y, w, color=INK, weight=1.5)
    text(slide, x, y + 0.14, w, 0.9, [[(value, {"size": value_size, "bold": True, "color": value_color,
                                                 "font": HEAD})]], anchor=MSO_ANCHOR.TOP)
    lines = caption.split("\n")
    text(slide, x, y + 0.14 + 0.9, w, 0.55, [[(ln, {"size": 12.5, "color": GREY})] for ln in lines])


def base(slide):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = CREAM
    box(slide, 0, 0, 0.42, 0.1, fill=ACCENT)


# ------------------------------------------------------------------ slides
def slide_team(slide):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = CREAM
    box(slide, 0, 0, 0.55, 0.14, fill=ACCENT)

    box(slide, 0.95, 1.55, 2.0, 0.44, fill=CREAM, line=INK, line_w=1.25)
    text(slide, 0.95, 1.55, 2.0, 0.44, [[("TEAM KKCA", {"size": 13, "bold": True, "color": INK})]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

    text(slide, 0.88, 2.25, 11.5, 1.5, [[("THIRD ANGLE", {"size": 62, "bold": True, "color": INK, "font": HEAD})]])
    rule(slide, 0.95, 3.55, 6.2, color=INK, weight=1.25)
    text(slide, 0.95, 3.72, 10.8, 0.6,
         "Proof-carrying engineering-drawing tasks that break frontier vision models.",
         size=17, color=GREY)

    names = ["Sanjay S", "Johnston Purathoor Saji", "Abhijith Ambadi", "Nevil Mathew Sanish"]
    cx = 0.95
    for nm in names:
        w = 0.3 + 0.112 * len(nm)
        box(slide, cx, 4.65, w, 0.46, fill=CREAM, line=LINE, line_w=1.0)
        text(slide, cx, 4.65, w, 0.46, [[(nm, {"size": 12.5, "bold": True, "color": INK})]],
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        cx += w + 0.18

    rule(slide, 0.95, 6.75, 11.0, color=LINE, weight=1.0)
    text(slide, 0.95, 6.85, 11.3, 0.5, "TRACK 2, VISUAL TASK FACTORY   ·   INNODATA AI HACKATHON 2026",
         size=11.5, color=GREY)


def slide_problem(slide):
    base(slide)
    badge(slide, 1, "The problem")
    stat(slide, 0.5, 1.55, 3.3, "95.9%", "GPT-6 Astra\nclean charts (BenchCAD)")
    stat(slide, 4.15, 1.55, 3.3, "73%", "best model\nreal engineering drawings", value_color=ACCENT)
    chart_card(slide, IMAGES / "boltcircle-L1-0000.png", 8.15, 1.55, 2.6, 2.6)

    rule(slide, 0.5, 4.3, 10.0, color=LINE, weight=1.0)
    text(slide, 0.5, 4.5, 10.0, 0.6,
         "2026 papers keep finding failures: counting, tracing, fine differences, metric reading, impossible figures.",
         size=14.5, color=INK)
    text(slide, 0.5, 5.25, 10.0, 0.6,
         "Drawings run manufacturing — a misread hole count means a wrong part gets made.",
         size=14, bold=True, color=ACCENT)
    add_webcam_zone(slide)


def slide_factory(slide):
    base(slide)
    badge(slide, 2, "What we built")
    steps = ["seed", "part", "line\ndrawing", "question", "model-free\nproof", "gates", "frozen\nset",
             "models +\nhumans", "report"]
    x, y, w, h, gap = 0.5, 1.75, 1.14, 1.1, 0.15
    for i, step in enumerate(steps):
        sx = x + i * (w + gap)
        fill, tcol = (INK, WHITE) if i % 2 == 0 else (CREAM, INK)
        box(slide, sx, y, w, h, fill=fill, line=INK, line_w=1.25)
        text(slide, sx - 0.1, y, w + 0.2, h, step.replace("\n", " "), size=10.5, color=tcol,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        if i < len(steps) - 1:
            text(slide, sx + w, y, gap, h, "→", size=13, color=GREY, align=PP_ALIGN.CENTER,
                 anchor=MSO_ANCHOR.MIDDLE)
    rule(slide, 0.5, 3.3, 10.5, color=LINE, weight=1.0)
    text(slide, 0.5, 3.55, 10.0, 0.9,
         "One command makes hundreds of fresh certified items in seconds, so nothing can be memorised.",
         size=18, color=INK)
    add_webcam_zone(slide)


def slide_families(slide):
    base(slide)
    badge(slide, 3, "Ten task families")
    fam = [
        ("Mirror", "mental rotation"),
        ("Match → 3D", "combining views"),
        ("Count", "combining views"),
        ("Section A-A", "cutting planes"),
        ("Assembly fit", "mating parts"),
        ("Bolt circle", "counting vs. expectation"),
        ("Pipe routing", "path tracing"),
        ("Spot the error", "fine discrimination"),
        ("Scale", "metric reading"),
        ("Impossible figure", "global consistency"),
    ]
    cols, col_w, gap, row_h = 5, 1.92, 0.12, 2.18
    card_h, img_h = 2.0, 1.3
    x0, y0 = 0.52, 1.38
    for i, (name, skill) in enumerate(fam):
        col, row = i % cols, i // cols
        cx, cy = x0 + col * (col_w + gap), y0 + row * row_h
        box(slide, cx, cy, col_w, card_h, fill=WHITE, line=INK, line_w=1.0)
        add_image_fit_centered(slide, FAMILY_THUMBS[name], cx + 0.08, cy + 0.12, col_w - 0.16, img_h)
        text(slide, cx + 0.06, cy + 1.44, col_w - 0.12, 0.28, [[(name, {"size": 11.5, "bold": True, "color": INK})]],
             align=PP_ALIGN.CENTER)
        text(slide, cx + 0.06, cy + 1.71, col_w - 0.12, 0.26, [[(skill, {"size": 9, "color": GREY})]],
             align=PP_ALIGN.CENTER)
    add_webcam_zone(slide)


def slide_research(slide):
    base(slide)
    badge(slide, 4, "Research-driven families")
    pairs = [
        ("VLMBias", "models give the memorised count, not the drawn one", "Bolt circle",
         FAMILY_THUMBS["Bolt circle"]),
        ("“VLMs trace without tracking”", "fails to follow a path across a drawing", "Pipe routing",
         FAMILY_THUMBS["Pipe routing"]),
        ("Hard Vision, Easy Vision", "fine-discrimination / metric-reading gap", "Spot the error, Scale",
         FAMILY_THUMBS["Spot the error"]),
        ("VIA-Bench (Penrose/Reutersvärd)", "illusions and global-consistency anomalies", "Impossible figure",
         FAMILY_THUMBS["Impossible figure"]),
    ]
    y = 1.4
    for paper, finding, family, thumb in pairs:
        box(slide, 0.5, y, 10.3, 1.02, fill=CREAM, line=LINE, line_w=1.0)
        box(slide, 0.5, y, 0.07, 1.02, fill=ACCENT)
        add_image_fit_centered(slide, thumb, 0.72, y + 0.11, 0.8, 0.8)
        text(slide, 1.65, y + 0.09, 2.75, 0.84, [[(paper, {"size": 12.5, "bold": True, "color": INK})]],
             anchor=MSO_ANCHOR.MIDDLE)
        text(slide, 4.5, y + 0.09, 4.0, 0.84, finding, size=11.5, color=GREY, anchor=MSO_ANCHOR.MIDDLE)
        text(slide, 8.6, y + 0.09, 2.1, 0.84, [[(family, {"size": 11.5, "bold": True, "color": ACCENT})]],
             anchor=MSO_ANCHOR.MIDDLE)
        y += 1.15
    text(slide, 0.5, y + 0.06, 10.3, 0.5, "If a paper found a gap, we built a factory for it.", size=14,
         bold=True, color=INK)
    add_webcam_zone(slide)


def slide_competitive(slide):
    base(slide)
    badge(slide, 5, "Evaluation landscape")
    text(slide, 0.5, 1.45, 10.3, 0.5, "Open-source visual-eval benchmarks today mostly cover:", size=15,
         color=GREY)
    for i, item in enumerate(["Bar charts", "Pie charts", "Tables", "Floor plans"]):
        y = 2.15 + i * 0.55
        rule(slide, 0.7, y + 0.22, 0.3, color=INK, weight=2.0)
        text(slide, 1.15, y, 3.7, 0.5, [[(item, {"size": 15, "color": INK})]])
    box(slide, 5.3, 1.95, 5.0, 2.6, fill=INK)
    text(slide, 5.55, 2.1, 4.5, 2.3,
         [[("NOBODY ELSE TOUCHES", {"bold": True, "size": 13, "color": ACCENT, "font": HEAD})],
          [("—  ", {"color": WHITE}), ("engineering drawings", {})],
          [("—  ", {"color": WHITE}), ("mental rotation", {})],
          [("—  ", {"color": WHITE}), ("mirror-image parts", {})]],
         size=14, color=WHITE, line_spacing=1.3)
    text(slide, 0.5, 4.85, 10.3, 0.6, "That's the gap nobody else was testing — so that's the one we went after.",
         size=16, bold=True, color=INK)
    add_webcam_zone(slide)


def slide_evaluator(slide):
    base(slide)
    badge(slide, 6, "We caught the evaluator cheating")
    text(slide, 0.5, 1.45, 10.3, 0.6,
         "Gemini's agent CLI wrote Python (Pillow) to count gear teeth instead of reading the drawing — "
         "its own safety reviewer auto-approved this as “routine”.",
         size=14.5, color=GREY)
    stat(slide, 0.5, 2.6, 2.9, "75", "actual teeth\non the gear")
    stat(slide, 3.75, 2.6, 2.9, "88", "tool-free answer\n(wrong)", value_color=ACCENT)
    stat(slide, 7.0, 2.6, 2.9, "98%", "stated confidence\nin that answer")
    rule(slide, 0.5, 5.1, 10.0, color=LINE, weight=1.0)
    text(slide, 0.5, 5.3, 10.0, 0.6,
         "Every reported number is from tool-free calls; any call that ran code is excluded.",
         size=14, color=INK, bold=True)
    add_webcam_zone(slide)


def slide_results(slide):
    base(slide)
    badge(slide, 7, "Headline results")
    chart_card(slide, RESULTS / "accuracy_by_family.png", 0.7, 1.5, 9.6, 4.1)
    add_webcam_zone(slide)


def slide_calibration(slide):
    base(slide)
    badge(slide, 8, "Overconfidence")
    chart_card(slide, RESULTS / "calibration.png", 0.7, 1.5, 9.6, 3.65)
    rule(slide, 0.5, 5.3, 9.9, color=LINE, weight=1.0)
    text(slide, 0.5, 5.45, 9.9, 0.5,
         "76 of 145 wrong answers carried 80%+ stated confidence.", size=15, bold=True, color=ACCENT)
    add_webcam_zone(slide)


def slide_breakpoints(slide):
    base(slide)
    badge(slide, 9, "Breaking point")
    chart_card(slide, RESULTS / "breakpoints.png", 0.7, 1.5, 9.6, 3.65)
    rule(slide, 0.5, 5.3, 9.9, color=LINE, weight=1.0)
    text(slide, 0.5, 5.45, 9.9, 0.5,
         "GPT-6 Luna: 45% → 15% on a phone-photo drawing of the same part.", size=15, bold=True, color=ACCENT)
    add_webcam_zone(slide)


def slide_teach(slide):
    base(slide)
    badge(slide, 10, "Teaching the gap")
    chart_card(slide, RESULTS / "teach_boltcircle.png", 0.7, 1.45, 9.6, 3.25)
    bullets(slide, 0.5, 4.85, 10.0, 1.2, [
        "GPT-6 Luna 2/24 → 2/24. Gemini 1/24 → 3/24 (inside the noise).",
        "36% of Luna's and 19% of Gemini's wrong coached answers borrowed an example's own number.",
    ], size=13)
    add_webcam_zone(slide)


def slide_cost(slide):
    base(slide)
    badge(slide, 11, "Cost and reuse")
    stat(slide, 0.5, 1.6, 3.3, "$25.40", "total spend\n0 API keys")
    stat(slide, 4.15, 1.6, 3.3, "1,188", "uncached calls\nevery model via its own CLI")
    rule(slide, 0.5, 4.0, 10.0, color=LINE, weight=1.0)
    text(slide, 0.5, 4.2, 10.0, 0.9,
         "Harbor export means any certified item can drop straight into an existing eval pipeline, not just ours.",
         size=16, color=INK)
    add_webcam_zone(slide)


def slide_close(slide):
    base(slide)
    badge(slide, 12, "Close")
    text(slide, 0.5, 1.55, 10.3, 0.7, [[("THIRD ANGLE", {"bold": True, "size": 30, "color": INK, "font": HEAD})]])
    text(slide, 0.5, 2.35, 10.3, 2.3, [
        "Proof-carrying tasks, tool-free evaluation, dials that keep up with new models, and an honest "
        "first attempt at closing the gap it finds.",
        "Machines didn't get built on guesses — they got built on drawings someone could trust. If AI is "
        "going to work alongside that, it has to earn the same trust.",
    ], size=16, color=INK, line_spacing=1.3)
    rule(slide, 0.5, 4.95, 10.0, color=LINE, weight=1.0)
    text(slide, 0.5, 5.1, 10.3, 0.6, "Code, data, every model answer, and the technical write-up are in the repo.",
         size=14.5, bold=True, color=GREY)
    text(slide, 0.5, 5.55, 10.3, 0.5, [[("github.com/Sanjay-Sunil/third-angle", {"size": 15, "bold": True,
                                                                                  "color": ACCENT})]])
    text(slide, 0.5, 5.95, 10.3, 0.5, [[("youtu.be/0AGB5gMMv7U", {"size": 15, "bold": True, "color": ACCENT})]])
    add_webcam_zone(slide)


SLIDES = [
    slide_problem, slide_factory, slide_families, slide_research, slide_competitive,
    slide_evaluator, slide_results, slide_calibration, slide_breakpoints, slide_teach,
    slide_cost, slide_close,
]


def build():
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    blank = prs.slide_layouts[6]

    slide = prs.slides.add_slide(blank)
    slide_team(slide)

    for fn in SLIDES:
        slide = prs.slides.add_slide(blank)
        fn(slide)

    out = ROOT / "submission" / "ThirdAngle_webcam_deck.pptx"
    prs.save(out)
    print(f"wrote {out} ({1 + len(SLIDES)} slides)")


if __name__ == "__main__":
    build()
