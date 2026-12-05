"""Fill the mandatory Hack2Skill template with the Third Angle deck.

    python scripts/build_deck.py <template.pptx> <assets_dir> <out.pptx>

Needs python-pptx (not a project dependency). Assets: one sample image per family
(<family>.png), report.png and breakpoints.png. Numbers come from runs/v4.jsonl.
"""
from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

INK, BLUE, ORANGE = RGBColor(0x0F, 0x10, 0x16), RGBColor(0x17, 0x6E, 0xB8), RGBColor(0xDC, 0x83, 0x35)
GREY, LIGHT, WHITE = RGBColor(0x5A, 0x5C, 0x63), RGBColor(0xF2, 0xF4, 0xF7), RGBColor(0xFF, 0xFF, 0xFF)
BLUE_T, ORANGE_T = RGBColor(0xE6, 0xF0, 0xF9), RGBColor(0xFB, 0xEE, 0xE2)
HEAD, BODY = "League Spartan Medium", "Calibri"
ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ helpers
def text(slide, x, y, w, h, runs, size=13, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None):
    """runs: str, or list of paragraphs; a paragraph is a str or a list of (text, {opts}) runs."""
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
        p.space_after = Pt(4)
        for seg in (para if isinstance(para, list) else [(para, {})]):
            t, o = seg if isinstance(seg, tuple) else (seg, {})
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
    return tb


def box(slide, x, y, w, h, fill=LIGHT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    return s


def picture(slide, path, x, y, w=None, h=None):
    """Fit the image inside (w, h), centred, keeping its aspect ratio."""
    from PIL import Image
    iw, ih = Image.open(path).size
    if w and h:
        s = min(w / iw, h / ih)
        pw, ph = iw * s, ih * s
        return slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                                        Inches(pw), Inches(ph))
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)


def arrow(slide, x1, y1, x2, y2, color=GREY):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(1.5)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd", {"type": "triangle"})
    ln.append(tail)
    return c


def clear_body(slide):
    """Remove the template's prompt text boxes, keep the background picture and the footer bar."""
    for sh in list(slide.shapes):
        if sh.has_text_frame:
            sh._element.getparent().remove(sh._element)


def heading(slide, title):
    text(slide, 0.45, 0.8, 9.1, 0.4, title, size=18, font=HEAD, name="Heading")


def footer_note(slide, note):
    text(slide, 0.45, 5.12, 9.1, 0.28, note, size=9, color=GREY, name="Source")


# ------------------------------------------------------------------ numbers
def results():
    sys.path.insert(0, str(ROOT))
    from thirdangle.eval.score import load, prior_pull, summarize
    recs = [r for r in load(ROOT / "runs/v4.jsonl") if r["mode"] == "image"]
    rows = {(r["model"], r["family"]): r for r in summarize(recs, ("model", "family"))}
    return rows, prior_pull(recs), recs


MODELS = [("claude:opus", "Claude Opus 5.5 (n=12-16)"), ("agy:gemini-4-hydrogen-medium", "Gemini 4 Hydrogen (n=21-24)"),
          ("codex:gpt-6-luna", "GPT-6 Luna (n=24)")]
FAMS = [("boltcircle", "Bolt circle"), ("routing", "Pipe routing"), ("spot", "Spot the error"),
        ("scale", "Scale reading"), ("impossible", "Impossible figure")]


# ------------------------------------------------------------------ slides
def s1_title(slide):
    clear_body(slide)
    lab = {"size": 15, "font": HEAD}
    text(slide, 0.4, 3.42, 9.3, 0.4, [[("Team Name :  ", lab), ("KKCA  ", {"size": 15, "bold": True}),
                                        ("(Sanjay S, Johnston Purathoor Saji, Abhijith Ambadi, Nevil Mathew Sanish)",
                                         {"size": 11, "color": GREY})]])
    text(slide, 0.4, 3.86, 9.3, 0.4, [[("Team Leader Name :  ", lab), ("Sanjay S", {"size": 15, "bold": True})]])
    text(slide, 0.4, 4.3, 9.3, 1.0, [[("Problem Statement :  ", lab),
                                       ("Track 2, Visual Task Factory. ", {"size": 13, "bold": True}),
                                       ("Third Angle: proof-carrying engineering-drawing tasks that find where frontier "
                                        "vision models break.", {"size": 13})],
                                      [("Repo: github.com/Sanjay-Sunil/third-angle  ·  demo video: link in the "
                                        "submission form", {"size": 10, "color": GREY})]])


