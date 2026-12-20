# Animated Pipeline Deck: Reusable Spec

A recipe for rebuilding the **Third Angle** deck (`third-angle-pipeline1.pptx`) for a different project.
Give this file to Claude (or any AI/dev) together with a filled-in **Project Brief** (section 1).
Everything the deck looks like and how it moves is defined below, so only the content changes.

> Before building, Claude must load the skills listed in section 0.
>
> How to use: copy section 1 into a new message, fill it in, attach this file, and say
> *"Build the deck described in ANIMATED_DECK_SPEC.md for this project as a .pptx."*

---

## 0. Skills to load BEFORE building (mandatory order)

Do not start building until these skills have been loaded and read (in Claude Code: `/skill-name`, or the Skill tool;
in claude.ai: enabled under Customize > Skills). If one is missing, say so and continue with the others.

| Order | Skill | Why it is needed here |
|---|---|---|
| 1 | **pptx** (Anthropic's PPTX skill) | Required. Defines how to create, edit, validate and render `.pptx` files (pptxgenjs gotchas, `validate.py`, rendering to images). Everything in sections 2-6 is built on top of it. |
| 2 | **impeccable** | Design quality gate. Use `/impeccable critique` on the slide plan and `/impeccable polish` on the rendered slides. Avoids generic "AI slop" layouts, checks hierarchy, spacing, color and typography against section 2 and 3. |
| 3 | **ui-ux-pro-max** | Reference for type scale, color contrast and accessibility, chart choice, and icon and motion guidelines. Use it to pick the visual for each step slide (section 4) and to check contrast and readability. |
| 4 | **frontend-slides** | Only if the user also wants an HTML/web version of the deck, or wants to convert this `.pptx` to a browser presentation. Also a source of animation ideas (`animation-patterns.md`). Skip it when only a `.pptx` is requested. |
| 5 | **humanizer** | Final text pass. Run on the title-slide subtitle, captions, closing statement and **speaker notes** so the wording sounds like a person wrote it (no "not X but Y", forced triads, filler, inflated claims). Never change numbers, names or URLs. |

Workflow with the skills:
1. Load `pptx`, then read section 1 (brief) and sections 2-5 of this file.
2. Plan the slides (recipe per step), then run `/impeccable critique` on the plan. Adjust.
3. Build, validate and render (section 6).
4. Run `/impeccable polish` and the `ui-ux-pro-max` checks on the rendered images. Fix, re-render only changed slides.
5. Run `humanizer` over all text and notes, apply, rebuild, validate again.
6. Deliver the `.pptx` and say which skills were used.

If a skill's advice conflicts with this spec (colors, fonts, chrome names, animation system), **this spec wins**;
the skills improve execution, they do not replace the design system.

---

## 1. Project Brief (fill this in per project)

```
PROJECT NAME:            e.g. Delhi Times
EVENT / TRACK / TAGLINE: e.g. Hackathon 2026 · Track 2
ONE-SENTENCE PITCH:      3 short lines max (title slide subtitle)
WEB ADDRESS / CONTACT:   e.g. delhitimes.vercel.app
NUMBER OF STEPS (N):     8-10 recommended (the original has 10)
PIPELINE STEPS, in order (name, one-line purpose, the key visual, 3-6 real facts/numbers):
  1. <Step name> | <what happens> | <visual idea> | <facts>
  2. ...
"NO-MODEL / SAFE ZONE" BRACKET: which steps get the bracket label (original: "Steps 1 to 6: no model is called"), or "none"
CLOSING STATS (3-4 big numbers with labels):  e.g. $0 | 0.72 s | 15/15 | 200/200
CLOSING STATEMENT (3 short lines):
ACCENT COLOR (optional, default purple 7C3AED):
```

Rules for the content you write:
- Every number must come from the project. Never invent figures. Mark anything illustrative with the
  "Illustrative item" tag (top right).
- One message per slide. Titles are 1-3 words (the step name), not sentences.
- Every slide gets speaker notes: 2-4 sentences that narrate the slide in plain language.

---

## 2. Format

| Item | Value |
|---|---|
| Size | 16:9, **13.333 x 7.5 in** (12192000 x 6858000 EMU) |
| Slides | N step slides + 1 title (dark) + 1 closing (dark) = **N + 2** (original: 12) |
| Theme name | any; keep the colors and fonts below in the theme so recoloring works |
| Heading font | **Georgia** (titles, big numbers, closing statement) |
| Body font | **Arial** (labels, captions, chips) |
| Mono font | **Courier New** (code, seeds, file names, API keys, URLs, "ANSWER: C" style outputs) |

### Colors (theme slots, hex)

| Role | Hex | Use |
|---|---|---|
| dk1 ink | `0A0A0A` | Titles on light, dark slide background |
| lt1 white | `FFFFFF` | Light slide background, text on dark |
| dk2 | `27272A` | Dark cards on dark slides |
| lt2 | `F4F4F5` | Light cards, tracks of bars |
| accent1 purple | `7C3AED` | Brand accent: step label, active dot, key numbers |
| purple mid / dark | `8B5CF6` / `6D28D9` | Strokes, fills, emphasis |
| purple tints | `A78BFA`, `C4B5FD`, `EDE9FE` | Chip borders, chip fills, soft backgrounds |
| muted gray | `6B6B73` | Captions, inactive dots, secondary text |
| rule gray | `E4E4E7` / `D9D9DE` | Hairlines, card borders |
| good green | `15803D` (fill tint `16A34A`) | Pass / correct / proved |
| bad orange-red | `C2410C` (`EA580C`) | Fail / wrong / dropped |
| vendor colors (optional) | `D97757`, `10A37F`, `1A73E8` | One color per compared model/vendor |

Swap the purple family for the project's accent; keep green = good, orange = bad.

### Type sizes (points)

Slide title 36 (Georgia bold) · title-slide headline 33-36 · big stat 36-48 Georgia ·
body/labels 11-15 · chips and card captions 10-12 · mono strings 10-12 · progress labels 9-10.
Nothing below 9 pt.

---

## 3. Fixed chrome on every step slide (this is what makes it feel like one machine)

All of these shapes are **named with a `!!` prefix and are identical in name on every step slide**.
That is what lets PowerPoint's **Morph** transition slide the dots and fill from step to step.

| Shape name | Position (in) | What it is |
|---|---|---|
| `!!hdrStep` | x 0.83, y 0.61 | "Step k of N", Arial 10-11 bold, accent color |
| `!!hdrTitle` | x 0.83, y 0.88 | Step name, Georgia 36 bold, ink |
| `!!illus` | x 11.45, y 0.65 (right-aligned, 1.05 wide) | Small tag "Illustrative item". Only on slides showing an example; omit on data slides |
| `!!progBase` | x 1.46 to 11.88, y 6.94 | Thin gray line (the track), full width |
| `!!progFill` | starts x 1.46, y 6.94 | Accent line from the first dot to the **current** dot (grows each slide) |
| `!!dot1` ... `!!dotN` | evenly spaced along the track, y ~6.88 | Small circles. Done = filled accent, small (0.12). **Current = filled accent and bigger (0.18)**. Upcoming = white fill with gray stroke |
| `!!lab1` ... `!!labN` | under each dot, y 7.11 | Step names, Arial 9-10. Current one is bold and accent color, others muted gray |
| `!!progBracket` | y 6.63, thin | Bracket spanning the first K dots (only if the brief has a bracket) |
| `!!progBracketLabel` | y 6.43, centered over bracket | Text such as "Steps 1 to 6: no model is called", Arial 10 muted |

Per-slide change: only `!!hdrStep` text, `!!hdrTitle` text, the length of `!!progFill`, which dot is enlarged,
and which label is bold. Keep everything else byte-identical in position so Morph is smooth.

Below the hero visual, centered: one **caption line** (Arial 12-13, muted gray) that states the takeaway in one sentence.

---

## 4. Slide recipes

Use a different recipe for each step so the deck never repeats a layout. Pick the closest match for each project step.

1. **Title (dark `0A0A0A`).** Small purple kicker line (event · track, Arial 11 bold, letter-spaced) at top-left.
   Huge Georgia white project name (about 54-60 pt). Three-line subtitle (Arial 16-18, light gray) that says what the project makes,
   proves and measures. Small gray line at the bottom ("The pipeline, from X to Y"). Right side: a decorative outline
   motif built from the project's own symbol (original: faint isometric cube outlines). **No progress bar.**
2. **Process in one line** (original "Seed"). Left: monospace formula in big purple (`seed = 48213`). Center: rounded
   box with function name + small caption. Right: 3-4 small output chips fanned out with connector lines. Caption below.
3. **Hero object** (original "Part"). Large illustration of the thing (built from many named sub-shapes) on the left;
   on the right a short label ("Each family builds its own shape") above 3-4 chips.
4. **Pipeline strip + dials** (original "Drawing"). Top: row of 3-4 mono pills joined by arrows (`render.py → SVG → PNG`).
   Center: the output artifact, with 2-3 stacked/rotated variants of it (clean, noisy, photo). Bottom-left: labeled chip
   groups for options ("Projection", "Medium").
5. **Three comparison cards** (original "Proof"). Three equal white cards with border, each with a header line
   ("Count · CP-SAT solver"), a mini visual (bars / numbers / ring) and a one-line verdict in green. Under them one
   result strip with a rejected case (orange x) and a kept case (green check) joined by an arrow.
6. **Gates / checklist** (original "Five gates"). Five tall rounded green-bordered columns (G1..G5), each with a check
   mark and a 2-line label under it. A thin line runs behind them; a small item icon moves across (path animation).
7. **Grid + test** (original "Freeze and fault test"). Left: big dense grid of small squares (all items, e.g. 20x10)
   in accent color. Right: 3 rows "wrong thing → caught by G2" (orange chip → arrow → green chip), then a big green
   fraction in Georgia (`15 / 15`) with label.
8. **Fan-out to vendors** (original "Model runs"). Left: input node. Middle: 3 vendor cards in vendor colors with name +
   "via tool". Right: output boxes in mono (`ANSWER: C | CONFIDENCE: 85`). One of them orange-bordered for the exception.
9. **Scoreboard** (original "Scoring"). Horizontal bar groups on `F4F4F5` tracks, bar color per vendor, value text
   right-aligned in mono (`146 / 200`). Right column: "Beyond accuracy" chips and one orange callout box with a big stat.
10. **Two experiment cards + dials** (original "Hardening"). Left: semicircle gauge. Middle/right: two white cards,
    each a mini experiment with before → after numbers; a small purple takeaway at the bottom of each.
11. **Architecture / live site** (original "Live site"). A browser-window mock (3 dots + URL bar in mono) on the left
    with tabs as chips and a form inside. Right: stacked service cards (Vercel / Render / Supabase) each in its own
    color with a one-line job. Thin connector lines from the mock to each card.
12. **Closing (dark).** 3-4 stat cards in a row (`dk2` fill, big Georgia number, tiny gray label), then the 3-line
    closing statement (Georgia 24 bold, white, line-by-line), project name, URL in mono, and the same decorative motif
    as slide 1 (bottom-right).

If the project has fewer than 10 steps, drop recipes. If a step does not fit any recipe, use recipe 5 (cards) or 2 (flow).

---

## 5. Animation system

### 5.1 Transitions (between slides)

| Slide | Transition |
|---|---|
| 1 Title | `fade`, `spd="slow"` |
| 2 first step | `push dir="u"` (slides up from below), `spd="slow"` |
| 3 to last step | **Morph by object** (`spd="slow"`), with fade fallback |
| Closing | `fade thruBlk="1"` (fade through black), `spd="slow"` |

Morph XML (put right after `<p:clrMapOvr>`, before `<p:timing>`):

```xml
<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">
  <mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">
    <p:transition spd="slow"><p159:morph option="byObject"/></p:transition>
  </mc:Choice>
  <mc:Fallback><p:transition spd="slow"><p:fade/></p:transition></mc:Fallback>
</mc:AlternateContent>
```

Morph matches shapes **by name**, so keep the `!!...` chrome names identical across slides. Hero objects that continue
from one slide to the next (e.g. the part shape becoming the drawing) should be given a shared `!!` name too.

### 5.2 Entrance choreography on every slide (no clicks)

Each slide plays one auto-start sequence when it appears:

1. Outer par: `<p:cond delay="indefinite"/>` plus `<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>` so it starts by itself.
2. First effect is `nodeType="afterEffect"` (delay 300), **all others `withEffect`** with their own `delay` to stagger.
3. Order of appearance, always:
   `header (title, step label)` → `main illustration, built left to right / top to bottom` → `callout / result` → `caption last`.
4. Delays: first at 0-300 ms, then steps of **100-250 ms** between related items, a **gap of 500-1000 ms** before a new
   phase. Slides run about 3-7 seconds in total, then rest.
5. Durations: fades 250-500 ms, wipes 500 ms, hero pieces up to 1000 ms.
6. Repeated items (dots of a grid, rows of chips) use `<p:iterate type="lt"><p:tmAbs val="240"/></p:iterate>`
   to ripple in one by one, instead of dozens of separate delays.
7. Add a `<p:bldLst>` with `<p:bldP spid=".." grpId="0" animBg="1"/>` for every animated text shape.

### 5.3 Effect vocabulary (what the original uses, by `presetID`)

| Effect | presetID / class / subtype | Use for |
|---|---|---|
| **Fade** | 10 / entr / 0, `animEffect filter="fade"` dur 250-1000 | Default for text, cards, chips |
| **Descend / float-in** | 42 / entr / 0, fade + `ppt_y` from `#ppt_y+.06` to `#ppt_y`, `decel="100000"` | Titles, hero objects, anything that should settle into place |
| **Wipe from left** | 22 / entr / 8, `filter="wipe(left)"` dur 500 | Bars, progress lines, arrows, connectors |
| **Zoom / grow** | 53 / entr / 16, animate `ppt_w` and `ppt_h` from 0 | Dots, check marks, badges, rings |
| **Appear** | 1 / entr / 0 | Many tiny cells in a grid (with iterate) |
| **Fade out** | 10 / exit / 0 | Removing a rejected item or a state you replace |
| **Pulse** | 6 / emph / 0, `animScale by x=112000 y=112000 autoRev="1"` dur 300 | Highlight the key number or card once |
| **Spin** | 8 / emph / 0, `animRot by="64800000"` dur 2200 | Gauge needle, rotating mirror/rotation demos |
| **Motion path** | 0 / path / 0, `animMotion origin="layout" path="M 0 0 L 0.84 0 E"` dur 5300 | An item travelling along a pipeline (gates slide) |

Fade effect template (copy for each shape, change `spid`, `delay`, `dur`, ids must be unique per slide):

```xml
<p:par><p:cTn id="5" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="withEffect">
  <p:stCondLst><p:cond delay="600"/></p:stCondLst>
  <p:childTnLst>
    <p:set><p:cBhvr><p:cTn id="6" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>
      <p:tgtEl><p:spTgt spid="29"/></p:tgtEl>
      <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>
      <p:to><p:strVal val="visible"/></p:to></p:set>
    <p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="7" dur="400"/>
      <p:tgtEl><p:spTgt spid="29"/></p:tgtEl></p:cBhvr></p:animEffect>
  </p:childTnLst></p:cTn></p:par>
```

Wrapper around all effects of a slide:

```xml
<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
 <p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>
  <p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>
    <p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>
   <p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
     <!-- effect pars go here -->
   </p:childTnLst></p:cTn></p:par>
  </p:childTnLst></p:cTn></p:par>
 </p:childTnLst></p:cTn>
 <p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
 <p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>
</p:childTnLst></p:cTn></p:par></p:tnLst>
<!-- <p:bldLst> ... </p:bldLst> -->
</p:timing>
```

---

## 6. Build procedure (for the AI)

0. Load the skills in section 0 in the stated order.
1. Read this spec and the filled brief. Plan the N + 2 slides, assigning a recipe (section 4) to each step.
2. Build the static slides at 13.333 x 7.5 in with **pptxgenjs** (or python-pptx). Give **every** shape a meaningful
   `objectName` / name. Chrome shapes use the exact `!!` names from section 3. Animated shapes: prefix content names with
   the slide number (e.g. `05 card 1`) so they are easy to find.
3. Put the theme colors and fonts from section 2 into the theme (`applyTheme`), and use scheme colors in shapes.
4. Add speaker notes to every slide.
5. Post-process with **python-pptx + lxml** (a short script of about 60 lines; see the XML templates below):
   - read each slide's shape ids by name,
   - insert the transition (section 5.1) after `clrMapOvr`,
   - build `<p:timing>` from an ordered list `[(shape_name, effect, delay_ms, dur_ms)]` per slide, following 5.2 and 5.3.
6. Validate: `python scripts/office/validate.py deck.pptx`. Render to images and check every slide for overflow,
   overlap, and that the progress bar moves correctly slide to slide.
7. Reminder: LibreOffice previews do not play animations or Morph. Test in PowerPoint slideshow mode
   (F5). Morph needs PowerPoint 2019 / Microsoft 365; older versions fall back to fade.

---

## 7. Quality checklist

- [ ] Title slide and closing slide are dark; all step slides are white.
- [ ] Progress bar: correct dot enlarged, fill reaches it, current label bold, bracket only over the intended steps.
- [ ] Each step slide uses a different layout from its neighbours.
- [ ] Every number traced to the project brief; illustrative visuals carry the "Illustrative item" tag.
- [ ] Caption line present and short; titles are 1-3 words and do not end with a period.
- [ ] Green means good, orange means bad, everywhere.
- [ ] Animations auto-play in the order header → illustration → result → caption, within about 7 s per slide.
- [ ] Speaker notes on every slide.
- [ ] Skills from section 0 were loaded; impeccable critique/polish and humanizer passes were done.
- [ ] Validation passes; opens in PowerPoint without a repair prompt.
