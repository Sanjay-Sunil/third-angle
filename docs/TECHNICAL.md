# Third Angle: technical explanation

This document covers the design decisions, assumptions, reused components, model choices, variation
strategy and manual fixes behind Third Angle (Innodata AI Hackathon 2026, Track 2). The README gives the
quick start; `docs/results/v4/index.html` has the full results.

## 1. Problem and application

Engineering drawings are the contract between design and manufacturing. Reading one means combining 2D
views into a 3D part, telling a part from its mirror image, counting features, following lines and judging
whether a drawing is even consistent. A misread drawing produces a wrong part, so errors are expensive and
often silent. Frontier models are marketed as CAD-capable (GPT-6 Astra: 95.9% on BenchCAD, with tools), yet on our
certified bolt circles Gemini 4 Hydrogen is right 1 time in 40. Third Angle measures the specific visual
skills behind that gap with tasks whose answers are proved, not labelled. (An earlier draft quoted "73% on
CAD Bench V3"; we could not verify it. The paper, arXiv:2611.02659, reports 61.03% overall and 84.66% on its
drawing-to-CAD tasks for the best system, which is a different task, so the claim was removed.)

## 2. Pipeline

```
seed -> part -> exact drawing -> question -> proof -> gates -> frozen set -> tool-free evaluation -> report
```

| Stage | Code | What happens |
| --- | --- | --- |
| Part | `thirdangle/voxel.py`, `families/*.py` | Seeded voxel solids (Shepard-Metzler arms, milled blocks), stepped shafts, pipe layouts, bolt circles |
| Drawing | `thirdangle/render.py` | Exact SVG: visible lines from depth jumps, hidden lines from 3D feature edges, first/third-angle layout, isometric pictures; rasterised by cairosvg |
| Question + proof | `families/*.py`, `certify.py` | Each family asks one question and proves its answer without any model |
| Gates | `gates.py` | G1 image hash, G2 byte-for-byte rebuild from the seed, G3 certificate re-check, G4 answer balance, G5 diversity; plus fault injection |
| Evaluation | `eval/backends.py`, `eval/run.py` | Logged-in CLIs (Claude Code, Codex, Antigravity) in empty temp dirs; tool use detected and excluded; every response cached |
| Analysis | `eval/score.py`, `report.py`, `breakpoint.py` | Wilson intervals, calibration (ECE, confidently wrong), position bias (PIA), prior pull, breaking-point search |

## 3. Families and their certificates

Every certificate shows that the image alone decides the answer, which is the organisers' validity rule
(the question and the answer must both be evident in the image).

| Family | Question | Certificate |
| --- | --- | --- |
| Mirror (6 levels) | Same part rotated, or its mirror image? | Part is chiral; two independent solvers agree (canonical form over 24 rotations; signed-permutation search with determinant sign); every cube visible |
| Match (4) | Which isometric shows the part in these three views? | Each distractor draws differently in some view (exact edge sets), is not a rotation of the part, and differs visually |
| Count (4) | How many cubes? | CP-SAT: min = max cubes over every part that fits the silhouettes |
| Section (4) | Which shape is section A-A? | CP-SAT: every part that fits the drawing has this section |
| Assembly (4) | Which piece completes the block? | Exhaustive search over 24 rotations and all offsets; distractors cannot fit |
| Bolt circle (4) | How many holes / teeth? (61-140) | Generator count = independent pixel recount along the pitch circle |
| Pipe routing (4) | Inlet k reaches which outlet? (10-16 pipes) | Geometry check (no shared tracks, crossings only at right angles away from corners) + walk over unlabelled segments |
| Spot the error (4) | Which view is drawn wrongly? | Exact line-set diff: only the answer view differs; every cube visible in the picture; picture side stated |
| Scale (4) | Drawn to scale, one dimension given: which option is "?" | Re-measured from drawn coordinates; distractors at least the level's gap (8/5/3/2%) away |
| Impossible (4) | Could these cubes exist in 3D? | Possible iff the "drawn in front of" relation has no cycle; certificate is the cycle or a full depth order |
| Depth order (4) | Which post is nearest / farthest? The size cue is made to disagree | Base rows re-read from pixels and converted to depth (z = f*h/(y - horizon)) give the generator's order; "bigger is closer" is computed and must be wrong; neighbouring depths at least the level's ratio apart |
| Shadow match (4) | Which panel shows the ground shadow of the stack (45 degree sun, arrow gives direction)? | Swept-hull solver and ray-march solver agree (< 1% of the area); two pixel readers pick the generator's panel; correct IoU >= 0.85, closest distractor <= 0.80, every distractor >= 250 px away |
| Laser and mirrors (4) | Which port does the beam exit by? | Grid trace, exact rational trace and pixel read of the mirrors agree; same number of mirror hits; not the straight-across port; decoys off the path |
| Row shift (4, select all) | Which pictures could come from the original by sliding each row with wrap-around? | Brute-force slide solver, canonical-rotation solver and pixel re-read give the same set; each distractor invalid under both |
| Unique shapes (4) | How many different shapes (copies only turned)? | Count = pixel recount by best-rotation overlap; between-shape gap >= level gap, mirror images included; within-shape gap <= 0.08; outlines never touch; every shape drawn at least twice |