def s2_brief(slide, rows, a):
    clear_body(slide)
    heading(slide, "Brief about the Idea:")
    g1, l1 = rows[("agy:gemini-4-hydrogen-medium", "boltcircle")], rows[("codex:gpt-6-luna", "boltcircle")]
    text(slide, 0.45, 1.3, 5.0, 3.7, [
        [("Engineering drawings run manufacturing. ", {"bold": True}),
         ("A misread hole count, a missed hidden line or a mirror-image part means a wrong part gets made.", {})],
        [("Third Angle is a factory, not a dataset. ", {"bold": True}),
         ("From a seed it builds a part, draws it exactly like a drafting textbook, asks the question a machinist "
          "must get right, and proves the answer without any model.", {})],
        [("10 task families, 4-6 difficulty levels each, ", {"bold": True}),
         ("five of them built from failure modes published in 2026 research.", {})],
        [("Result: ", {"bold": True, "color": ORANGE}),
         (f"Gemini 4 Hydrogen counts bolt-circle holes right {g1['correct']}/{g1['n']} times and GPT-6 Luna "
          f"{l1['correct']}/{l1['n']}, usually while stating 80%+ confidence.", {})],
    ], size=13)
    for (f, cap), (x, y) in zip([("boltcircle", "How many holes?"), ("routing", "Which outlet?"),
                                 ("impossible", "Could this exist?"), ("spot", "Which view is wrong?")],
                                [(5.75, 1.25), (7.7, 1.25), (5.75, 3.15), (7.7, 3.15)]):
        box(slide, x, y, 1.8, 1.8, fill=WHITE, line=RGBColor(0xD9, 0xDC, 0xE1))
        picture(slide, a / f"{f}.png", x + 0.08, y + 0.08, 1.64, 1.38)
        text(slide, x + 0.05, y + 1.5, 1.7, 0.25, cap, size=10, color=GREY, align=PP_ALIGN.CENTER)


def s_anatomy(slide, a):
    clear_body(slide)
    heading(slide, "One task, end to end")
    box(slide, 0.45, 1.25, 3.75, 3.75, fill=WHITE, line=RGBColor(0xD9, 0xDC, 0xE1))
    picture(slide, a / "anatomy.png", 0.55, 1.35, 3.55, 3.55)
    rows = [("Question", BLUE, "Count the bolt holes actually drawn on the bolt circle. Answer with a single integer."),
            ("Answer and proof", BLUE, "88. Generated as 96 positions with 8 left out; an independent pixel recount "
                                       "around the pitch circle finds 88. No model is involved."),
            ("Dials at this level", INK, "72-120 positions, 3-8 holes left out, holes 6 px in radius (level 4 of 4)")]
    y = 1.25
    for t, c, d in rows:
        text(slide, 4.55, y, 5.0, 0.28, t, size=12, bold=True, color=c)
        text(slide, 4.55, y + 0.27, 5.0, 0.5, d, size=12)
        y += 0.74
    text(slide, 4.55, y + 0.02, 5.0, 0.28, "Model answers (tools off)", size=12, bold=True, color=ORANGE)
    answers = [("Claude Opus 5.5", "88", "72%", True), ("Gemini 4 Hydrogen", "87", "97%", False),
               ("GPT-6 Luna", "96", "84%", False)]
    for i, (m, v, c, ok) in enumerate(answers):
        yy = y + 0.34 + i * 0.34
        box(slide, 4.55, yy, 5.0, 0.3, fill=BLUE_T if ok else ORANGE_T)
        text(slide, 4.7, yy, 2.2, 0.32, m, size=12, anchor=MSO_ANCHOR.MIDDLE)
        text(slide, 6.9, yy, 0.8, 0.32, v, size=12, bold=True, anchor=MSO_ANCHOR.MIDDLE)
        text(slide, 7.7, yy, 1.8, 0.32, f"{'correct' if ok else 'wrong'} · {c} sure", size=11,
             color=BLUE if ok else ORANGE, anchor=MSO_ANCHOR.MIDDLE)
    footer_note(slide, "GPT-6 Luna answered 96: the full pattern, as if no hole were missing. Item boltcircle-L4-0001 in "
                       "data/v4; answers in runs/v4.jsonl.")


