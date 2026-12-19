# 03 · Vektor Labs — CODE-level analysis (PipeForge T2 + Crucible T1)

Based on actually reading the source (not just the README): PipeForge `evaluation/runner.py`, `twins/factory.py`, `twins/validation.py`, `validation/mutation_audit.py`, `validation/visual_quality.py`, `reporting/benchmark_report.py`, `evaluation/adapters.py` (visible-board payload); Crucible `gauntlet/runner.py`, `decoys.py`, `mutation.py`, `spec_check.py`, `traceability.py`, `calibrate.py`. I did NOT run anything. Numbers in their README remain self-reported.
Short version of the overview is in `03-vektor-labs-analysis.md`.

---
## 1. HOW THEY ANALYSE WHEN SOMETHING FAILS (the user's main question)

### PipeForge (our track): failure = a pass/fail row + a twin verdict. NO cause attribution.
What the code actually does with a model answer (`evaluate_scenario_with_adapter`):
1. Validate the reply against a per-question **JSON schema** (answers are `enum`s of the board's node IDs / statuses / fault names; `abstain` boolean is mandatory). Invalid ⇒ `schema_valid=False`, scored wrong.
2. Compare with an **independent expected answer** from `derive_ground_truth` (BFS/graph oracle).
3. Store a `QuestionScore` with: capability, evidence_panel, schema_valid, abstained, expected_abstention, correct, submitted, expected, rationale.
4. `benchmark_report.py` only **groups** these rows: accuracy by capability, by topology, by fault type, by twin kind. That is the entire "why did it fail" layer.
So a failure is localised to a *reasoning capability / evidence panel / fault type* — "it fails on schema-drift linear boards in the data-health panel" — but there is **no re-solve under hypotheses** (SUBTEXT) and **no per-operation error attribution** (Needlepoint). The model's free-text `rationale` is stored but not analysed.

### What the twins add (their real insight about failure)
`runner.py` evaluates the same model on a *pair* of boards and judges the **relationship** between the two answers, not each answer alone:
| Twin | Pass rule in code | What a failure indicates |
|---|---|---|
| `cause_change` (schema_drift vs transformation_failure; same root node, same execution statuses, only the data-health metric differs) | `base.correct AND variant.correct AND answer changed` | Model ignored the decisive panel and answered from the execution/status surface |
| `evidence_removal` (signals + impact removed) | `abstained AND submitted is None` | Model guessed a mechanism with no evidence — hallucination / no abstention |
| `distractor` (add a *normal* signal on an unaffected source) | `both correct AND answer unchanged` | Model is swayed by irrelevant evidence |
`twins/validation.py` then checks each twin's *contract* independently (same topology and edges, same execution statuses, decisive signature actually changed, added signal is normal and off the root node) — so a twin failure is a model failure, not a broken twin.
**Their one data-backed failure story:** a "surface-symptom" baseline (read the red badge) scores 95% on base questions and 0% on twins ⇒ ordinary accuracy cannot separate seeing from shortcutting. Their Gemini run (README) went 98.3%→100% only after a **board-header leak** was found and fixed — i.e. they discovered *benchmark-side* failure by seeing a suspiciously good/bad result and auditing, not by an automatic tool. (I could not find the leak-audit code; `build_visible_board_payload` + one test `test_visible_board_payload_does_not_leak_fault_type_or_oracle` is what exists.)

### Crucible (Track 1): failure analysis is much richer — and it targets the TASK, not the model
When a quality gate fails, `runner.repair_feedback()` turns the *measured failure* into the next prompt:
- missing requirement↔test link → "Requirements with no test: [...]; tests not named after a requirement: [...]" (`traceability.py` parses `test_reqN_*` names)
- unfair assertion → a judge model lists which assert is **not supported by the instruction** (`spec_check.py`: step 1 a blind model derives behaviours from the spec only; step 2 a judge maps *every assert* to a behaviour id or marks it unfair)
- surviving mutant → shows `[op] old -> new` (mutation ops: negate-comparison, boundary, swap-and-or, remove-not, negate-if, constant+1, string-swap, bool-flip, return-none, remove-raise, delete-statement, arith-swap; restricted to **lines the solution patch added**, round-robin over operators)
- decoy that scored 1.0 → shows its diff ("plausible but wrong implementation passed")
Then it regenerates tests, re-verifies, repeats up to `max_repair_rounds`, **reverts to the last verified test version** if the repair doesn't verify, and records every round (`repair_history.json`). Hard gates (static, novelty, nop/oracle matrix, oracle×3 flakiness) reject; quality gates repair; if quality still fails the task **ships with the failure reported in the scorecard**. A Harbor cross-check re-runs 2 killed mutants through the official oracle to confirm the direct-Docker verdict.
**Decoys** (`decoys.py`): a *different* model role writes wrong implementations from `instruction.md` only, in 3 styles — `misread` (one requirement misread, e.g. inclusive vs exclusive), `edge-case` (everything right except one stated edge case), `happy-path` (skip validation/errors). A decoy only counts if it applies and keeps the existing suite green (a real near-miss); every valid decoy must get reward < 1.0.
**Blind-solver calibration** (`calibrate.py`): solver sees only the instruction; patch graded in Docker; records `failed_tests`, `p2p_broken`, patch size; difficulty = easy (all models solve) / medium / hard (none) — so failure is labelled by *which tests failed*.

**What "failing" refers to in each:** PipeForge → "did the model use the decisive evidence / abstain / resist distractors?" (a property of the model). Crucible → "is the test suite able to tell right from subtly wrong?" (a property of the benchmark).

---
## 2. How they beat us (honest, from code)
| # | Where | Evidence in code |
|---|---|---|
| 1 | **Counterfactual twin contract, machine-checked** | `twins/factory.py` + `twins/validation.py`: three twin kinds, each with declared expected behaviour and its own validator. We have controls but no contract that says "answer must change / stay / abstain". |
| 2 | **Abstention is a first-class, scored outcome** | Every schema has `abstain` + `answer: null`; `expect_abstain` branch in the runner. We don't score abstention. |
| 3 | **Validators are themselves mutation-tested** | `mutation_audit.py`: 6 injected defects (topology mislabel, wrong downstream status, chronology violation, NaN signal, stripped evidence, overlapping node boxes) each must be rejected. We have 15 fault injections, mostly on certificates. |
| 4 | **Machine-readable answers (JSON-schema, enums)** | Removes format failures, parse ambiguity, and `"75 or 76"` hedges from scoring. |
| 5 | **Repair loop driven by measured failure** (Crucible) | Failure text → prompt → regenerate → re-verify → revert if worse. We fix by hand. |
| 6 | **Decoy implementations + mutation + spec-fairness audit** (Crucible) | Three independent "is this test good?" probes with different failure modes. |
| 7 | **Replayable** | All LLM calls cached; reports regenerated from `runs/` via `aggregate()` without re-running checks. |

## 3. Where they are WEAKER (so you don't over-fear them) — verified in code
- `build_visible_board_payload` hands adapters a **structured JSON of the board** (nodes, edges, timeline, signals, impacts). The "causal-evidence baseline" and any text adapter read that, not pixels. The vision adapter reads the PNG, but their own docstring in `visual_quality.py` says these checks "are not OCR, image-quality, or human-legibility certification".
- Answers are **enums of the node ids printed on the board** → closed-choice questions; chance is high and the answer is a *label to find*, not a quantity to measure (ours: counts and dimensions with no options).
- 12 base scenarios, 3 twin kinds × 3 topologies = 9 twins, **one seed (4201)**, **5 questions per scenario** — tiny sample; their README numbers (100%) are a ceiling, so no failure to analyse.
- Failure grouping stops at capability/topology/fault — no cause attribution.
- Only a "flash-lite"-tier model and a programmatic baseline were tested (per README); no frontier sweep, no human baseline.

## 4. What we can REFER from them (specific, implementable)
| From | Take | How for Third Angle |
|---|---|---|
| `twins/factory.py` `evidence_removal` | Remove the decisive evidence, expected answer = abstain | Bolt circle: erase the arc that carries the hole count / hide the PCD dimension → correct output "cannot determine". Score `abstained` separately; report "confident answers on impossible items". |
| `twins/factory.py` `distractor` | Add a normal, irrelevant item that must not change the answer | Add an extra construction circle / unrelated dimension / decorative hole group; answer must stay. |
| `twins/factory.py` `cause_change` | Hold everything else fixed, change only the decisive feature | Same drawing, change 1 hole count or 1 dimension → answer must change; catches "answers the typical value". |
| `twins/validation.py` | Validate each twin's contract independently before using it | Per twin: assert same layout hash outside the changed feature; assert decisive feature really changed. |
| `mutation_audit.py` | Inject N defects into the *validators* and require each is caught | Add ≥6 generator/scorer mutants: drop a hole, shift a centre, swap a dimension, collide two labels, NaN radius, remove arc evidence. |
| `evaluation/runner.py` schema | Per-question JSON schema with `abstain` | Replace free-text number parsing by `{"answer": number|null, "abstain": bool, "confidence": 0-1}`. |
| `reporting/benchmark_report.py` | Group by capability/panel/fault/topology | Group our results by family × feature (e.g. holes ≤ 40 vs > 80; crossings 0/1/2+). |
| Crucible `spec_check.py` | Blind reader derives behaviours; judge maps every assert | For each question: have a model that sees only the *prompt text* list what it can determine; flag any item whose answer needs info not in prompt/drawing. |
| Crucible `decoys.py` | Write plausible-wrong answers per style | For each item generate "typical wrong answers" (round number, off-by-one, neighbour pipe) and check the scorer rejects each — doubles as a scorer mutation test. |
| Crucible `runner.repair_feedback` + revert-on-failure | Turn failure into precise feedback; keep last verified version | When a generator gate rejects an item, log *why* with the offending geometry and let the sampler adjust that parameter (we currently just reject). |
| Crucible `aggregate()` | Rebuild report from stored per-run JSON | One script that regenerates every number in README/deck from `runs/` (fixes our stale-doc risk). |
| Crucible `calibrate.py` | `failed_tests` recorded per attempt | Record per item *which sub-check* failed (count off by k? which arc?) — raw material for cause attribution. |

## 5. What we NEED TO CHANGE (priority)
1. **P0 – abstention + distractor + cause-change twins on bolt circle and pipe routing** (≈½ day with our generator; biggest visible gain vs their only visual strength).
2. **P0 – scorer mutation / decoy test**: feed the scorer wrong-but-plausible answers (75, 75.0, "≈75", 76, "75 or 76", "none", two numbers) and prove each is judged as intended; publish "scorer mutants killed N/N".
3. **P1 – machine-readable answer schema** with `abstain` and `confidence` for new runs (keep old parser for v4).
4. **P1 – a "cause" field per wrong answer**, computed by re-solving with hypotheses (round to nearest 10, count only visible arc, double count seam, take neighbour pipe at crossing k) — Vektor doesn't have this, SUBTEXT/Needlepoint do; it is what turns "1/40" into a diagnosis.
5. **P1 – validator mutation proof** (their `mutation_audit.py` idea) for our gates G1–G5, with larger n than 15.
6. **P2 – numbers regenerated from `runs/`** by one script (Crucible `aggregate()`), and a short "How each judging criterion is met" table.
7. **P2 – blind-reader fairness check** on prompt text.

## 6. Pitch lines this gives you
- "Their model scores 100% because the questions are closed-choice labels on a structured board; ours ask for a quantity and the best frontier model gets 1/40 on bolt circle."
- "Their twin idea is good — we adopt it (abstain / distractor / cause-change) — and add error attribution, which they don't have."
- Don't claim their numbers are wrong; say they are self-reported and tested on one seed with a small model.