The impossible-figure proof: isometric drawing hides depth, so each cube can slide along the line of sight
without changing the picture. With floating cubes allowed, any order without a cycle can be realised (place
cubes at depths following a topological order, far enough apart that none intersect), and a cycle cannot.
Penrose and Reutersvard figures are exactly such cycles.

## 4. Design decisions

- **Exact renderer instead of CAD.** CadQuery's SVG export scales each view separately and picks its own
  up-vectors, which breaks view alignment. A voxel renderer is exact and deterministic.
- **Proof before release.** A family that cannot prove an answer reseeds; nothing is hand-labelled.
- **Research-driven families.** Five families target failures reported in 2026 papers: VLMBias (memorised
  counts) → bolt circle; "VLMs trace without tracking" → routing; Hard Vision, Easy Vision (fine
  discrimination, metric accuracy) → spot, scale; VIA-Bench and Penrose figures → impossible.
- **Hardening by measurement.** Dials were raised in three logged rounds (trial, trial2, trial3) until
  frontier accuracy fell; scale was rebuilt as a measured shaft when models counted cube edges instead.
- **Tool-free evaluation.** Agentic CLIs can run code. Antigravity's default permission mode auto-approves
  "routine" commands, and Gemini counted gear teeth with Python and Pillow. Prompts now forbid tools, each
  agy call writes its own log, codex runs with `--json`, and any executed command marks the call
  `tool_use` and removes it from scoring. The Claude backend sends the image inline with all tools disabled.
- **Controls.** No image, wrong image, geometry as text, reworded question, circular option order,
  photocopy and phone-photo twins.
- **Reproducibility.** Every item rebuilds byte-for-byte from its seed; the Docker image reproduces all
  420 frozen items byte-identically (fonts pinned to Liberation Sans; checked 6 Dec 2026). Outside Docker the same
  items are pixel-identical: 0/200 byte-identical on the 19 Dec laptop run, 200/200 within renderer drift.

## 5. Assumptions

- Parts are unit-cube solids, stepped shafts and orthogonal pipe layouts, not free-form CAD.
- Voxel parts have no overhangs where the count and section certificates require it (silhouette proofs).
- Mirror and spot pictures show every cube (Shepard-Metzler assumption).
- Impossible figures allow floating cubes; the question says so.
- Model versions are whatever each CLI served on 1-6 December 2026.

## 6. Reused components

OR-Tools CP-SAT (proofs), cairosvg (rasterising), NumPy, Pillow, OpenCV (photo and photocopy media),
matplotlib (charts), pytest. Evaluation ideas reused from the literature: circular evaluation (MMBench),
position-invariant accuracy (PIA), Wilson intervals, expected calibration error. Items export to the
Harbor task format (`thirdangle harbor`).

## 7. Model choices

| Model | Access | Why |
| --- | --- | --- |
| Claude Opus 5.5 | Claude Code CLI, image inline, tools off | Frontier reference; all 200 v4 items |
| Gemini 4 Hydrogen | Antigravity CLI (`agy`), sandboxed, tool use detected | Second vendor; full v4 set |
| GPT-6 Luna | Codex CLI, read-only sandbox, `--json` tool check | Third vendor; full v4 set, medium twins, breaking-point search |

Total model spend for the runs behind every reported number: $25.40 (1,188 uncached calls, including the bolt-circle
coaching experiment). Recomputed on 19 Dec 2026 by `scripts/cost_summary.py` (`docs/evidence/cost.json`); the two
count-diagnosis runs (`count_decompose`, `count_text`) add $8.23 and 92 calls and are not in that total. Earlier
drafts said $25.41 and 1,746 calls; the call count could not be reproduced from the run files. No API keys -- every reported number came from logged-in CLIs. `thirdangle/eval/backends.py`
also has `claude-api`/`openai-api`/`gemini-api` twins of each backend for anyone who would rather test with a
plain API key than set up a CLI; they are not what the numbers above are based on.