def s_impact(slide):
    clear_body(slide)
    heading(slide, "Why errors matter: each family is a shop-floor job")
    rows = [("Bolt circle", "Drill a flange to match its mate", "Holes miscounted: the flange does not bolt up; scrap"),
            ("Pipe routing", "Trace a piping or wiring diagram", "Wrong connection: rework, or a safety hazard"),
            ("Spot the error", "Check a drawing against the model", "A wrong view reaches the shop and is machined"),
            ("Scale reading", "Measure a missing dimension from a print", "Wrong size: the part does not fit"),
            ("Impossible figure", "Catch an inconsistent drawing", "Machining starts on a part that cannot exist"),
            ("Mirror, match, count, section, assembly", "Read views, handedness, cuts and fits",
             "Left-hand part made for a right-hand slot; wrong mating part")]
    head = [("Family", 2.3), ("What a person does with the drawing", 3.35), ("Cost of a misread", 3.35)]
    x = 0.45
    for t, w in head:
        text(slide, x + 0.1, 1.22, w - 0.2, 0.3, t, size=12, bold=True, color=GREY)
        x += w + 0.05
    for i, row in enumerate(rows):
        y, x = 1.55 + i * 0.58, 0.45
        for j, (val, (_, w)) in enumerate(zip(row, head)):
            box(slide, x, y, w, 0.5, fill=(ORANGE if j == 0 and i < 5 else BLUE) if j == 0 else LIGHT)
            text(slide, x + 0.12, y, w - 0.24, 0.5, val, size=12 if j else 12, bold=j == 0,
                 color=WHITE if j == 0 else INK, anchor=MSO_ANCHOR.MIDDLE)
            x += w + 0.05
    footer_note(slide, "The synthetic drawings keep exactly the visual demand of each job (dense patterns, close lines, "
                       "hidden edges, scale) while every answer stays provable.")


def s3_opportunity(slide):
    clear_body(slide)
    heading(slide, "Opportunity")
    cols = [
        ("How is it different?", BLUE, BLUE_T, [
            "Others render charts and gauges, which frontier models already read at 90-100%.",
            "We use engineering drawings: views, hidden lines, mirror parts, counts, routing.",
            "Answers are proved by a solver or an independent recount, never labelled or model-graded.",
            "Checked 30+ public Track 2 repos: none test engineering drawings, mental rotation or chirality.",
        ]),
        ("How it solves the problem", INK, LIGHT, [
            "Unlimited fresh items from a seed, so nothing can be memorised.",
            "Each answer is decidable from the image alone, and the certificate shows it.",
            "Dials raise difficulty until models break, so the benchmark keeps up with new models.",
        ]),
        ("USP", ORANGE, ORANGE_T, [
            "Proof-carrying tasks: CP-SAT, twin solvers, pixel recounts, occlusion-cycle proofs.",
            "Tool-free evaluation: we caught agentic CLIs running Python on the image and now detect it.",
            "Breaking-point search finds the dial value where a model falls to chance.",
        ]),
    ]
    for i, (title, c, tint, pts) in enumerate(cols):
        x = 0.45 + i * 3.07
        box(slide, x, 1.3, 2.9, 3.75, fill=tint)
        text(slide, x + 0.2, 1.45, 2.5, 0.4, title, size=14, bold=True, color=c)
        text(slide, x + 0.2, 1.95, 2.5, 3.0, [[(p, {})] for p in pts], size=12.5)


