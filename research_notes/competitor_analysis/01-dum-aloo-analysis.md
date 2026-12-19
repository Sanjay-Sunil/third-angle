# 01 · Dum Aloo ("Kernle AI") — full notes, and what Third Angle (KKCA) should take from it

Source: `01-dum-aloo/innodata-dumaloo` (github.com/prateekxai/innodata-dumaloo), cloned 18 Dec 2026.
Read: README.md, docs/technical.md, docs/deck.md, docs/submission.md, docs/evidence/* (metrics, failure-cases), file tree.
NOT done: I did not read their source code line by line and did not run anything. Every number below is
**self-reported by them** and unverified. Our own facts come from `innodata/local/05_meeting_prep.md`.

---

## 1. What the project is

A Track 2 (Visual Task Factory) pipeline, CLI name `vtf`. It draws images from data, asks questions, and
computes every answer from the same data (no model ever sets an answer). Then it tests six models.
Built by team Dum Aloo. Live web app on AWS, 4-minute demo video, Docker, CI.

### Four image families

| Family | Images | Questions | Difficulty dial | Stated cost of error |
|---|---|---|---|---|
| charts | bar, horizontal, grouped, stacked, line, pie | 17 templates (read, compare, rank, count, difference, totals, trends, what-if) | categories/series, printed or unprinted values (hard preset) | wrong figure in a report |
| instruments | pressure gauges (1–2 scales), syringes 60 mL→0.5 mL, analog clocks | read needle/dose/time; headroom to red zone; top-up dose; minutes until | 4 levels: ticks per label, second scale, Roman/no numerals, second hand | dose off by one tick |
| connections | patch panels, valve networks, gear trains | where a cable ends; which tanks water reaches; which way gears turn | cables 8→32, networks 4×3→8×7, gears 5→17 | wrong cable unplugged |
| counting | dense scatter plots | how many points on one side of a line | ~30→800 points, 6 levels | inventory/cell counts |

### Pipeline (one sentence)
`seed → scene (data) → render image + layout record + pixel probes → question template → solver computes answer with a trace → gates → tasks.jsonl (+ rejected.jsonl with reasons) → twins (contrast pair, photo) → evidence (OCR, models, human audit) → report.html`

Key idea: the renderer writes a **layout record** (pixel box + font size of every label/mark). That one
record powers grounding checks, OCR crops, and re-running legibility checks on photos (boxes are mapped
through the camera perspective).

### Gates (none use a model)
1. Determinism: 10% of images rebuilt from seed must match; CI regenerates all 5 committed samples.
2. Pixel probes: dark where needle/hand/stopper/closed valve should be, light where open valve, solid where gears mesh.
3. Grounding: everything the question needs is drawn, ≥9 px, not overlapped.
4. Ambiguity/resolution: reject answers decided by gaps smaller than printed precision or 5% of axis; reject readings whose tolerance >20% of answer; ticks/ports/points <4 px apart.
5. Dedup: image-hash near-copies.
6. Answer balancing: one answer ≤35% of a template (55% for yes/no).
7. Contrast pairs: one small edit flips the answer; both images pass all gates.
8. Photo twins: simulated phone photo (perspective, uneven light, glare, blur, noise, JPEG), same answer, gates re-run.
9. OCR read-back: Tesseract reads every label the question depends on, clean and photo.
10. Independent solvers in tests (gear direction from drawn contact; valve reachability by union-find).
11. Human audit: `vtf audit` page, person answers blind, then marks reference valid/wrong/ambiguous.
12. Mutation tests: 13 tests break things on purpose (gear out of mesh, needle in wrong place, labels removed/overlapped/clipped/hidden, unreadable values, edit that doesn't flip answer) and pass only if caught.

Answers are typed (number+tolerance, name, set, clock time) and scored by ONE function shared by model eval and human audit.
Instrument readings sit exactly on a tick and avoid labelled ticks; tolerance just under half a tick. Charts use ChartQA 5% tolerance.

### Other pieces
- `vtf serve` web app: create run from a form, live progress, browse tasks, answer a task yourself, audit, report; accounts (scrypt+SQLite), stdlib server + one HTML file. Hosted on one free-tier EC2 + Caddy HTTPS.
- Docker image, `uv.lock`, `.python-version`, GitHub Actions CI (tests, regenerate+compare samples, pipeline inside Docker).
- `docs/evidence/` made by `scripts/collect_evidence.sh` inside Docker: test logs (66 passed), mutation tests, per-step timings, metrics, failure cases.
- README has a table mapping each of the 5 judging criteria to its evidence.
- Reply cache: model calls cached by model+effort+prompt+image bytes, so rebuilding reports is free.

---

## 2. Their results (self-reported)

Models: Claude Haiku/Sonnet/Opus 5.5 on all 990 tasks (charts 300, instruments 300, connections 300, counting 90 of 150);
GPT-6 Luna, GPT-6.2 Sol, Qwen 3.8 27B (Cerebras) on a fixed 255-task sample. Same prompt, 16,000-token budget, high effort.

| | Haiku | Sonnet | Opus |
|---|---|---|---|
| Clean, all families | 92% | 95% | 97% |
| Photographed | 84% | 90% | 91% |
| Photographed syringes (127 tasks) | 54% | 84% | 76% |
| Counting ~515 points | 0% | 27% | 73% |
| Tracing 1 of 32 identical cables | 50% | 50% | 75% |

255-task sample, clean→photo: Luna 87→83, Sol 96→95, Qwen 58→56, Haiku 92→87, Sonnet 95→91, Opus 96→93.
Charts are ~100% for Claude (450 clean chart tasks all right). Approx spend from their tables: ~$60 total.
No-image baseline: 0–14% on open-ended questions (yes/no and label answers can be guessed).

---

## 3. WHY models failed — what their data shows, and what it indicates

Their own writing is mostly descriptive ("where it breaks"). The causes below are read from their failure tables;
the "indicates" column is my interpretation, not their claim.

| Failure pattern (from their data) | Evidence | What it indicates |
|---|---|---|
| **Off-by-one-tick on fine scales, worse when photographed** | Syringes 100% clean → 54/84/76% photo; most misses "one tick off, either direction" (e.g. 18 vs 19, 27 vs 26, 0.8 vs 0.9) | Models read the scale coarsely: they locate the needle/stopper roughly and interpolate. Fine sub-tick localisation is not reliable; blur/perspective removes the last bit of precision. A perception-resolution limit, not a reasoning limit. |
| **Rounding to the nearest printed number** | Qwen answers 20 psi when needle is at 16, 0.25 mL for 0.21; 2/22 clean syringes right | Model snaps to labelled ticks instead of counting unlabelled ticks. Prior ("answers are round / labelled") overrides the pixels. |
| **Estimating instead of counting** | Opus/Haiku replies: "approximate… I estimated this rather than counting every point"; 0% at ~800 points | Models know counting is infeasible in one pass and fall back to a guess. Capacity/attention limit grows with object count; bigger models hold out longer (Opus 515 vs Haiku/Sonnet 300). |
| **Losing a line among look-alikes (switching cable at a crossing)** | Wrong cable answers range from next port to 9 ports away; Haiku 43% / Sonnet 79% at 24 cables; Opus holds to 32 | Sequential tracking through many crossings fails: no persistent identity of a line. Failure scales with number of distractors. |
| **Set answers wrong by one member / list errors** | Gears CCW set: Sol missed `U`; Haiku listed extra/reordered letters | Multi-step mechanical simulation is error-prone even when each step is simple; any one slip breaks an exact set. |
| **Clock/format slips on clean images** | Haiku "12:34" for 6:34; "703" for 43 min | Hour/minute hand confusion and unit formatting errors; small models only. |
| **Photo twin of the same task fails even when clean passes** | Haiku 88, Sonnet 51, Opus 64 tasks right clean but wrong photographed | Robustness gap: accuracy on clean benchmarks overstates real-world performance. |
| **Reasoning budget exhausted** | Qwen: 87 of 985 requests used the full 16,000 tokens, no answer (scored wrong) | Over-thinking small open model; evaluation-harness effect, not pure vision. |
| **Model caught a generator bug** | Opus answered "None" for CCW gears in a prototype; gear was drawn undersized so it touched nothing; Opus was right | A failing model can reveal a bad task. Good argument for model-in-the-loop QA of the factory. |
| **Different models, different failure** | Sol is best on photos (only one to read all 22 photographed syringes); Luna weak at counting (43%) | Failure map is model-specific; a leaderboard average hides it. |

### Do they explain how to IMPROVE the model?
**No.** Their project stops at measuring and locating the break point. They give no training/teaching experiment.
They say the factory "keeps making fresh, verified tasks" at each model's edge, implying use as training/eval data,
but nothing is tested. (We *did* test one — worked examples in context — and it failed: Luna 2/24→2/24, Gemini 1/24→3/24.)

Their implied improvement levers (inference, not claimed):
- Fine-tune on photographed twins and contrast pairs (same question, answer flips) so the model must actually read.
- Train on instrument tasks with the tick-count trace they already store (`trace` field) as a reasoning target.
- Add a counting tool / crop-and-count strategy for dense plots; the data shows models don't self-organise this.
- Evaluate with image-conditioned controls (blind, contrast, photo) so gains are real reading, not priors.

---

## 4. Where Dum Aloo BEATS Third Angle (be honest)

| # | Area | Dum Aloo | Third Angle (us) | Why it matters |
|---|---|---|---|---|
| 1 | Evaluation scale | 990 tasks, 300/family; 6 models, 3 labs | 200 items, 40/family; 3 models, 3 labs | Our Wilson intervals are wide; theirs are tighter |
| 2 | Built-in controls | contrast pairs, no-image baseline, photo twins, OCR read-back on every run | no-image/wrong-image controls, photocopy/phone-photo twins; no contrast-pair set for v4 | Contrast pairs separate reading from guessing |
| 3 | Mutation tests of the *generator* | 13 tests break the renderer and prove gates catch it | fault injection corrupts finished artifacts (15/15) only | Answers our weak spot "independent proof is a pixel recount of our own render" |
| 4 | Human audit tool | `vtf audit` blind review, importable verdicts, shared scorer | human quiz covers only v2 families; v4 headline has no human baseline | Our #1 weak spot: "vision or patience?" |
| 5 | Evidence packaging | `docs/evidence/` + one script run inside Docker + CI that regenerates samples + failure-cases doc | no CI for tests/gates (only a keep-warm workflow); several stale doc claims | Judges can verify theirs in one command |
| 6 | Criterion → proof table | README table mapping all 5 judging criteria to evidence | our docs don't map to the rubric explicitly | Cheap, high-value presentation |
| 7 | Rejected-task transparency | `rejected.jsonl` with gate + reason; funnel table (e.g. 143/443 charts rejected) | gates reject, funnel not shown prominently | Shows the gates actually bite |
| 8 | Typed answers + tolerances | number tolerance < half a tick, names, sets, clock times; one scorer | mixed (multiple choice + numeric) | Cleaner scoring story |
| 9 | Web app completeness | full create-run/progress/audit app with accounts | Factory + gallery + leaderboard + BYOK | Usability for non-experts |
| 10 | Packaging | video, poster, GitHub Pages, deck.md, submission.md | video, deck, pitch script | Comparable, theirs more complete |
| 11 | Reproducibility claim safety | "same seed ⇒ same tasks", compare ignores pixel hashes only | our "byte-identical" claim fails outside Docker (8/420) | Our claim is overstated |

## 5. Where Third Angle BEATS Dum Aloo (keep and lead with)

1. **Hardness.** They admit "a new type of image doesn't make a hard test by itself"; their charts are 100%, clean overall 92–97%.
   We have bolt-circle counts at Gemini 1/40, Luna 3/40; pipe routing Gemini 8/40, Luna 3/40.
2. **Proof strength.** CP-SAT forced counts/sections, two independent mirror solvers, exhaustive assembly search. Theirs: one derivation + solvers only inside tests.
3. **Evaluator integrity.** We caught Gemini's CLI writing Python with tools "off" (100% → real 88-for-75 teeth at 98% confidence). They don't report this.
4. **Calibration.** 130/297 wrong answers at ≥80% confidence; 95% of Luna's wrong counts are round numbers. They have no confidence analysis.
5. **Breaking-point search and Harbor export** (`breakpoint.py`, `harbor_export.py`), and a published negative result (teaching didn't help).
6. **Domain novelty.** Their charts are the organisers' own example; engineering drawings are barely covered by competitors.

---

## 6. What we need to CHANGE or IMPROVE (prioritised; ~2 days to the 20 Dec finale)

Do these in order. Do not add new families.

1. **Fix stale/overstated docs** (list: `innodata/local/05_meeting_prep.md` §16). Highest priority:
   - "byte-identical on this machine and in Docker" → "byte-identical in Docker, pixel-identical elsewhere".
   - "check every certificate" → section and assembly have no family-specific G3 check.
   - scale "re-measured from extension lines" → recomputed from generator coordinates.
   - Report error-bar sentence ("Opus 4–8 items") is wrong for v4 (40 each).
   - Human-quiz claim ("same certified items") only true for v2.
2. **Add a "judging criterion → evidence" table** to README and deck (copy their structure).
3. **Add generator-level mutation tests** (they have 13). Examples: drop one hole from a bolt-circle drawing and prove the pixel recount gate fails;
   swap two pipe segments and prove the routing check fails; shift an extension line and prove scale fails. Directly fixes weak spot #4.
4. **Add CI**: run `pytest` + `python -m thirdangle.gates` on push; add one script that saves logs to `docs/evidence/` (tests, gates, timings, fault catches).
5. **Produce a failure-cases doc** like theirs: what each gate rejected and why (we have retries/duplicate logic but no visible funnel), plus a table of model misses per family.
6. **Human baseline on the v4 families** (bolt circle, pipe routing, spot, scale, impossible): even ~10 people, 5 items each. Answers "vision or patience?".
7. **Raw-API sample** (a few dozen items per family) to remove the "agent-CLI hidden prompt" confound.
8. **More items for the headline cell** (bolt circle, 1–2 models) if cost is small, to tighten the interval. Their 990-task scale is the bar.
9. **Add a contrast-pair set** for at least bolt circle (n vs n±1 holes, same question) so "reading vs guessing" is shown directly.
10. **Tidy the repo**: untrack `webstudy/.vercel/` and `supabase/.temp/`.
11. **Pitch positioning**: one slide "Dum Aloo-style charts/instruments ≈ 100% clean; our engineering-drawing families 1/40". Prepare the answer to "why not charts?".

## 7. What we can REFER / borrow from them (concrete)

| Borrow | From | How to use it |
|---|---|---|
| Layout record (box of every label/mark) | `src/vtf/families/drawing.py` | Makes grounding/legibility checks generic; could automate "is every hole visible/unobstructed" for bolt circles |
| Pixel-probe + mutation-test pattern | `tests/test_new_families.py`, `docs/evidence/mutation-tests.log` | Template for our generator-breaking tests |
| Ambiguity/resolution gate | `src/vtf/validators/ambiguity.py` | Reject items whose answer depends on a gap < N px (our scale/option-gap families) |
| Contrast pairs | `src/vtf/core/contrast.py` | Re-use idea for bolt circle (one hole added) |
| Photo twin with layout mapped through perspective | `src/vtf/core/capture.py` | Re-run our legibility gate on our phone-photo twins instead of assuming |
| OCR read-back as an independent legibility check | `src/vtf/evidence/ocr.py` | Use Tesseract on our dimension labels / scale numbers |
| Failure-cases doc generator | `scripts/evidence_summary.py`, `docs/evidence/failure-cases.md` | Copy structure for our "what we rejected and why" |
| Evidence script + CI | `scripts/collect_evidence.sh`, `.github/workflows/ci.yml` | One-command proof for judges |
| Typed answers + shared scorer | `src/vtf/validators/` | Same scoring function in eval and human study |
| Criterion table | README "Judging criteria" | Paste-and-adapt |
| Reply cache keyed on model+effort+prompt+image bytes | `src/vtf/clients.py` | We already cache by SHA; align and document |
| Photo-vs-clean delta as a headline | README findings | Our degrade twins already give this (Luna 45→25→15%); promote it |

### "Why did the model fail, what does it indicate, how do we improve" — suggested framing for OUR project
Combine their taxonomy with ours:
- **Why it fails:** (a) perception resolution (off-by-one tick, 1 mL syringe photo), (b) prior over pixels (round numbers: ours 95% of Luna's wrong counts), (c) counting capacity (their 300/515-point break; our bolt circle 61–140), (d) line identity lost through crossings (their cables; our pipe routing), (e) calibration failure (we show confident wrongness).
- **What it indicates:** models are not measuring; they pattern-match to expected answers, and cannot signal when they're uncertain.
- **How to improve:** fine-tune on factory data (untested; our in-context teaching failed), crop-and-count / tool-use for counting, contrast-pair training, calibration training, evaluate with controls. State clearly that only our in-context test was run.

---

## 8. Dum Aloo's own stated limitations (usable against them, politely)
- Photos are simulated; real photos likely harder, so photographed results are optimistic.
- 7–46 tasks per difficulty level; counting covers only 90 of 150; breaking points are estimates.
- Non-Claude models only 255 of 990 tasks; one effort/setting per model.
- Gauges under-represented (45 of 300) because near-copy check removes them.
- Single OCR engine.
- Their clean results are near ceiling (92–97%): the factory mostly finds failures only after adding photo/density dials.
