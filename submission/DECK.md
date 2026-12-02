# Deck content (paste into the mandatory Hack2Skill template)

Twelve slides, one idea each. Numbers come from `docs/results/` and `runs/v4.jsonl`. `{V4}` marks a number
filled in from the v4 run; `[HUMAN]` marks a number from the human study.

## 1. Title
**Third Angle**: proof-carrying engineering-drawing tasks that break frontier vision models.
Team KKCA (Sanjay S, Johnston Purathoor Saji, Abhijith Ambadi, Nevil Mathew Sanish) · Track 2, Visual Task
Factory · Innodata AI Hackathon 2026.

## 2. Problem
- Frontier models read clean charts and gauges at 90-100%. GPT-6 Astra is advertised at 95.9% on BenchCAD.
- Yet on real engineering drawings the best model reaches 73% (CAD Bench V3), and 2026 papers keep finding
  simple visual tasks where models fail: counting against expectation, tracing lines, fine differences,
  metric reading, impossible figures.
- Drawings run manufacturing. A misread hole count or mirror-image part means a wrong part gets made.

## 3. What we built
A factory: seed → part → exact line drawing → question → **model-free proof** → gates → frozen set → models
and humans → report. One command makes hundreds of fresh certified items in seconds.

## 4. Ten task families, each with difficulty dials (variation)
| Family | Skill | Certificate |
| --- | --- | --- |
| Mirror (6 levels) | mental rotation, chirality | two independent solvers |
| Match views → 3D | combining views | distractors provably draw differently |
| Count | combining views | CP-SAT min = max |
| Section A-A | cutting planes | CP-SAT: every fitting part has this section |
| Assembly fit | mating parts | exhaustive search, 24 rotations |
| Bolt circle | counting against expectation | pixel recount along the pitch circle |
| Pipe routing | path tracing | segment walk + unambiguous-geometry check |
| Spot the error | view vs part, rotated picture | exact line-set diff |
| Scale | metric reading, options 2-8% apart | re-measured from the drawing |
| Impossible figure | global consistency (Penrose) | occlusion cycle, or a full depth order |

## 5. Research-driven: we turned published failure modes into factories
VLMBias (memorised counts) → bolt circle · "VLMs trace without tracking" → routing · Hard Vision, Easy Vision
(fine discrimination, metric accuracy) → spot, scale · VIA-Bench + Penrose/Reutersvard → impossible figures.
Each dial was pushed until frontier accuracy fell toward chance (three hardening rounds, logged).

## 6. Validity: every item carries a proof
- Gates rebuild every item byte-for-byte from its seed and re-check its certificate: {V4} items pass;
  fault injection catches 15/15 corrupted items (wrong answer, swapped image, tampered certificate).
- Impossible figures: possible iff the "drawn in front of" relation has no cycle (isometric hides depth, so
  any cycle-free order can be built by sliding cubes along the line of sight).

## 7. We caught the evaluator cheating
Agentic CLIs are not "a model looking at an image". Gemini (via Antigravity) wrote Python with Pillow and
counted gear teeth by sampling pixels; its safety reviewer auto-approved it as "routine". With tools
forbidden and every call checked (per-call logs, codex event stream), the same model answered 88 for a
75-tooth gear, 98% confident. Every reported number is from tool-free calls; any call that ran a command is
excluded.

## 8. Headline result (v4, tool-free)
Put `docs/results/accuracy_by_level.png` here.
{V4 table: family × Gemini 4 Hydrogen / GPT-6 Luna / Claude Opus 5.5}

## 9. Failure analysis
- Bolt circle: models give round, plausible counts (139 teeth → "144").
- Routing: models jump to a neighbouring pipe; Opus is the exception.
- Impossible: near chance for all models; the near-miss "possible" drawings look just as wrong.
- Overconfidence: {V4} confidently-wrong answers (80%+ stated confidence).

## 10. Humans vs models
`[HUMAN]` accuracy and median seconds per family, next to the best model.

## 11. Impact and reuse
- Drawing QA, quoting and drawing-to-CAD depend on exactly these skills.
- Fresh items on demand, so the set cannot be memorised; dials let the benchmark keep up with new models.
- A new family is one module (sample, render, ask, solve, certify); items export as Harbor tasks.

## 12. Limitations and next steps
Voxel and stepped-shaft parts (no free-form CAD); small samples per cell for Opus (kept low by quota);
two to three vendors. Next: curved CAD parts, larger human study, more Opus/Astra runs.
