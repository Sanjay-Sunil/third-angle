# 13 · Gauge Theory — "NEEDLEPOINT" (TusharTechs/needlepoint) — Track 2 (visual) — status "Probable" — MOST SIMILAR TO US

Read: README first ~130 lines + sections "How it works", gates, "Verifying the verifiers", "Detailed findings", "Known limitations"; TECHNICAL.md model panel lines only. Did NOT read docs/VALIDATION.md, code, or evidence/*.md reports. Self-reported. 6,661 files (frozen evidence incl. every model response). Live HF Space Studio, demo video (https://youtu.be/3xCQ09cFSQw), Docker offline, Harbor 0.25 packages, WCAG 2.2 AA accessibility doc.

## What it is
Certified visual tasks for **industrial control-cabinet inspection**: analog dials, linear gauges, 7-segment displays, alarm bands, wiring diagrams. Ground truth first, deterministic render, every question is an executable program. A task ships only if an **independent image-only decoder reads the same answer back from the pixels** and all gates pass; the gates are themselves mutation-tested.
Question ops: READ, THRESH, COMPARE, DIFF, COUNT_ALARM, SCALE, BIND, ABSTAIN, TRACE (+ MAP, multi-wire partial credit).

## Gates (very close to ours)
G0 determinism · G1 glyph coverage · G2 legibility (≥11 px, WCAG contrast ≥4.5) · G3 visibility (pixel diff of evidence) · **G4 image-only decoders** (dial: face, ticks, from-scratch font-template OCR, needle angle; linear; 7-segment) · G5 decision margin (≥6° dial) · G6 leak · G7 duplicates · G8 reserved red (added after human audit) · W1 crossing angle ≥22° · **W2 image-only wire tracer** must land on the answer.

## Evidence on the verifiers
- Fault injection: 6 classes × n=100, recall **100%** each caught by intended gate; 17% of clean candidates also rejected (never shipped).
- Checker mutation tests 282/282; frontier set 804/804 (partial credit forms).
- Harbor nop/oracle 24/24; reproducibility 696/696 byte-identical images.
- **Blind human audit: 27/30**, found one real defect (red liquid fill read as alarm band, Opus misread it too) ⇒ gate G8.

## Results (456 certified tasks × 5 models, 3 vendors)
| Set | astra | Opus 5.5 | Luna | Haiku 5.5 | Flash-Lite |
|---|---|---|---|---|---|
| Instruments, industrial (300) | 99.7 | 98.3 | 83.7 | 75.3 | 70.7 |
| Healthcare profile (60) | 98.3 | 98.3 | 81.7 | 63.3 | 61.7 |
| Wiring (96) | 95.8 | 80.2 | 41.7 | 40.6 | 19.8 |
| Wiring hardest (14 wires,18 stages) | 14/16 | 6/16 | 2/16 | 2/16 | 1/16 |
Added for finale: wiring levels 7–9 (16/18/20 wires), MAP tasks with **partial credit**: astra all-correct 80% (96% per wire), Luna 0/60 all-correct, refuses "cannot determine" on 47 of 60 even though wires proven traceable. Gate acceptance falls to 19–34% at levels 8–9.
Cost: ~$18 for the whole 5-model evaluation; CPU-only generation 7.5–37 tasks/s.

## WHY models fail (their findings — "automatically attributed")
1. **Frontier models have nearly solved clean instrument reading** (astra 99.7, Opus 98.3).
2. **Wire tracing separates models, difficulty calibratable**: Opus 16,16,14,14,11,6 /16 over levels 1–6; Luna/Haiku collapse from level 3.
3. **Cheaper models fabricate on missing evidence (ABSTAIN):** Flash-Lite gives a number 65% of the time when no needle exists; Haiku 35%; astra/Opus abstain correctly.
4. Operation-specific failures: DIFF Haiku 45%, Luna 62%; COUNT_ALARM Luna 65%, Flash-Lite 35%.
5. **Validity changes conclusions:** unvalidated probe said astra fails 50% of wire traces — those tasks had 2–6° near-tangent crossings; on certified tasks 92/96 ⇒ *the original "model failure" was ambiguous tasks*.
6. **Surface robustness:** recolouring a dial (same reading) flips 26% of Haiku's answers, 10% of Luna's; changing geometry flips 30% / 12.5% (n=80 triples; CIs overlap).
7. No text shortcut: text-only blind floor ≤ chance (astra 7%, Opus 25%).
Indicates: failures are operation- and difficulty-specific; cheap models hallucinate rather than abstain; some apparent failure is task ambiguity ⇒ validation is essential.

## Limitations (own)
Synthetic-to-real gap; decoder independence partial (shares developer's understanding); yield loss biases certified sets to decoder-friendly layouts (hard diagrams may be easier than uncertified ones); small cells n=8–30.

## How to improve the model
Not their focus: capability map + cost-per-task to pick the safe model per operation; "dataset recipe" to regenerate. No fine-tuning.

## Where they beat us
- **Independent image-only decoders + wire tracer from pixels** for every certificate (we use CP-SAT for 3D families but only a pixel recount for bolt circle; no independent pixel tracer for pipe routing).
- **Gate fault-injection with recall per class (n=100, 100%)** vs our 15 faults.
- **Grader mutation tests** (282 + 804).
- **Partial-credit MAP tasks** (graded, informative) vs our all-or-nothing.
- **Dataset recipe** that rebuilds the frozen set byte-for-byte; Harbor matrix 24/24.
- **Operation-level failure attribution** and **abstain tests** and **surface-robustness triples**.
- Human audit actually run (30 items, found a real defect); accessibility doc; healthcare profile.
- 5 models, 456 tasks, with a cost table.
## Where we beat them
- **Harder, more diverse families (10 vs 2)**, models actually collapse on our bolt circle/pipe routing/scale; theirs: top models 96–100% on instruments.
- Vendors include Gemini agent CLI exposure/tool-use cheating catch; calibration; breakpoint search; negative teaching result.
- CP-SAT forced proofs for 3D reasoning.
## What we should change / borrow
1. **Image-only tracer for pipe routing** and **image-only counter for bolt circle independent of the generator** (their G4/W2 design). Our pixel recount is of our own render — do it with a different algorithm (e.g. Hough/connected components) and keep generator blind.
2. **Per-class fault-injection recall with n=100** (add our own 6+ classes; we have 3).
3. **Mutation-test the scorer**: right, one-off, scale-slipped, flipped, hallucinated, missing, alternative forms.
4. **Partial credit** for multi-answer items (e.g. count in arcs, multi-pipe routing).
5. **Dataset recipe JSON** that rebuilds the frozen v4 set byte-for-byte + hash manifest in README.
6. **Decision-margin gate** (their G5: ≥6°) → for bolt circle: reject items where hole spacing is below detection margin.
7. Run a **blind human audit** of 30 v4 items (they found a real defect from 30).
8. Report **surface-robustness triples** (recolour/regeometry same answer) for one family.
9. Report operation-level (which question type) failure shares.