### Coding assistants used to build the project

The project itself (generator, renderer, certificates, gates, evaluation harness, report and documentation) was
built with the help of Anthropic's Claude Opus and Claude Sonnet models through Claude Code. They are declared here
in line with the hackathon's rule that all tools and models are declared. They were not used to answer or
label any task: every answer is proved by the certificates in section 3.

## 8. Variation strategy

Variation is structural, not cosmetic: 15 families test different skills; each has 4-6 levels on its own
dial (cubes, rotation type, viewpoint, hole count, pipes and bends, line spacing, option gap, loop length);
cross-cutting dials apply to every family (first- or third-angle projection; clean, photocopy, phone
photo). G5 checks that no two items share an image and reports how different the most similar pair in each
family is. `thirdangle breakpoint` raises one dial on fresh certified items until a chosen model falls to
a target accuracy.

## 9. Validation evidence

| Evidence | Where |
| --- | --- |
| Gate reports (per item and dataset) | `runs/gates_v2.json`, `runs/gates_v3.json`, `runs/gates_v4.json` |
| Mutation testing: fault injection catches 594/594 broken items, 9 kinds x 66 items on v4 (wrong answer, swapped or blank or truncated image, edited hash, missing image, tampered or emptied certificate, changed seed) | same files, `fault_injection`; `docs/evidence/fault_injection_v4_big.json` |
| 257 unit tests | `tests/`, `pytest -q`; CI runs them on every push (`.github/workflows/ci.yml`) |
| Every model response | `runs/*.jsonl` (trial runs kept, including the contaminated `trial2_tooluse.jsonl`) |
| No-image control on scale (GPT-6 Luna 7/24, chance 25%) | `runs/v4.jsonl`, mode `blind` |
| Docker reproduction | `Dockerfile`, `scripts/demo.sh` |

## 10. Manual fixes and lessons (documented, none applied to labels)

- First-angle layout originally flipped the plan view; caught by visual inspection, fixed in `render.py`.
- Equal-length arms make figures achiral; the chirality check rejects them.
- Spot pictures from other sides needed the side stated in the question, or a rotated reading could make
  another view the wrong one; fixed before evaluation.
- Gates found a duplicate image in the v2 count set (two seeds, one small part); the generator now reseeds
  on duplicates (G5).
- Gears with 140 teeth were too fine for the pixel recount; the generator retries until the recount agrees.
- Gemini via agy ran Python on images; see section 4. The affected run is kept as evidence and excluded.
- In Docker, "DejaVu Sans" fell back to Liberation Mono and broke byte-identical rebuilds; the font list now
  starts with Liberation Sans.

## 11. Limitations

Voxel and shaft parts only; small Opus samples; two vendors on the medium-twin and breaking-point runs;
no formal human baseline in the reported numbers (solvability is proved by the certificates, not measured on
people; a gamified hosted study collects real responses but isn't part of the scored results); older Gemini
results (v2) predate the tool-use check.

## 12. Demo Lab (local app)

`demo/` is a local FastAPI app plus one static page; it imports `thirdangle/` and reuses the hosted factory's
helpers (`space/app.py`), and adds nothing to the deployed site. The 3D view needs each voxel family's final cells, which
`Item` does not keep. Rather than moving the sampler loops (their RNG draws interleave with solver retries, so
splitting them risks changing frozen items), each voxel family's `make()` takes an optional `scene_out` dict and
fills it from variables it already built; a test checks items and image bytes are identical with and without it.
Frozen-item replay covers v2, v3 and v4: the voxel families live in v2/v3, v4 is the five 2D families.

## 13. Status of the five newest families (F11-F15)

Pipeline only: generation, certificates, gates G1-G5, fault injection, Harbor export and the breaking-point dials
(laser, depth, uniqueshape) are implemented and tested, and a 200-item set (`data/v5`, seed 11, 10 items per level
and family) passes every gate with all injected faults caught (`runs/gates_v5.json`). No model has been evaluated
on them yet, so nothing here claims that models fail these tasks; that evidence is still to be collected.
The first ten families keep their positions in `FAMILIES`, so data/v2-v4 seeds and hashes are unchanged.
