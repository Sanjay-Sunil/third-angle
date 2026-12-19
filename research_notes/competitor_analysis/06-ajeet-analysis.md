# 06 · Ajeet — "SUBTEXT" (24f3003188/subtext) — Track 2 (visual) — STRONGEST "why did it fail" analysis

Read: README (~130 lines), TECHNICAL.md §5.3 (why answers were wrong), §6 (discussion), §7 (limitations), file tree. Did not run or read code. Self-reported numbers.

## What it is
Synthetic **health-insurance claim files** with the reviewer's pen marks (strike-outs, NON-PAYABLE stamps, "NME" notes, ticked boxes). Marks decide money; text-only readers miss them. Question: does the model actually read the ink?

## Pipeline
1. Write the claim from a seed (patient, hospital, bill lines, reviewer marks) + a rule pack.
2. **Rule engine computes every answer before drawing** (no labeller).
3. Draw pages with handwriting, stamps, seals, signatures.
4. **Capture conditions:** clean scan, phone photo on desk, folded letter, dim light, partly cropped.
5. **Answerability check:** if the photo destroyed the evidence the correct answer becomes "cannot determine" (so a model is never penalised for the impossible).
6. Ask models; **explain each wrong answer** automatically.

**Twins:** every claim exists in several versions identical except the ink; credit only if all versions answered right ("same words, different ink"). Also "text-layer twins" and "rule packs: same ink, different meanings".
**Gates:** G4 pixel check the mark is visible; **G5 blind baseline** (visual necessity vs the printed layer); G6 human audit tool (built, NOT run for submission — they admit it); plus answer checking.
**Scale:** 320 documents, 3,840 questions.

## Results (same 1,560 questions)
| | Accuracy | Bill totals / line lists | Reads "NME" notes |
|---|---|---|---|
| Claude Haiku 5.5 | 83% | ~half right | 86% |
| GPT-4.1 | 61% | none right | 29% |
| GPT-4.1-mini | 60% | none right | 32% |
| Text-only reader (no ink) | 46% | none | 0% |
Haiku: 99% on clean scans, 75–85% on degraded captures. GPT models: barely above text-only (+14).
**No model abstains:** when the photo destroyed the evidence the GPT models still answered confidently every time.

## WHY models fail — their automatic error attribution (copy this idea!)
For each wrong answer the scorer **re-runs the solver under hypotheses** ("ignore every mark", "ignore stamps", "treat underlines as disallowing", "bind marks one row too high", "ignore room cap", "read tick as another option", "accept witness signature"...). Any hypothesis that reproduces the model's exact answer becomes the label. For bill totals, a **subset search** over marked lines finds the smallest set of flipped lines reproducing the model's number (`missed:stamp_nonpayable@6`), and separates "saw wrong lines" from "added its own list wrongly".
- GPT-4.1: "missed some marks and over-read others" (270), "total does not follow from its own list" (260) — mis-adds even its own list; misreads ticks 110, Network box 67.
- GPT-4.1-mini: **ignored every annotation** and reported printed gross in 112 answers; misjudged insured's signature 138 times.
- Haiku: errors spread thin — cross-page consistency 43, totals not matching its list 35, partial line errors 31.
- ~20% of wrong answers match no single hypothesis (combinations).
### What it indicates
Capture quality and mark reading are **separate skills**: Haiku limited by capture, GPT by not reading marks at all. Totals **compound** errors (one missed mark → wrong total). Exact-set questions (disallowed lines) separate models best (51% vs 0%). A model at ~60% cannot decide payable amounts without human review.
### How to improve (their view)
Not trained. Implied: train on twins (same text, different ink) so ignoring ink is penalised; train abstention; use line-level error labels as a curriculum (fine-grained feedback rather than a single score).

## Limitations (their own)
Synthetic pages cleaner than real; 3 models only (Azure + prepaid gateway); Haiku on 130-doc sample; single sample per question at default temperature; **human audit not run**; OCR could recover some marks (leakage handled via G5 against the clean printed layer); templated questions; gateway reset connections at 8 parallel requests.

## Where they beat us
- **Automatic cause attribution per wrong answer** (we only report confidence and round-number pull).
- **Answerability gate with "cannot determine" labels** after degradation — we degrade (photocopy/phone) but keep the same answer; add an "evidence destroyed ⇒ abstain" variant.
- Twins that share printed text and differ only in the decisive feature; credit only when all twins correct (strict, like our circular evaluation).
- Strong practical-impact story (money decided by marks) and clear use-case sentence for Innodata.
- Reproduce-from-saved-results command (`subtext score showcase` re-scores free).
## Where we beat them
Three frontier vendors with tool-use detection; CP-SAT proofs; calibration; hard families (models near 0); breakpoint search; Harbor export. Their ink-marking task is a domain with *stronger* real-world money impact though.
## What we should change / borrow
1. **Build an error-attribution module for bolt circle / pipe routing**: re-run the solver under hypotheses ("counted only visible holes", "skipped hidden", "rounded to nearest 10", "double-counted at a seam", "took the neighbouring pipe at the crossing") and label every wrong model answer. Directly answers the user's question "why did it fail".
2. Add an **abstain-label** variant (evidence removed/degraded) and score confident answers on it.
3. Strict "all twins right" metric for twin sets (we have CircularEval for options).
4. Include a one-command re-score of saved model answers (`score`) — we have caching; expose it as a documented command.
5. Copy §5.3/§6 layout: per-model failure list + "what this means for Innodata" paragraph.
