<img src="docs/assets/logo.svg" width="28" height="28" align="left"/>

# Third Angle

**A visual task factory for engineering drawings. It draws parts the way a drafting textbook does,
asks the questions a machinist must get right, and proves with a solver that every drawing decides
its answer.**

Frontier models read clean charts and gauges at 90-100%. Engineering drawings ask for something else:
combining three 2D views into one 3D part, mental rotation, and telling a part from its mirror image.
Errors there mean a wrong part gets made. Third Angle generates these tasks without limit from a seed,
certifies each one without any model, and measures where models break.

**Demo video:** https://youtu.be/0AGB5gMMv7U

**Why trust the numbers below:** every certified item passes every gate (byte-identical rebuilds in the Docker image, pixel-identical
elsewhere: other machines draw the same lines with tiny font and anti-aliasing differences); fault injection catches every corrupted item we throw at it (wrong answer, swapped
image, tampered certificate — see [`runs/gates_v4.json`](runs/gates_v4.json)); and the evaluator itself is
checked — we caught Gemini's agent CLI writing Python to solve a task with tools nominally off, and every
reported call since is tool-use-checked (details below).

## Results

**v4 (200 certified items, five research-driven families, every call checked for tool use).** Full report:
[`docs/results/v4/index.html`](docs/results/v4/index.html).

![Accuracy by family](docs/results/v4/accuracy_by_family.png)

| Family | Claude Opus 5.5 | Gemini 4 Hydrogen | GPT-6 Luna | Chance | Most-common answer |
| --- | --- | --- | --- | --- | --- |
| Bolt circle (61-140 holes or teeth) | 30/40 | **1/40** | **3/40** | ~0% | 2/40 (5%) |
| Pipe routing (10-16 pipes) | 27/40 | **8/40** | **3/40** | 6-10% | 5/40 (12.5%) |
| Spot the error | 29/40 | 36/40 | 20/40 | 33% | 20/40 (50%) |
| Scale reading (options 2-8% apart) | 37/40 | **9/40** | 39/40 | 25% | 12/40 (30%) |
| Impossible figure | 23/40 | 19/40 | 19/40 | 50% | 20/40 (50%) |

*Most-common answer* is the score of a "model" that always gives the single most common correct answer in
that family (computed from the answer keys in `data/v4`; the report tables now show it beside every score as
`baseline_acc`). On spot the error the floor is 50%, not 33%, so GPT-6 Luna's 20/40 is exactly at that floor,
and on impossible figures both Gemini and Luna (19/40) sit just under it.

What the numbers show:
- **Counting against expectation fails.** On bolt circles, Gemini and GPT-6 Luna are right 1 and 3 times in
  40, and 95% of Luna's wrong counts are round numbers (truth: 30%): the VLMBias failure, reproduced with
  certified answers.
- **Overconfidence.** 130 of 297 wrong answers came with 80%+ stated confidence; Gemini was that sure on 39 of
  its 39 wrong bolt-circle answers.
- **Vendors fail differently.** Gemini is strong on spot the error (90%) and weak on scale (22%); GPT-6 Luna
  is the reverse (50%, 98%). Opus 5.5 leads overall (146/200) and is weakest on impossible figures (23/40).
- **Dials work, and expose another vendor difference.** GPT-6 Luna collapses as the medium degrades: 45% clean,
  25% photocopied, 15% as phone photos. Gemini barely moves on the same items: 45%, 45%, 40%
  (`runs/v4m.jsonl`, [`docs/results/v4/index.html`](docs/results/v4/index.html)). Breaking-point search: Luna
  is at chance tracing 2 pipes and at 0% by 8 (`runs/breakpoint_routing_codex/`).
- **We caught the evaluator.** With tools allowed, Gemini (via its agent CLI) wrote Python to count gear
  teeth and scored 100%. Tools off, it answered 88 for a 75-tooth gear at 98% confidence. Every reported call
  is tool-free; any call that ran a command is excluded (`trial2_tooluse.jsonl` is kept as evidence).
