# 03 · Vektor Labs — TWO repos (Crucible = Track 1, PipeForge = Track 2)

Read: both READMEs (Crucible ~140 lines, PipeForge ~150 lines) + file trees. Not run, not read line by line. All numbers self-reported.
Repos: `03-vektor-labs/crucible` (IamKishan08/crucible), `03-vektor-labs/pipeforge` (Nagarajan-26/pipeforge).

---
## A. Crucible (Track 1, coding task factory for pallets/click 8.5.1)
Not our track. Relevant only for *validation and evidence patterns*.

**What it does:** reads a pinned click commit, generates Harbor 0.25 feature tasks (spec, reference patch, hidden tests, Docker). Ships a task only after a 9-check "gauntlet": nop/oracle matrix, flakiness x3, mutation testing, LLM-written decoy (wrong) implementations, requirement↔test traceability, spec-sufficiency audit, upstream novelty, diversity. Failures loop to auto-repair; no hand edits.
**Numbers (self-reported):** 5/5 tasks shipped, nop 0.0 / oracle 1.0 on all, mutation kill 0.959, decoys rejected 15/15, unfair tests 0, Variation Score 0.842, manual fixes 0. Clean-room replay from fresh clone with no API key regenerates tasks byte-identical (every LLM call cached in `cache/llm/`).
**5 tasks, one per variation axis** (new value type, cross-parameter constraint, flag-gated behaviour, help rendering, runtime utility).
**Blind-solver calibration:** per-requirement view of what an AI coder misses (one task rated "hard", blind reward 0.875).
**Packaging worth copying:** live prototype that runs nop/oracle in the browser; "Story view" for non-technical judges + "Engineer view"; README table "How Crucible meets each judging criterion"; docs/VALIDATION.md auto-generated; docs/DECISIONS.md; MODELS_AND_TOOLS.md.

## B. PipeForge / "PipeSight Ops" (Track 2, visual)
**What it does:** renders enterprise data-pipeline incident boards (3300×2200 PNG, 4 panels: topology, execution timeline, data-health gauges, business impact). Question: diagnose root cause by combining panels, not by matching a red "FAILED" badge.
**Pipeline:** FaultType (4) × TopologyType (3) × seed → deterministic causal engine (DAG + events + signals + impacts) → leak-free renderer → independent BFS oracle → 3-layer validation (Kahn topological check, visual-answerability + bounding-box collision audit, 6-case mutation proof "6/6 caught") → Incident Twin mutator → batched JSON-schema runner → Streamlit studio (8 tabs) + 7-artifact ZIP.
**Incident twins (their originality):** (1) *Cause change* — same structure, different fault; (2) *Evidence removal* — decisive evidence deleted, correct behaviour = abstain; (3) *Distractor* — benign telemetry added, diagnosis must not change.
**Results:** 12 base scenarios, 60 questions, 9 twins (seed 4201).
| Adapter | Base | Twins |
|---|---|---|
| Causal-evidence baseline (programmatic) | 100% | 100% |
| Gemini Vision (3.5 flash-lite, after leak fix) | 100% | 100% |
| Gemini Vision (before header fix) | 98.3% | 88.9% (cause-change 66.7%) |
| Surface-symptom baseline | 95% | 0% |

### Why a model "failed" here, and what it indicates
- The shortcut baseline (read the red badge / echo node name) scores 95% on normal questions and 0% on twins ⇒ standard QA cannot tell reading from shortcutting; only counterfactual twins can.
- Gemini's early failures (cause-change 66.7%) were caused by a **leak in the board header** (the fault label was printed), i.e. the *benchmark* was at fault; fixed → 100%.
- Indicates: a good task must hide the label in the image; after the fix the tested model is at ceiling, so the benchmark is **too easy for the model they tried** (only a small flash-lite and gpt-4o-mini adapter; no frontier sweep).
### How to improve a model (their stance)
Not addressed; the twin suite is an evaluation tool. Implicit: train on twins so the model must use evidence not labels.

## Where they beat us
- Counterfactual **twin design** (cause-change / evidence-removal→abstain / distractor-invariance) is cleaner than our controls and directly tests abstention (we don't measure abstention well; our site says "Abstention is not measured" for some runs).
- "6/6 mutation-proof" of the validator and bounding-box collision audit.
- Leak-free renderer discipline; explicit oracle isolation (`build_visible_board_payload`).
- Polished studio + Docker `verify` one-liner (ruff + 124 tests + benchmark + bundle).
- Track-1 Crucible's replay cache + clean-room byte-identical replay.
## Where we beat them
- Their model results are at 100% — no failure to analyse. Ours: 1/40 on bolt circle, 8/40 pipe routing.
- Only one tiny model family tested (flash-lite, 4o-mini). We test three frontier vendors with tool-use checking.
- Domain: dataflow diagrams are text-heavy and solvable by reading labels; ours need geometric proof.
## What we should change / borrow
1. **Add abstention items**: we have "impossible" family; add "evidence removed → cannot determine" twin to bolt circle (hide part of the circle) and score abstain separately.
2. **Distractor-invariance twin**: add irrelevant holes/dimensions; the answer must not change.
3. Add a **header/label leak audit** to our gates (we have G6 question-text leak; extend to "answer visible in image text").
4. Replay cache + one-command `verify` Docker target for judges.
5. Criterion→evidence table (from Crucible).
