"""Build the webcam-bubble presentation deck (alternate video format).

    python scripts/build_webcam_deck.py

Produces submission/ThirdAngle_webcam_deck.pptx: a 12-slide, 16:9 deck meant to be shown on
screen while the presenter is recorded talking, with the webcam composited as a circle in
the bottom-right corner (see submission/VIDEO_SCRIPT_WEBCAM.md for the matching narration).
Every slide reserves that corner (a dashed "webcam_zone" oval) with nothing else over it.
Needs python-pptx (not a project dependency, same as scripts/build_deck.py).
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

INK, BLUE, ORANGE = RGBColor(0x0F, 0x10, 0x16), RGBColor(0x17, 0x6E, 0xB8), RGBColor(0xDC, 0x83, 0x35)
GREY, LIGHT, WHITE = RGBColor(0x5A, 0x5C, 0x63), RGBColor(0xF2, 0xF4, 0xF7), RGBColor(0xFF, 0xFF, 0xFF)
HEAD, BODY = "League Spartan Medium", "Calibri"
ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "data" / "v4" / "images"
RESULTS = ROOT / "docs" / "results" / "v4"

SLIDE_W, SLIDE_H = 13.333, 7.5
ZONE_D = 2.2
ZONE_X, ZONE_Y = SLIDE_W - ZONE_D - 0.3, SLIDE_H - ZONE_D - 0.3


def text(slide, x, y, w, h, runs, size=15, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None):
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


def box(slide, x, y, w, h, fill=LIGHT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    return s


def add_webcam_zone(slide):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(ZONE_X), Inches(ZONE_Y), Inches(ZONE_D), Inches(ZONE_D))
    s.name = "webcam_zone"
    s.fill.background()
    s.line.color.rgb = GREY
    s.line.width = Pt(1.5)
    s.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    s.shadow.inherit = False
    text(slide, ZONE_X, ZONE_Y - 0.35, ZONE_D, 0.3, [[("webcam", {"size": 11, "color": GREY, "italic": True})]],
         align=PP_ALIGN.CENTER)


def title(slide, n, heading):
    text(slide, 0.5, 0.35, 9.0, 0.5, [[(f"{n:02d}  ", {"size": 15, "color": ORANGE, "bold": True}),
                                        (heading, {"size": 24, "color": INK, "bold": True, "font": HEAD})]])


def bullets(slide, x, y, w, h, items, size=16):
    text(slide, x, y, w, h, [[(f"•  {t}", {"size": size})] for t in items], size=size)


def add_image(slide, path, x, y, max_w, max_h):
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y))
    scale = min(max_w / (pic.width / 914400), max_h / (pic.height / 914400))
    pic.width = Emu(int(pic.width * scale))
    pic.height = Emu(int(pic.height * scale))
    return pic


# ------------------------------------------------------------------ slides
def slide_problem(slide):
    title(slide, 1, "The problem")
    bullets(slide, 0.5, 1.2, 10.0, 3.0, [
        "Frontier models read clean charts and gauges at 90-100% — GPT-6 Astra is advertised at 95.9% on BenchCAD.",
        "On real engineering drawings the best model reaches 73% (CAD Bench V3).",
        "2026 papers keep finding simple visual tasks where models fail: counting against expectation, "
        "tracing lines, fine differences, metric reading, impossible figures.",
        "Drawings run manufacturing — a misread hole count or mirror-image part means a wrong part gets made.",
    ])
    add_image(slide, IMAGES / "boltcircle-L1-0000.png", 10.7, 1.2, 2.3, 2.3)


def slide_factory(slide):
    title(slide, 2, "What we built")
    steps = ["seed", "part", "line drawing", "question", "model-free proof", "gates", "frozen set", "models + humans", "report"]
    x, y, w, h, gap = 0.5, 2.0, 1.15, 1.0, 0.18
    for i, step in enumerate(steps):
        sx = x + i * (w + gap)
        box(slide, sx, y, w, h, fill=BLUE if i % 2 == 0 else ORANGE)
        text(slide, sx - 0.1, y, w + 0.2, h, step, size=11, color=WHITE, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)
        if i < len(steps) - 1:
            text(slide, sx + w, y, gap, h, "→", size=14, color=GREY, align=PP_ALIGN.CENTER,
                 anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.5, 3.6, 10.5, 1.2,
         "One command makes hundreds of fresh certified items in seconds, so nothing can be memorised.",
         size=18, color=INK)


def slide_families(slide):
    title(slide, 3, "Ten task families")
    rows = [
        ("Mirror (6 levels)", "mental rotation, chirality", "two independent solvers"),
        ("Match views → 3D", "combining views", "distractors provably draw differently"),
        ("Count", "combining views", "CP-SAT min = max"),
        ("Section A-A", "cutting planes", "CP-SAT: every fitting part has this section"),
        ("Assembly fit", "mating parts", "exhaustive search, 24 rotations"),
        ("Bolt circle", "counting against expectation", "pixel recount along the pitch circle"),
        ("Pipe routing", "path tracing", "segment walk + unambiguous-geometry check"),
        ("Spot the error", "view vs part, rotated picture", "exact line-set diff"),
        ("Scale", "metric reading, options 2-8% apart", "re-measured from the drawing"),
        ("Impossible figure", "global consistency (Penrose)", "occlusion cycle, or full depth order"),
    ]
    tbl_shape = slide.shapes.add_table(len(rows) + 1, 3, Inches(0.5), Inches(1.15), Inches(10.1), Inches(5.6))
    tbl = tbl_shape.table
    for c, h in enumerate(["Family", "Skill", "Certificate"]):
        cell = tbl.cell(0, c)
        cell.text = h
        cell.text_frame.paragraphs[0].font.bold = True
        cell.text_frame.paragraphs[0].font.size = Pt(12)
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = val
            cell.text_frame.paragraphs[0].font.size = Pt(10.5)


def slide_research(slide):
    title(slide, 4, "Research-driven families")
    pairs = [
        ("VLMBias", "models give the memorised count, not the drawn one", "Bolt circle"),
        ("“VLMs trace without tracking”", "fails to follow a path across a drawing", "Pipe routing"),
        ("Hard Vision, Easy Vision", "fine-discrimination / metric-reading gap", "Spot the error, Scale"),
        ("VIA-Bench (Penrose/Reutersvärd)", "illusions and global-consistency anomalies", "Impossible figure"),
    ]
    y = 1.2
    for paper, finding, family in pairs:
        box(slide, 0.5, y, 10.3, 1.15, fill=LIGHT)
        text(slide, 0.7, y + 0.1, 3.3, 0.9, [[(paper, {"size": 13, "bold": True, "color": BLUE})]],
             anchor=MSO_ANCHOR.MIDDLE)
        text(slide, 4.1, y + 0.1, 4.6, 0.9, finding, size=12, color=GREY, anchor=MSO_ANCHOR.MIDDLE)
        text(slide, 8.8, y + 0.1, 1.9, 0.9, [[(family, {"size": 12, "bold": True, "color": ORANGE})]],
             anchor=MSO_ANCHOR.MIDDLE)
        y += 1.3
    text(slide, 0.5, y + 0.05, 10.3, 0.5, "If a paper found a gap, we built a factory for it.", size=14,
         bold=True)


def slide_competitive(slide):
    title(slide, 5, "The competitive gap")
    text(slide, 0.5, 1.2, 10.3, 0.5, "Over 30 public Track 2 submissions reviewed — common ground:", size=15)
    for i, item in enumerate(["Bar charts", "Pie charts", "Tables", "Floor plans"]):
        y = 1.9 + i * 0.55
        text(slide, 0.7, y, 4.0, 0.5, [[(item, {"size": 15, "color": GREY}), ("  — not us", {"size": 12, "italic": True, "color": GREY})]])
    box(slide, 5.3, 1.75, 5.0, 2.6, fill=BLUE)
    text(slide, 5.5, 1.9, 4.6, 2.3,
         [[("Nobody else touches:", {"bold": True, "size": 14, "color": WHITE})],
          "engineering drawings", "mental rotation", "mirror-image parts"],
         size=14, color=WHITE)
    text(slide, 0.5, 4.6, 10.3, 0.6, "That's the gap nobody else was testing — so that's the one we went after.",
         size=16, bold=True)


def slide_evaluator(slide):
    title(slide, 6, "We caught the evaluator cheating")
    bullets(slide, 0.5, 1.2, 10.3, 3.0, [
        "Gemini's agent CLI wrote Python (Pillow) to count gear teeth instead of reading the drawing.",
        "Its own safety reviewer auto-approved this as “routine”.",
        "Tools forbidden, every call checked: the same model then answered 88 for a 75-tooth gear — "
        "98% confident.",
    ])
    box(slide, 0.5, 4.5, 10.3, 1.0, fill=ORANGE)
    text(slide, 0.7, 4.65, 10.0, 0.7,
         "Every reported number is from tool-free calls; any call that ran code is excluded.",
         size=15, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)


def slide_results(slide):
    title(slide, 7, "Headline results")
    add_image(slide, RESULTS / "accuracy_by_family.png", 0.5, 1.2, 9.9, 5.6)


def slide_calibration(slide):
    title(slide, 8, "Overconfidence")
    add_image(slide, RESULTS / "calibration.png", 0.5, 1.2, 9.9, 5.0)
    text(slide, 0.5, 6.35, 9.9, 0.5,
         "76 of 145 wrong answers carried 80%+ stated confidence.", size=15, bold=True)


def slide_breakpoints(slide):
    title(slide, 9, "Breaking point")
    add_image(slide, RESULTS / "breakpoints.png", 0.5, 1.2, 9.9, 5.0)
    text(slide, 0.5, 6.35, 9.9, 0.5,
         "GPT-6 Luna: 45% → 15% on a phone-photo drawing of the same part.", size=15, bold=True)


def slide_teach(slide):
    title(slide, 10, "Teaching the gap")
    add_image(slide, RESULTS / "teach_boltcircle.png", 0.5, 1.2, 9.9, 4.3)
    bullets(slide, 0.5, 5.6, 10.0, 1.6, [
        "GPT-6 Luna 2/24 → 2/24. Gemini 1/24 → 3/24 (inside the noise).",
        "36% of Luna's and 19% of Gemini's wrong coached answers borrowed an example's own number.",
    ], size=13)


def slide_cost(slide):
    title(slide, 11, "Cost and reuse")
    box(slide, 0.5, 1.4, 4.6, 2.0, fill=BLUE)
    text(slide, 0.7, 1.55, 4.2, 1.7,
         [[("$7.85", {"size": 30, "bold": True, "color": WHITE})], [("total spend, 0 API keys", {"size": 13, "color": WHITE})]],
         anchor=MSO_ANCHOR.MIDDLE)
    box(slide, 5.4, 1.4, 4.9, 2.0, fill=ORANGE)
    text(slide, 5.6, 1.55, 4.5, 1.7,
         [[("1,189", {"size": 30, "bold": True, "color": WHITE})], [("uncached calls, every model via its own CLI", {"size": 13, "color": WHITE})]],
         anchor=MSO_ANCHOR.MIDDLE)
    text(slide, 0.5, 3.8, 10.3, 1.4,
         "Harbor export means any certified item can drop straight into an existing eval pipeline, not just ours.",
         size=16)


def slide_close(slide):
    title(slide, 12, "Close")
    text(slide, 0.5, 1.4, 10.3, 3.2, [
        [("Third Angle", {"bold": True, "size": 22, "color": BLUE})],
        "Proof-carrying tasks, tool-free evaluation, dials that keep up with new models, and an honest "
        "first attempt at closing the gap it finds.",
        "Machines didn't get built on guesses — they got built on drawings someone could trust. If AI is "
        "going to work alongside that, it has to earn the same trust.",
    ], size=16)
    text(slide, 0.5, 5.0, 10.3, 0.6, "Code, data, every model answer, and the technical write-up are in the repo.",
         size=15, bold=True, color=GREY)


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
    for fn in SLIDES:
        slide = prs.slides.add_slide(blank)
        box(slide, 0, 0, SLIDE_W, SLIDE_H, fill=WHITE, name="background")
        fn(slide)
        add_webcam_zone(slide)
    out = ROOT / "submission" / "ThirdAngle_webcam_deck.pptx"
    prs.save(out)
    print(f"wrote {out} ({len(SLIDES)} slides)")


if __name__ == "__main__":
    build()