- **Closing the loop, honestly.** Every eval above stops at the gap. We also tested whether the factory that
  proves a model is broken can generate the data that fixes it: four worked examples of a counting method
  (fresh seeds, never a real test item) shown before the same 24 certified bolt-circle questions. It didn't
  move the weak models: GPT-6 Luna stayed at 2/24 (8%) before and after; Gemini moved from 1/24 (4%) to 3/24
  (12.5%), inside the noise (95% CIs overlap). 36% of Luna's and 19% of Gemini's wrong *coached* answers
  exactly equal one of the four examples' own numbers (75, 83, 84, 123) rather than the item's true count —
  both partly borrowed an example instead of applying the method, the same prior-pull bias as above,
  strong enough to survive being handed the method in writing. Opus, already strong on this family, barely
  moved either (9/12 baseline on this subset to 19/24 coached, overlapping CIs) and never showed the
  borrowing pattern (0/5 wrong answers matched an example) — coaching neither helps nor hurts a model that's
  already applying its own correct method (`thirdangle teach`, `runs/teach_boltcircle.jsonl`,
  [`docs/results/v4/teach_boltcircle.json`](docs/results/v4/teach_boltcircle.json)).

Earlier sets (v2: mirror, match, count; v3: section, assembly) are in [`docs/results/index.html`](docs/results/index.html).
On v2, Gemini 4 Hydrogen scored 22/22 mirror L1-4 and 81% match L3-4 while GPT-6 Luna was at or below chance;
those Gemini runs predate the tool-use check.
Claude Opus 5.5 (tools off): v2 mirror 22/24 and match 70/97 (its count calls all errored and are not
scored); v3 section 24/24 and assembly 9/24 (`runs/v2.jsonl`, `runs/v3.jsonl`).

