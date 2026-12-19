# 00 · Competitor study index + what KKCA / Third Angle should do

Written 18 Dec 2026 (finale 20 Dec). Everything here is from reading the other teams' READMEs/docs, NOT from running their code; all their numbers are self-reported. Reading depth per project is stated in each file. Our own facts come from `innodata/local/05_meeting_prep.md`.

## Files (one per team, in this folder)

| # | Team | Track | Repo(s) | Notes file | Depth read |
|---|---|---|---|---|---|
| 01 | Dum Aloo | 2 visual | innodata-dumaloo | `01-dum-aloo-analysis.md` | README, technical, deck, evidence (deep) |
| 02 | KKCA (us) | 2 visual | third-angle | — (our own project) | — |
| 03 | Vektor Labs | 1 + 2 | crucible (T1), pipeforge (T2) | `03-vektor-labs-analysis.md` | README only |
| 04 | Gradients | — | none found | — | — |
| 05 | Raju | 1 coding | crucible | `05-raju-analysis.md` | README top ~170 lines |
| 06 | Ajeet | 2 visual | subtext | `06-ajeet-analysis.md` | README + TECHNICAL §5–7 (deep on failures) |
| 07 | Last of Us | 1 coding | ClauseForge | `07-last-of-us-analysis.md` | README top ~120 lines |
| 08 | BilotaAI | 2 visual | vsfactory (Knotwork) | `08-bilotaai-analysis.md` | README key sections (deep on eval/post-training) |
| 09 | EkaYantra | 2 visual | EkaYantra | `09-ekayantra-analysis.md` | README lines 1–380 (deep on studies) |
| 10 | Libraaitek | — | none reachable | — | — |
| 11 | Dristi | 1 coding | click-task-factory | `11-dristi-analysis.md` | README top ~170 lines |
| 12 | Kanyarasi | 1 coding | innodata-task-factory | `12-kanyarasi-analysis.md` | README top ~140 lines |
| 13 | Gauge Theory | 2 visual | needlepoint | `13-gauge-theory-analysis.md` | README + gates + findings (deep) |
| 14 | Abinesh S | — | none found | — | — |
| 15 | Anomaly | 1 coding | Hindsight-Forge (+Web) | `15-anomaly-analysis.md` | README only, no result numbers |

Our track is Track 2 (visual). **Direct competitors: 01 Dum Aloo, 03 PipeForge, 06 SUBTEXT, 08 Knotwork, 09 EkaYantra, 13 Needlepoint.** Track 1 teams (03 Crucible, 05, 07, 11, 12, 15) compete in a different category; take only their validation/evidence habits.

---

## 1. WHY a model fails a visual task — synthesis across all Track 2 projects