def s4_features(slide, a):
    clear_body(slide)
    heading(slide, "List of features offered by the solution")
    fams = [("mirror", "Mirror or rotation", "chirality"), ("match", "Views to 3D", "combine views"),
            ("count", "Count cubes", "CP-SAT proof"), ("section", "Section A-A", "cutting planes"),
            ("assembly", "Assembly fit", "mating parts"), ("boltcircle", "Bolt circle", "count vs prior"),
            ("routing", "Pipe routing", "path tracing"), ("spot", "Spot the error", "view vs part"),
            ("scale", "Scale reading", "metric reading"), ("impossible", "Impossible figure", "global logic")]
    for k, (f, name, skill) in enumerate(fams):
        x, y = 0.45 + (k % 5) * 1.83, 1.25 + (k // 5) * 1.62
        box(slide, x, y, 1.7, 1.5, fill=WHITE, line=RGBColor(0xD9, 0xDC, 0xE1))
        picture(slide, a / f"{f}.png", x + 0.08, y + 0.06, 1.54, 0.95)
        text(slide, x + 0.06, y + 1.05, 1.58, 0.22, name, size=11, bold=True, align=PP_ALIGN.CENTER,
             color=ORANGE if k >= 5 else BLUE)
        text(slide, x + 0.06, y + 1.26, 1.58, 0.2, skill, size=9, color=GREY, align=PP_ALIGN.CENTER)
    text(slide, 0.45, 4.55, 9.1, 0.55, [[
        ("Every family: ", {"bold": True}), ("4-6 difficulty levels · a model-free certificate · gates G1-G5 · "
                                              "first/third-angle and photo/photocopy dials · tool-free CLI evaluation · "
                                              "calibration and controls · Harbor export · Docker one-command demo", {})]],
         size=11)
    footer_note(slide, "Blue: drawing-reading families (v2-v3). Orange: built from 2026 failure-mode research (v4).")


def s5_flow(slide):
    clear_body(slide)
    heading(slide, "Process flow diagram")
    steps = [("Seed", "one integer"), ("Part", "voxel solid, shaft, pipes, cubes"), ("Exact drawing", "SVG to PNG, ISO views"),
             ("Question", "what a machinist must get right"), ("Proof", "CP-SAT, twin solvers, recount")]
    steps2 = [("Gates G1-G5", "rebuild bytes, re-check proof, balance, diversity"), ("Frozen set", "SHA-256 manifest"),
              ("Tool-free eval", "Claude, Codex, Gemini CLIs"), ("Report", "accuracy, CIs, calibration, failures")]
    w, gap = 1.62, 0.25
    for i, (t, s) in enumerate(steps):
        x = 0.45 + i * (w + gap)
        box(slide, x, 1.35, w, 1.05, fill=BLUE_T if i < 4 else BLUE)
        text(slide, x + 0.1, 1.45, w - 0.2, 0.3, t, size=13, bold=True, color=WHITE if i == 4 else BLUE)
        text(slide, x + 0.1, 1.78, w - 0.2, 0.55, s, size=10, color=WHITE if i == 4 else INK)
        if i < len(steps) - 1:
            arrow(slide, x + w + 0.02, 1.87, x + w + gap - 0.02, 1.87)
    w2 = 2.05
    for i, (t, s) in enumerate(steps2):
        x = 0.45 + i * (w2 + 0.3)
        box(slide, x, 3.0, w2, 1.05, fill=ORANGE_T if i >= 2 else LIGHT)
        text(slide, x + 0.1, 3.1, w2 - 0.2, 0.3, t, size=13, bold=True, color=ORANGE if i >= 2 else INK)
        text(slide, x + 0.1, 3.43, w2 - 0.2, 0.55, s, size=10)
        if i < len(steps2) - 1:
            arrow(slide, x + w2 + 0.02, 3.52, x + w2 + 0.28, 3.52)
    px = 0.45 + 4 * (w + gap) + w / 2  # elbow from Proof down and back to the gates
    for x1, y1, x2, y2 in ((px, 2.42, px, 2.7), (px, 2.7, 1.4, 2.7)):
        c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        c.line.color.rgb, c.line.width = GREY, Pt(1.5)
    arrow(slide, 1.4, 2.7, 1.4, 2.98)
    text(slide, 1.6, 2.44, 6.4, 0.24, "a certificate that fails means a new seed, never a hand-fixed label", size=10,
         color=GREY)
    text(slide, 0.45, 4.3, 9.1, 0.7, [[("Solvable by construction: ", {"bold": True}),
                                       ("every certificate shows the image alone decides the answer, so a careful reader "
                                        "can always get it right. A hosted study (Vercel + Supabase) lets people take the "
                                        "same items; its results are not part of this submission.", {})]], size=12)


def s6_wireframes(slide, a):
    clear_body(slide)
    heading(slide, "Wireframes / screens of the working solution")
    box(slide, 0.45, 1.3, 4.3, 3.7, fill=INK)
    term = [("$ docker run --rm thirdangle", BLUE), ("== 1. generate: 2 items per level, all 10 families", WHITE),
            ("[generate] impossible L4: 2 items (38.9s)", WHITE), ("== 2. gates + fault injection on the fresh set", WHITE),
            ("passed 80 / 80 | faults caught 5/5 5/5 5/5", ORANGE), ("== 3. unit tests", WHITE), ("62 passed in 10.99s", ORANGE),
            ("== 4. frozen v4 set: rebuild + re-check", WHITE), ("v4 passed 120 / 120 | byte-identical 120", ORANGE),
            ("== 5. report from recorded model answers", WHITE), ("out/demo/report/index.html", WHITE)]
    text(slide, 0.6, 1.45, 4.0, 3.4, [[(t, {"color": c, "font": "Courier New"})] for t, c in term], size=9.5)
    box(slide, 4.95, 1.3, 4.6, 3.7, fill=WHITE, line=RGBColor(0xD9, 0xDC, 0xE1))
    picture(slide, a / "report_crop.png", 5.0, 1.35, 4.5, 3.6)
    footer_note(slide, "Left: actual output of scripts/demo.sh in the Docker image (no model calls). Right: the generated "
                       "report, docs/results/v4/index.html.")


def s7_architecture(slide):
    clear_body(slide)
    heading(slide, "Architecture diagram of the proposed solution")
    layers = [
        ("Generate", BLUE, "voxel.py · render.py · families/ (10 modules: sample, render, ask)"),
        ("Certify", BLUE, "certify.py (OR-Tools CP-SAT) · twin mirror solvers · pixel recount · segment walk · "
                          "occlusion-cycle check"),
        ("Validate", INK, "gates.py: G1 hashes · G2 byte rebuild · G3 certificate · G4 balance · G5 diversity · "
                          "fault injection · 54 pytest tests"),
        ("Evaluate", ORANGE, "eval/backends.py: claude / codex / agy CLIs in empty sandboxes · tool-use detection · "
                             "response cache · controls"),
        ("Analyse", ORANGE, "score.py (Wilson CI, ECE, PIA, prior pull) · report.py · breakpoint.py"),
        ("Deliver", GREY, "Dockerfile + scripts/demo.sh · Harbor export · webstudy (Vercel + Supabase)"),
    ]
    for i, (name, c, desc) in enumerate(layers):
        y = 1.28 + i * 0.62
        box(slide, 0.45, y, 1.55, 0.52, fill=c)
        text(slide, 0.5, y, 1.45, 0.52, name, size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)
        box(slide, 2.1, y, 7.45, 0.52, fill=LIGHT)
        text(slide, 2.25, y, 7.2, 0.52, desc, size=11.5, anchor=MSO_ANCHOR.MIDDLE)
    footer_note(slide, "Everything above the Evaluate layer runs with no model at all; models only ever see the image "
                       "and the question.")


def s8_tech(slide):
    clear_body(slide)
    heading(slide, "Technologies used in the solution")
    groups = [("Core", BLUE, ["Python 3.11", "NumPy", "cairosvg (exact SVG)", "Pillow", "OpenCV"]),
              ("Proof", BLUE, ["OR-Tools CP-SAT", "independent solvers", "pixel recount"]),
              ("Models (via CLIs)", ORANGE, ["Claude Code: Opus 5.5", "Codex: GPT-6 Luna", "Antigravity: Gemini 4 Hydrogen"]),
              ("Analysis", INK, ["matplotlib", "Wilson intervals", "calibration (ECE)"]),
              ("Delivery", GREY, ["Docker", "pytest", "Harbor export", "Vercel + Supabase"])]
    y = 1.3
    for name, c, chips in groups:
        text(slide, 0.45, y + 0.06, 1.9, 0.4, name, size=13, bold=True, color=c)
        x = 2.4
        for chip in chips:
            w = 0.25 + 0.075 * len(chip)
            box(slide, x, y, w, 0.45, fill=LIGHT)
            text(slide, x, y, w, 0.45, chip, size=11, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            x += w + 0.12
        y += 0.72


def s9_cost(slide):
    clear_body(slide)
    heading(slide, "Estimated implementation cost")
    stats = [("$7.85", "total model spend for every run in the project (1,189 uncached calls)", ORANGE),
             ("0", "API keys: models run through logged-in subscription CLIs", BLUE),
             ("~40 s", "to generate and certify 80 fresh items across all 10 families on a laptop", BLUE),
             ("340/340", "frozen items rebuild byte-identically inside the Docker image", INK)]
    for i, (big, small, c) in enumerate(stats):
        x, y = 0.45 + (i % 2) * 4.6, 1.3 + (i // 2) * 1.85
        box(slide, x, y, 4.45, 1.65, fill=LIGHT)
        text(slide, x + 0.25, y + 0.15, 4.0, 0.75, big, size=36, bold=True, color=c, font=HEAD)
        text(slide, x + 0.25, y + 0.95, 4.0, 0.6, small, size=12)


def s10_requirements(slide):
    clear_body(slide)
    heading(slide, "Hackathon deliverables: where each one lives")
    rows = [("Runnable source code", "README quick start · Dockerfile · scripts/demo.sh (one command, no model calls)"),
            ("Sample outputs", "data/v4 (120 items) + data/v2, data/v3 · runs/*.jsonl (every model answer) · "
                               "docs/results/v4/index.html · live BYOK site + leaderboard + human quiz"),
            ("Validation evidence", "runs/gates_v*.json · fault injection 15/15 (mutation testing) · 62 tests · "
                                    "tool-use exclusions · no-image controls"),
            ("Technical explanation", "docs/TECHNICAL.md: design decisions, assumptions, reused components, model "
                                      "choices, variation strategy, manual fixes"),
            ("Walkthrough demo", "video: generate → gates → evaluate → report, end to end")]
    for i, (k, v) in enumerate(rows):
        y = 1.3 + i * 0.74
        box(slide, 0.45, y, 2.45, 0.62, fill=BLUE)
        text(slide, 0.55, y, 2.25, 0.62, k, size=12, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
        box(slide, 3.0, y, 6.55, 0.62, fill=LIGHT)
        text(slide, 3.15, y, 6.3, 0.62, v, size=11.5, anchor=MSO_ANCHOR.MIDDLE)


def s11_results(slide, rows):
    clear_body(slide)
    heading(slide, "Results: tool-free, on 120 certified v4 items")
    cd = CategoryChartData()
    cd.categories = [n for _, n in FAMS]
    for m, name in MODELS:
        cd.add_series(name, [round(rows[(m, f)]["acc"], 3) for f, _ in FAMS])
    gf = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.4), Inches(1.2), Inches(6.0), Inches(3.85), cd)
    ch = gf.chart
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.TOP
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(10)
    for s, c in zip(ch.series, (BLUE, ORANGE, RGBColor(0x2E, 0x9E, 0x6B))):
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = c
        s.data_labels.show_value = True
        s.data_labels.number_format = "0%"
        s.data_labels.number_format_is_linked = False
        s.data_labels.font.size = Pt(8)
        s.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    va = ch.value_axis
    va.maximum_scale, va.minimum_scale = 1.0, 0
    va.tick_labels.number_format = "0%"
    va.tick_labels.number_format_is_linked = False
    va.tick_labels.font.size = Pt(9)
    va.major_gridlines.format.line.color.rgb = RGBColor(0xE3, 0xE3, 0xE3)
    ch.category_axis.tick_labels.font.size = Pt(9)
    o = {f: rows[("claude:opus", f)] for f, _ in FAMS}
    text(slide, 6.6, 1.3, 2.95, 3.7, [
        [("Bolt circle: ", {"bold": True, "color": ORANGE}), ("Gemini 1/24, GPT-6 Luna 2/24. The VLMBias failure, "
                                                              "reproduced with certified answers.", {})],
        [("Routing: ", {"bold": True, "color": ORANGE}), ("weaker models fall apart (12-24%); Opus traces 16 pipes.", {})],
        [("Vendors fail differently: ", {"bold": True}), ("Gemini wins spot (92%) but not scale (21%); "
                                                          "Luna the reverse (50%, 96%).", {})],
        [("Scale is our control: ", {"bold": True, "color": BLUE}), ("solvable on clean drawings, so the tasks are not "
                                                                     "rigged; it collapses on phone photos.", {})],
        [("Opus 5.5 leads ", {"bold": True}), (f"({sum(v['correct'] for v in o.values())}/{sum(v['n'] for v in o.values())}), "
                                               "weakest on impossible figures.", {})],
    ], size=10.5)
    footer_note(slide, "Opus ran 12-16 items per family (quota), so its bars are indicative. Chance: spot 33%, scale 25%, "
                       "impossible 50%. Mirror, match, count, section, assembly: v2-v3 results in docs/results.")


def s12_validity(slide):
    clear_body(slide)
    heading(slide, "Validity: every answer is proved, every run is checked")
    cards = [("Proof per item", BLUE, "Each proof shows the answer is decided by the image alone. Count: CP-SAT "
                                      "min = max. Mirror: two solvers agree. Routing: unlabelled segment walk. "
                                      "Impossible: the cycle, or a full depth order. Scale: re-measured."),
             ("Gates + mutation", BLUE, "G1 hash, G2 byte rebuild, G3 proof, G4 balance, G5 diversity. Fault injection "
                                        "catches 15/15 broken items. 340/340 rebuild byte-identically in Docker."),
             ("Controls", INK, "No image (scale: 7/24, chance), wrong image, geometry as text, reworded question, "
                               "circular option order, photocopy and phone-photo twins."),
             ("We caught the evaluator", ORANGE, "Gemini via its agent CLI wrote Python to count gear teeth. Tools "
                                                 "off, it answered 88 for a 75-tooth gear at 98% confidence. Every "
                                                 "call is now checked; any command excludes it.")]
    for i, (t, c, d) in enumerate(cards):
        x, y = 0.45 + (i % 2) * 4.6, 1.28 + (i // 2) * 1.9
        box(slide, x, y, 4.45, 1.75, fill=ORANGE_T if c == ORANGE else (BLUE_T if c == BLUE else LIGHT))
        text(slide, x + 0.2, y + 0.12, 4.05, 0.35, t, size=14, bold=True, color=c)
        text(slide, x + 0.2, y + 0.5, 4.05, 1.2, d, size=12)


def _line_or_bar(slide, kind, x, y, w, h, cats, series, title, color):
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series(title, series)
    gf = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = True
    ch.chart_title.text_frame.text = title
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(11)
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    s = ch.series[0]
    if kind == XL_CHART_TYPE.LINE_MARKERS:
        s.format.line.color.rgb = color
        s.format.line.width = Pt(2.25)
        s.marker.format.fill.solid()
        s.marker.format.fill.fore_color.rgb = color
    else:
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = color
    s.data_labels.show_value = True
    s.data_labels.number_format = "0%"
    s.data_labels.number_format_is_linked = False
    s.data_labels.font.size = Pt(9)
    s.data_labels.position = XL_LABEL_POSITION.ABOVE if kind == XL_CHART_TYPE.LINE_MARKERS else XL_LABEL_POSITION.OUTSIDE_END
    va = ch.value_axis
    va.maximum_scale, va.minimum_scale = 1.0, 0
    va.tick_labels.number_format = "0%"
    va.tick_labels.number_format_is_linked = False
    va.tick_labels.font.size = Pt(9)
    va.major_gridlines.format.line.color.rgb = RGBColor(0xE3, 0xE3, 0xE3)
    ch.category_axis.tick_labels.font.size = Pt(9)


def s13_findings(slide, a, pull, recs):
    clear_body(slide)
    heading(slide, "Findings: the dials move models to chance")
    lw = pull.get("codex:gpt-6-luna", {})
    wrong = [r for r in recs if not r["error"] and not r["correct"]]
    cw = sum(1 for r in wrong if (r["confidence"] or 0) >= 80)
    pts = [
        [("Prior pull: ", {"bold": True, "color": ORANGE}),
         (f"{lw.get('round_share_wrong', 0):.0%} of GPT-6 Luna's wrong hole counts are round numbers "
          f"(truth: {lw.get('round_share_truth', 0):.0%}).", {})],
        [("Overconfidence: ", {"bold": True, "color": ORANGE}),
         (f"{cw} of {len(wrong)} wrong answers came with 80%+ confidence.", {})],
        [("Limits: ", {"bold": True, "color": GREY}),
         ("voxel and shaft parts, not free-form CAD; Opus sampled at 12-16 items per family; no human "
          "baseline yet (solvability is proved, not measured on people).", {})],
    ]
    text(slide, 0.45, 1.25, 3.0, 3.8, pts, size=12.5)
    _line_or_bar(slide, XL_CHART_TYPE.COLUMN_CLUSTERED, 3.55, 1.2, 3.0, 3.75, ["Clean", "Photocopy", "Phone photo"],
                 [9 / 20, 5 / 20, 3 / 20], "Medium dial: GPT-6 Luna, same items", ORANGE)
    _line_or_bar(slide, XL_CHART_TYPE.LINE_MARKERS, 6.6, 1.2, 2.95, 3.75, ["2", "4", "6", "8"],
                 [0.5, 0.5, 0.5, 0.0], "Pipes to trace: GPT-6 Luna", BLUE)
    footer_note(slide, "Medium: runs/v4m.jsonl (20 items x 3 media). Pipes: thirdangle breakpoint, runs/breakpoint_routing_codex "
                       "(4 items per step; 2 pipes = chance 50%).")


def main(template, assets, out):
    a = Path(assets)
    prs = Presentation(template)
    rows, pull, recs = results()
    s = list(prs.slides)
    s1_title(s[0])
    s2_brief(s[1], rows, a)
    s_anatomy(s[2], a)
    s_impact(s[3])
    s3_opportunity(s[4])
    s4_features(s[5], a)
    s5_flow(s[6])
    s6_wireframes(s[7], a)
    s7_architecture(s[8])
    s8_tech(s[9])
    s9_cost(s[10])
    s10_requirements(s[11])
    s11_results(s[12], rows)
    s12_validity(s[13])
    s13_findings(s[14], a, pull, recs)
    prs.save(out)
    print("saved", out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