**Live prototype:** [thirdangle-study.vercel.app](https://thirdangle-study.vercel.app) opens on the **Factory**
tab, which calls the real pipeline on a server ([`space/app.py`](space/app.py), deployed from
[`Dockerfile.api`](Dockerfile.api) to Render; API docs at
[third-angle-factory.onrender.com/api/docs](https://third-angle-factory.onrender.com/api/docs)). Pick any family,
level, seed and medium to generate a task, see its solver certificate and gates G1-G3 run on it, corrupt it three
ways and watch the gates reject each copy, or build and download a fresh gated set. A **Failure gallery** tab
shows certified v4 items models got wrong at 80%+ confidence. The free server sleeps when idle; the page shows a
wake-up countdown (about a minute) and everything else on the site works without it.

**Try a model yourself:** [thirdangle-study.vercel.app](https://thirdangle-study.vercel.app) runs a model of
your choice (paste a Claude, GPT or Gemini API key) against a sample of the certified v4 items, live in the
browser, scored by the same parser as this report. Invalid keys and models that don't accept images are
caught and explained inline; your key is forwarded to the provider for one request and never stored. A
"Coach it first" toggle shows the model the same four worked bolt-circle examples before a bolt-circle
question, so you can watch the closing-the-loop result for yourself. The same page has a leaderboard tab
comparing every model we've tested, with charts by family, by level and by calibration.

## Demo Lab (local, live)

A local page that walks one seed through the whole pipeline: a 3D, orbit-able model of the part (voxel
families), the exact PNG/SVG drawings, the solver certificate, gates G1-G3, fault injection and a model's answer.

```bash
uv pip install -e ".[dev,demo]"
scripts/demo_lab.sh            # http://127.0.0.1:8765
```

Pick a family, level and medium, then a random or typed seed, and press **Run pipeline**; the same seed always
rebuilds byte-identical images (shown as two matching SHA-256 hashes). **Frozen item** loads one of the 420
frozen v2/v3/v4 items and replays what Claude Opus, Gemini and GPT-6 Luna answered. **Ask model** makes a live
call from a key in `.env` (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY` or `GEMINI_API_KEY`; the key stays in the server
process); replay needs no key. Bolt circle, routing, spot, scale and impossible figure are 2D drawings, so they show
the PNG and certificate with no 3D panel.

## Model failure explainability

Accuracy tells you *that* a model failed. The live site's **Why it failed** tab and
[`docs/EXPLAINABILITY.md`](docs/EXPLAINABILITY.md) go further: a pipeline that localizes *where* in the task
each failure happened, with each stage independently checkable, not just read from the model's own narration.

1. **Blank-image gate.** Swap the real drawing for a plain white image of the same size. If accuracy barely
   moves, the model wasn't using the picture either way — skip the deeper stages for that family, they'd be
   measuring guesswork, not perception.
2. **Certificate / chain grading.** Every family's generator can expose its own intermediate ground truth —
   count's three orthographic views, bolt circle's four quadrant counts, scale's one measured ratio — as a
   `text_only` field. Making the model transcribe that same intermediate before answering, then diffing it
   cell-by-cell against the generator's known-correct value, splits a wrong answer into **perception** (it
   misread a step) vs. **combination** (every step read right, final answer still wrong) —
   [`thirdangle/eval/certify_grade.py`](thirdangle/eval/certify_grade.py) (count) and the generalized
   [`thirdangle/eval/diagnose.py`](thirdangle/eval/diagnose.py) (any family with a chain).
3. **Causal fix.** Hand the model its own `text_only` field — the correct intermediate, in plain text, no
   image — and see if it now gets the final answer right. This is a controlled intervention, not a guess: if
   handing back the correct reading doesn't fix it, perception wasn't the real bottleneck.
4. **Self-breakdown (all 10 families, no ground truth required).** Send every wrong answer back with one
   instruction — break your own reasoning into explicit sub-questions, answer each, then combine them — and
   check whether that alone lets the model catch its own mistake. Cheaper and family-agnostic, but it's the
   model's self-report, not a checked verdict; read it alongside stage 2, never instead of it.
5. **Mechanistic cross-check (open-weight models only).** Closed APIs give no internals, so this runs on
   Qwen2.5-VL-3B: attention-rollout heatmaps over the image at answer time, and a logit-lens readout of every
   layer's top prediction, to see whether the internal signal matches the behavioral "perception failure"
   diagnosis from stage 2 (`scripts/qwen_attention_case_study.py`, `scripts/qwen_logit_lens.py`).

Coverage today: stage 1 and stage 4 already run on all 10 families; stage 2/3 are fully evidenced for `count`
(Haiku 0%→81%, Sonnet 25%→100% once given the correct views) and now also for `boltcircle`/`scale`
(`boltcircle`: 92.5-97.5% perception failure across Haiku/Sonnet/Opus, ~0% combination failure, every tier back
to ~100% once given the correct quadrant counts) — see [`docs/EXPLAINABILITY.md`](docs/EXPLAINABILITY.md) for the
full tables, the remaining open items, and what each additional family would cost to run.

## Quick start

```bash
docker build -t thirdangle .
docker run --rm thirdangle      # generate all 15 families -> gates + fault injection -> tests -> report (no model calls)
```

Without Docker:

```bash
uv venv .venv -p 3.11 && . .venv/bin/activate
uv pip install -e ".[dev]"
thirdangle generate --out data/demo --per-level 2 --families mirror,match,count,section,assembly,boltcircle,routing,spot,scale,impossible,depth,shadow,laser,rowshift,uniqueshape
python -m thirdangle.gates data/demo        # model-free validation + fault injection
thirdangle eval --data data/v4 --models agy:gemini-4-hydrogen-medium,codex:gpt-6-luna,claude:opus
thirdangle report --runs runs/v4.jsonl
thirdangle breakpoint --family routing --model codex:gpt-6-luna
thirdangle harbor --data data/v4 --out out/harbor   # export as Harbor tasks
pytest -q                                   # 257 tests
```

Models run through their logged-in command-line tools (`claude`, `codex`, `agy`) in empty temporary
directories, told not to use tools, and checked: agy writes a per-call log and codex streams JSON events, so
any executed command marks the call `tool_use` and excludes it. The claude backend sends the image inline with
every tool disabled. Every response is cached by a hash of model, prompt and image.

**Don't want to set up those CLIs?** Every backend above has a CLI-free twin that needs only an API key:

```bash
echo 'ANTHROPIC_API_KEY=sk-ant-...' >> .env   # or OPENAI_API_KEY / GEMINI_API_KEY
thirdangle eval --data data/v4 --models claude-api:claude-opus-4-5,openai-api:gpt-5,gemini-api:gemini-2.5-pro
```

`openai-api` also reads `OPENAI_BASE_URL`, so it works against OpenRouter, a local vLLM/Ollama server, or any
other OpenAI-compatible endpoint, not just OpenAI itself. Same cache, same scoring, same report either way --
pick whichever is less friction for you, or mix both kinds of backend in one `--models` list.

Design decisions, assumptions, model choices and manual fixes: [`docs/TECHNICAL.md`](docs/TECHNICAL.md).

## How it works

1. **Generate.** A seed builds a voxel part (Shepard-Metzler arm figures or milled block parts).
2. **Render.** An exact renderer draws three-view sheets (visible lines from depth jumps, hidden lines
   dashed from 3D feature edges, first- or third-angle layout with the ISO symbol) and shaded or
   line-only isometrics.
3. **Ask and certify.** Each family writes a question and proves its answer without any model.
4. **Validate.** Gates rebuild every item from its seed (byte-for-byte in Docker) and re-check the certificate each family defines. Section and assembly have the rebuild gate but no family-specific third check.
5. **Measure.** Models answer the frozen items (people can take the v2 items in the hosted study; v3 and v4 have no human baseline); the report shows accuracy by
   difficulty with 95% Wilson intervals.

### Task families

| Family | Question | Skill | Certificate |
| --- | --- | --- | --- |
| Mirror (6 levels) | Is B the same object rotated, or its mirror image? L6: which of four is the mirror? | Mental rotation, chirality | Part is chiral; two independent solvers agree (canonical form over 24 rotations; signed-permutation search with determinant sign); every cube visible |
| Match (4 levels) | Which isometric (A-D) shows the part in this three-view drawing? | Views to 3D | Every distractor provably draws differently in some view (exact edge comparison), is not the same part rotated, and looks different (raster check) |
| Count (4 levels) | How many cubes make the part? | Combining views | CP-SAT proves min = max cubes over every part that fits the silhouettes |
| Section (4 levels) | Which hatched shape is cross-section A-A? | Reading a cutting plane | CP-SAT proves every part that fits the drawing has the same section |
| Assembly (4 levels) | Which piece completes the block? | Mating parts | Exhaustive search over 24 rotations and all offsets |
| Bolt circle (4 levels) | How many holes / teeth? (61-140, three close rings, gears, holes left out) | Counting against expectation | Generator count = independent pixel recount along the pitch circle |
| Pipe routing (4 levels) | Inlet k reaches which outlet? (10-16 pipes, 12-20 bends per pipe) | Path tracing | Geometry check (no shared tracks, crossings only at right angles) + walk over unlabelled segments |
| Spot the error (4 levels) | Which view is drawn wrongly? | Checking views against a part | Exact line-set diff: only the answer view differs; every cube visible in the picture |
| Scale (4 levels) | Drawn to scale, one dimension given: how long is "?" | Metric reading | Generator length = recomputed from the generator's own drawn coordinates (not read back from the picture) |
| Impossible (4 levels) | Could these cubes exist in 3D? | Global consistency (Penrose-style) | Possible iff the "drawn in front of" relation has no cycle: the cycle, or a full depth order |
| Depth order (4 levels, F11) | Which lettered post is nearest to (or farthest from) the camera? Size says one thing, the floor another | Depth from the ground plane against the size cue | Base rows of the posts read back from the pixels give the same depths as the generator (floor model z = f*h/(y - horizon)); the "bigger is closer" answer is computed and must differ |
| Shadow match (4 levels, F12) | Which picture shows the shadow this stack of cubes casts (sun 45 degrees up, direction on the arrow)? | Projecting a 3D solid onto the ground | Two independent solvers (swept convex hulls and a ray-march toward the sun) agree on the true shadow; two pixel readers pick the same panel as the generator; every distractor differs by at least 250 px |
| Laser and mirrors (4 levels, F13) | Which port does the beam leave by? | Following a reflected path | Grid trace, exact rational ray trace and a read of the drawn mirrors agree; the beam never goes straight across; decoy mirrors are off the path |
| Row shift (4 levels, F14) | Each row of the pixel picture was slid sideways with wrap-around: which pictures could result? (select all) | Pixel-level reasoning | Two row-equivalence solvers (brute-force slides, canonical rotation) and a pixel re-read give the same valid set; every other option is invalid under both |
| Unique shapes (4 levels, F15) | How many different shapes are on the sheet (copies are only turned)? | Dense counting with a visual equivalence rule | The generator's count equals a recount from the pixels alone (outline overlap at the best rotation); different shapes differ by at least the level's gap, mirror images included; copies match their shape within 8% |

### Why these families

The last five families each target a failure reported in 2026 research, moved into the drawing domain. Every
family exists because a paper found the gap first, not because it looked good in a demo:

| Failure mode | Source | Family |
| --- | --- | --- |
| Models give the memorised count of a familiar object, not the one drawn | [VLMBias](https://vlmsarebiased.github.io/) (GPT-6 Astra: 92% of wrong answers are the memorised value) | Bolt circle |
| Models follow a line, then jump to a nearby one; accuracy collapses with density | [VLMs Trace Without Tracking](https://arxiv.org/abs/2605.15672) | Pipe routing |
| Fine-grained discrimination far below humans (Fable 5: 70 vs 96.5) | [Hard Vision, Easy Vision](https://arxiv.org/abs/2609.35718) | Spot the error |
| Largest gaps where tasks need metric geometric accuracy | same | Scale |
| Logic collapses on illusions and anomalies, chain-of-thought does not help | [VIA-Bench](https://arxiv.org/abs/2602.01816); Penrose and Reutersvard impossible figures | Impossible |

### Research and the competitive landscape

Before committing to this niche, we read ~31 public repos built for the same hackathon track ("Visual Task
Factory"). Every one we found generates bar charts, pie charts, line graphs, data tables, flowcharts, gauges
or floor plans — the same genre of image frontier models already read at 90-100%. None test engineering
drawings, orthographic-to-isometric reconstruction, mental rotation, or telling a part from its mirror image.
The strongest of them match our rigor in places (one runs 421 tests and a real human pilot; another
pre-registers a model's likely wrong answer before scoring it, the same idea behind our "closing the loop"
experiment below) — but none combine solver-backed ground truth (CP-SAT, twin independent solvers), frontier
models evaluated through their own CLIs rather than small open models, and a caught-and-fixed instance of the
evaluator itself cheating. That combination, not any single piece of it, is what this project bets on.

### Difficulty dials

Complexity (4-18 cubes, 4-5 arms) · rotation (vertical axis, one axis, any of 23) · shading and viewpoint
(L5 line drawing from a new viewpoint) · format (L6 odd one out) · projection convention (third angle, or
first angle as in the Indian standard SP 46) · medium (clean, photocopy, phone photo of a printout; same answer).

### Validity evidence

- 420/420 frozen items (v2, v3, v4) pass every gate (re-run 19 Dec 2026; reports in
  [`runs/gates_v4.json`](runs/gates_v4.json) and [`docs/evidence/`](docs/evidence/)). Rebuilds are byte-identical in the
  Docker image (checked 6 Dec 2026) and pixel-identical elsewhere: on the 19 Dec laptop run v4 was 0/200 byte-identical
  and 200/200 within renderer drift (under 0.1% of ink pixels). The newer v4m (60) and v5 (200, not yet evaluated by any
  model) sets also pass 60/60 and 200/200.
- Fault injection (mutation testing): 594/594 injected faults caught (9 kinds x 66 items on the frozen v4 set). The kinds are wrong answer, swapped image, tampered
  certificate, emptied certificate, edited hash, missing image, blank image, truncated image and changed seed; every
  one was caught by the gate meant for it. G5 found and now prevents duplicates.
- Known gap: the bolt-circle hole recount shares our own render, so a finished picture with one hole erased and its
  hash edited to match is not caught (an independent pixel counter would close it; not built yet).
- **Controls, with real numbers, not just a list of what we ran:**
  - *No image at all* (scale, blind): GPT-6 Luna scores 7/24 (29%) — barely above the 25% chance rate,
    confirming the task needs the drawing and isn't solvable from the question text alone.
  - *Circular evaluation* (MMBench-style: a match item counts only if every one of its 4 option rotations
    is answered correctly): Gemini 4 Hydrogen 75% of 24, GPT-6 Luna 0% of 12 — a much harder bar than plain
    accuracy, and it separates the two vendors further than the headline number does.
  - *Position-Invariant Accuracy* (PIA, Tan et al. 2024, [arXiv:2410.16983](https://arxiv.org/abs/2410.16983), down-weights an answer in proportion to how
    often a model picks that option generally): Gemini 0.21, GPT-6 Luna 0.02 on the same match items where
    Luna's plain per-question accuracy was 31% — PIA and circular evaluation agree that Luna's correct
    answers aren't landing consistently on the same underlying part, just on a letter that happens to match
    sometimes.
  - Wrong image, geometry as text, reworded question and circular option order are the remaining controls;
    calibration (ECE, confidently-wrong rate) and repeat consistency are also scored per model.
- Harbor export: oracle scores 1.0 and no-op 0.0 on every task (tested).
- **Hardening by measurement, not guesswork:** every dial (cube count, hole count, pipe count, option gap,
  line density) was raised across three logged rounds (`data/trial`, `data/trial2`, `data/trial3`) until
  frontier accuracy actually fell toward chance, with every round's model answers kept as evidence
  (`runs/trial*.jsonl`) — including the contaminated `trial2_tooluse.jsonl` that caught the evaluator
  cheating (above). Scale itself was rebuilt mid-project from a flat dimension line to a measured shaft
  after models turned out to be counting cube edges in the drawing instead of reading the given length.

### Judging rule next to its proof

| Judging criterion | Proof in this repo |
| --- | --- |
| Implementation (25%) | 257 tests and CI on every push ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)); one command, `docker run --rm thirdangle`; 15 families, each one Python module |
| Validity (25%) | Two derivations per item; 420/420 frozen items pass every gate; 594/594 injected faults caught (9 kinds); evaluator checked for tool use; `scripts/collect_evidence.sh` rebuilds all of this into [`docs/evidence/`](docs/evidence/) |
| Variation (20%) | 15 families x 4 levels x 3 media (clean, photocopy, phone photo), unlimited seeds; v5 adds five more families (certified, not yet evaluated) |
| Originality (15%) | Answers proved by geometry, not labelled by a model; each wrong answer is matched to the mistake that would give it (below) |
| Impact (15%) | Bolt circle: Gemini 1/40, Luna 3/40; 130 of 297 wrong answers at 80%+ confidence; the always-answer-the-commonest floor shown beside every score |

### Why each answer was wrong (cause labels)

[`thirdangle/eval/attribution.py`](thirdangle/eval/attribution.py) asks, for every wrong answer, which mistake would give
exactly that answer (`python -m thirdangle.eval.attribution data/v4 runs/v4.jsonl`, no model calls). The first mistake
that fits gives the label; a label is a fit, not proof the model made that mistake. Bolt circle, frozen v4:

| Model | Wrong | Off by 1-4 (over / under) | Rounded to nearest 10 | A standard count | Ignored the holes left out | Wrong ring | Matches no cause |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Gemini 4 Hydrogen | 39 | 26% / 13% | 5% | 18% | 0% | 0% | 38% |
| GPT-6 Luna | 37 | 22% / 14% | 16% | 5% | 11% | 3% | 30% |
| Claude Opus 5.5 | 10 | 20% / 20% | 30% | 0% | 0% | 0% | 30% |

For pipe routing the only testable cause is landing on the next-door outlet: 16% of Gemini's, 8% of Luna's and 46% of Opus's
wrong answers; the rest (54-92%) match nothing we can test. Full tables: [`docs/evidence/cause_labels_v4.md`](docs/evidence/cause_labels_v4.md).

### Mistakes we caught ourselves

None of these became a hand-fixed label — each triggered a reseed, a code fix, or a redesign instead. The
full list with context is in [`docs/TECHNICAL.md`](docs/TECHNICAL.md#10-manual-fixes-and-lessons-documented-none-applied-to-labels):
a first-angle view that was silently flipped, equal-length mirror arms that turned out not to be chiral at
all, gears too fine for the pixel recount to agree with the generator, a duplicate image the gates caught in
the v2 count set (now prevented by G5), a font substitution in Docker that broke byte-identical rebuilds, and
the agentic-CLI tool-use incident covered above. We think a list of self-caught mistakes is more convincing
than a list of claims with none.

## Reuse

A family is one module with `make(seed, level, out_dir, idx) -> Item`: sample a scene, render it, ask,
solve independently, record a certificate. See [`thirdangle/families/count.py`](thirdangle/families/count.py).

## Limitations

- Parts are unit-cube solids, stepped shafts and orthogonal pipe layouts, not general CAD.
- The count certificate uses silhouettes only, so it is conservative: undecidable counts are dropped.
- The mirror visibility check rules out hidden cubes, not hidden interiors (the Shepard-Metzler assumption).
- v4 cells hold 10 items per level (40 per family) for every model.
- Model versions are whatever each CLI served on 1-6 Dec 2026.

## Repository

| Path | Contents |
| --- | --- |
| `thirdangle/` | generator, renderer, certificates, families, gates, eval backends, report, Harbor export |
| `tests/` | 257 tests |
| `data/v4`, `data/v4m`, `data/v2`, `data/v3` | frozen datasets with SHA-256 manifests (v4m: photocopy and phone-photo twins) |
| `data/trial*` | the three hardening rounds (made with earlier dial settings; they rebuild at their own commits, not at HEAD) |
| `runs/` | every model response (JSONL), gate reports, breaking-point search |
| `docs/results/v4/`, `docs/results/` | HTML reports and charts |
| `docs/TECHNICAL.md` | design decisions, assumptions, model choices, variation strategy, manual fixes |
| `Dockerfile`, `scripts/demo.sh` | reproducible one-command run |
| `webstudy/`, `supabase/` | hosted human study (Vercel + Supabase, one response per email) |
| `submission/` | deck (`ThirdAngle_deck.pptx`, `.pdf`), portal text, video script; `scripts/build_deck.py` rebuilds the deck |

## About

Built by Team KKCA (Sanjay S, Johnston Purathoor Saji, Abhijith Ambadi, Nevil Mathew Sanish) for the
Innodata AI Hackathon 2026, Track 2 (Visual Task Factory) — `submission/` holds the hackathon-specific
deliverables (deck, portal text, video script). Everything else here stands on its own: a task factory and
evaluation harness for engineering-drawing understanding, usable independently of that context.

MIT licence.