| Cause (what the data shows) | Seen in | What it indicates |
|---|---|---|
| **Fine localisation / off-by-one-tick**, worse after photo degradation | Dum Aloo (syringes 100%→54–84%) | Perception resolution limit: models read coarsely then interpolate |
| **Prior over pixels** (round numbers, nearest printed label, expected answer) | Dum Aloo (Qwen), us (95% of Luna's wrong counts round), Needlepoint (Flash-Lite invents a reading) | Model answers what it expects, not what it sees |
| **Counting capacity** (breaks at ~300–515 points; our 61–140 holes) | Dum Aloo, us | Attention/capacity limit grows with object count; larger models hold longer |
| **Losing a line through crossings** (cable/pipe/wire tracing) | Dum Aloo, Knotwork (rack/PCB weakest), Needlepoint (Opus 16→6/16), us | No persistent identity of a line; failure scales with distractors/crossings |
| **Colour stands in for tracing** (shortcut) | Knotwork (59.4% vs 3.1% monochrome) | Model is not following a path; test with identical-colour variants |
| **Ignores the decisive evidence** (ink, marks, premise) | SUBTEXT (GPT models ignore marks), Knotwork (no premise checking), PipeForge (red badge) | Text/label shortcut; twins that keep text and change decisive feature expose it |
| **No abstention** (answers when evidence is destroyed/missing) | SUBTEXT, Needlepoint (65% invented readings), Knotwork (not measured) | Overconfidence; calibration absent. We measured confidence; add abstain items |
| **Surface sensitivity** (recolour/regeometry flips answers) | Needlepoint (26% Haiku), EkaYantra redraws | Answers not invariant to irrelevant changes |
| **Answers from habit when a fact changes** | EkaYantra (SmolVLM repeated old answer 24/36) | Memorised/typical answer, not reading |
| **Reliability gap** (right sometimes, not every time) | Knotwork (pass@3 vs pass^3 ≥10 pts in 11/15 cells) | Lucky guesses; need repeat metrics |
| **Format/budget failures** | EkaYantra (22% unscorable), Qwen exhausted 16k tokens (Dum Aloo) | Harness effect — report separately from vision |
| **Task itself ambiguous/leaky** (benchmark's fault) | Needlepoint (50% "failure" was near-tangent crossings), PipeForge (header leak), us (human-audit-style defects) | Always validate before concluding a model fails |
| **Multi-step composition** (totals, multi-hop) | SUBTEXT (totals compound), Knotwork (multi-hop floor 11–17%) | One slip breaks exact answers; partial credit reveals per-step accuracy |

## 2. HOW competitors show or propose improving the model

| Approach | Who | Result |
|---|---|---|
| Fine-tune small VLM with LoRA on verified tasks, pre-registered rule | EkaYantra | +26.9 pts on trained families; **−6.7 on unseen families, −3.2 on ChartQA ⇒ no transfer, some harm** (honest negative) |
| Post-training pack: grounded vCoT with pixel boxes, SFT/DPO/GRPO, anti-reward-hacking reward (box IoU gate) | Knotwork | Infrastructure built (55 SFT/354 DPO/59 GRPO); I saw **no before/after** gain reported |
| In-context worked examples | **us** | Failed (Luna 2/24→2/24; Gemini 1/24→3/24) |
| Automatic failure attribution to guide fixes | SUBTEXT, Needlepoint | Labels causes per wrong answer (hypothesis re-solve / operation) |
| Counterfactual twins to split perception vs reasoning | Knotwork, EkaYantra (text-only), PipeForge | Tells whether to fix the encoder or the reasoning |
| Calibrated difficulty to target failure region | Dum Aloo, Needlepoint, us | Gives a curriculum |
| Improve the *task/verifier* (not model) | all Track 1 teams | Repair loops, red team, amendments |

**Takeaway for us:** nobody has shown a general fix. The honest, defensible statement: *failures cluster in specific skills (counting capacity, line tracing, abstention); our factory can produce unlimited certified, labelled-by-cause training data; in-context examples did not help; fine-tune transfer is the open test — and EkaYantra's pre-registered negative transfer result shows what an honest report looks like.*

---

## 3. Where competitors beat us (consolidated, ranked by threat)

1. **Independent verification of the answer** — Knotwork (trusted kernel re-derives from masks, isolated imports) and Needlepoint (image-only decoders + wire tracer, per-class fault recall n=100, scorer mutation tests, byte-identical dataset recipe). Our bolt-circle "independent" count is a recount of our own render.
2. **Failure-cause attribution** — SUBTEXT (hypothesis re-solve, subset search) and Needlepoint (operation-level). We report confidence and round-number pull only.
3. **Evidence packaging and CI** — Dum Aloo (evidence folder, CI, criterion→proof table), Raju (numbers generated from evidence, CI enforces README match).
4. **Scale** — Dum Aloo 990 tasks/6 models; Needlepoint 456 tasks/5 models; we have 200 items/3 models.
5. **Human audit actually run** — Needlepoint (27/30, found a real defect). Ours covers only v2.
6. **Honest transfer experiment** — EkaYantra fine-tuned and published a pre-registered negative result.
7. **Twin/robustness designs** — PipeForge (abstain/distractor), EkaYantra (redraws, noise floor, text-only), SUBTEXT (same text different ink), Needlepoint (recolour triples).
8. **Post-training pipeline** — Knotwork.
9. **Reliability metric** (pass@k vs pass^k) — Knotwork.
10. Docs that don't contradict the code — everyone's evidence is auto-generated; ours has 8 stale items.

## 4. Where we beat them (keep and lead with)
- Our failures are real and large on frontier vendors (bolt circle Gemini 1/40, Luna 3/40; pipe routing 8/40 and 3/40). Competitors' frontier models score 95–100% on most of their families.
- Strongest proofs for 3D reasoning (CP-SAT forced counts, twin mirror solvers, exhaustive assembly).
- Caught an evaluator cheating (Gemini CLI wrote Python with tools "off").
- Confidence calibration (130/297 wrong at ≥80% confidence).
- Breakpoint search, Harbor export, 10 families, negative teaching result disclosed, engineering-drawing domain nobody else covers.

---

## 5. ACTION PLAN for KKCA / Third Angle (2 days; do in this order)

**P0 — credibility (hours)**
1. Fix the 8 stale-doc items (`05_meeting_prep.md` §16). Say "byte-identical in Docker, pixel-identical elsewhere".
2. **Generate README/deck numbers from `runs/` by a script** + CI check (Raju's `sync_docs --check`). Add CI running `pytest` + gates + fault injection on push.
3. Add a criterion→evidence table to README/deck (Dum Aloo, Crucible).
4. Add a **"findings → amendments"** table: every defect we or a human/competitor-study found, and the fix (ClauseForge style).

**P1 — validity (≈1 day)**
5. **Independent bolt-circle counter** that does not share the generator's logic (different algorithm on pixels; generator never sees it) and an **independent pipe tracer** (Needlepoint W2/G4 design).
6. **Mutation tests for the generator and scorer**: drop a hole, swap a segment, shift an extension line; scorer cases "75 / ≈75 / 75.0 / 76 / hedged / two answers / empty".
7. **Per-class fault-injection recall with larger n** (≥ 6 classes, n=100 each).
8. **Blind human audit** of ~30 v4 items; report agreement and any defects (Needlepoint found one).
9. **Noise floor**: re-ask the identical bolt-circle image; report how often each model changes its answer (EkaYantra).

**P2 — insight, i.e. "why did it fail" (≈1 day)**
10. **Error attribution module** (SUBTEXT idea): for each wrong bolt-circle answer, test hypotheses — "counted only a subset of arcs", "rounded to nearest 10", "double-counted at the 12 o'clock seam", "answered a typical tooth count" — and for each wrong pipe-routing answer — "took the adjacent pipe at crossing k" — and publish the label share per model.
11. **Perception vs reasoning table**: drawing vs geometry-as-text per family (2×2: right both / misread / only with image / wrong both).
12. **Abstain variant**: hide part of the evidence; the right answer is "cannot determine" (PipeForge, SUBTEXT, Needlepoint); score confident answers.
13. **Monochrome/identical-colour pipe variant** to test colour shortcut (Knotwork).
14. **Redraw twins** for bolt circle (same N different layout ⇒ same answer; N±1 ⇒ answer changes) with "kept answer / followed the change / repeated old answer".
15. **Item-difficulty label** from how many models solved each item; item-discrimination share (Kanyarasi/Anomaly).

**P3 — improving the model (stretch; only if time)**
16. Export SFT/DPO pairs with grounded traces and pixel boxes for bolt circle and pipe routing (Knotwork format).
17. One LoRA fine-tune of a small open VLM with a **pre-registered** split and success rule; report held-out seeds AND held-out family, even if transfer is negative (EkaYantra).
18. Report pass@k vs pass^k for 1–2 models at T>0.

**Pitch changes**
- One slide: "Where others' models score 95–100% (charts, instruments, incident boards) ours score 1/40 — and here is why, by cause."
- Be ready: "Why not charts/instruments?" (they saturate); "Is it vision or patience?" (human baseline); "Is your proof independent?" (new counter/tracer + mutation tests).
- Disclose limitations before the jury does (synthetic, small n, CLI backends).

## 6. Warnings
- Do not copy competitors' numbers into our claims; they are unverified.
- Don't add new families now; depth of validation beats breadth.
- Pre-register any new experiment (write the success rule first) so a negative result still reads as rigour.
