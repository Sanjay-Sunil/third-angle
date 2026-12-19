# 09 · EkaYantra (Parva-28/EkaYantra) — Track 2 (visual) — status "Probable" (video committed in repo)

Read: README lines ~1–380 (start-here, results, understanding study, Teach a Model, Trust Audit) and section index. Did NOT read backend code, `submission/` docs, or the later sections (families, API inventory). Self-reported. Huge README (115 KB), 1,900 files. Next.js + FastAPI app, Docker, deployed on Render free plan. Whole project cost **$0** (free tiers). 288 tests.

## What it is
Visual reasoning task factory + evaluation workspace. **25 image families, 41 question types** (network diagrams, bar/pie/financial charts, tables, grids, seismograms, lab reports, river gauges, medical sources, solar inspection…). Primary study: can models read network diagrams to tell an *essential-link outage* from *a failure with a backup route*? Answers validated by NetworkX and a separate BFS plus a third checker that reads the answer back from pixels.

## Studies (all committed and replayable offline)
1. **Primary network study:** 16 frozen diagrams + 16 holdout. "Always answer Yes" = 12/16 (75%) overall and 4/8 on failed-link diagrams. SmolVLM 12/16 is graded exactly like that rule: catches **0 of 4** essential outages. Mistral Large 4 (~1T) 16/16 both sets; Qwen 3.8 15/15 graded; Nemotron 120B 7/15.
2. **Cross-family study:** 20 families, 36 question types, 144 tasks, 5 models 0.5B→~1T. Baseline (most common answer) 70/144=49%. Mistral 95%, Nemotron-120B 60% (31 unscorable), Nano-30B 69%, Qwen3-VL-2B 48%, SmolVLM-0.5B 35%.
3. **Difficulty sweep:** 6 question types × easy/medium/hard (72 tasks).
4. **Understanding study:** 256 verified **redraws** of the originals: 170 keep every fact (answer must stay), 86 change one fact (answer must change). Plus **repeat-ask noise floor** and **text-only condition** (same question with facts as text) to separate *misreading the image* from *failing to reason*. "Understanding" = original and every redraw right.
5. **Teach a Model:** LoRA (rank 16, 1 epoch, free Kaggle T4, 95 min) on SmolVLM-500M with **3,400 verified tasks from 19 families**; split and success rule **pre-registered before training**.
6. **Trust Audit:** tests the grader itself.

## WHY models fail (their data)
- **Right answer ≠ understanding.** SmolVLM accuracy 35% → understanding 13%; Qwen3-VL 48→33%; Nemotron-120B 62→43%; Nano 67→57%; Mistral 100% kept.
- **Small models answer from habit when a fact changes:** SmolVLM repeated its old answer on **24 of 36** fact-changing redraws; Qwen3-VL 13 of 54.
- **Noise floor:** Nemotron-120B changes 25% of answers on the *identical* image asked again ⇒ part of its drop is variation.
- **Seeing vs reasoning (same question as text):** Nemotron-120B 9 tasks misread the image (right from text, wrong from picture) = *reading failure*; Nano got 20 wrong both ways = *reasoning failure*; small models often right only with the image.
- **Tracing connections hardest skill** (pooled 48% vs spatial 62%, maps 75%, charts 76%, tables/docs 82%).
- **Format discipline** is separate: Nemotron-120B left 22% replies unscorable (reasoned with answer buried).
- Difficulty hurts mid-size models (Nano 79→50%, Nemotron 86→68%); Mistral stays 100%.
- Always-Yes baseline shows many "good" scores are bias.

## HOW they improved a model: Teach a Model result (pre-registered)
| Test set | Base | Trained | Change |
|---|---|---|---|
| new pictures, trained families (401) | 36% | 63% | **+26.9 pts**, p<0.001 |
| 6 never-trained families (180) | 31% | 24% | −6.7 (p 0.088) — **no transfer** |
| ChartQA real charts (250) | 37% | 34% | −3.2, counts as **harm** by their rule |
Conclusion they state: verified tasks teach the families they cover; they did **not** teach general picture reading; on 5 of 6 unseen families the model gave one fixed reply ≥70% of the time. A word-count model without the image = most-common-answer baseline (125/401) ⇒ no text shortcut in training set.

## Trust Audit
0 of 756 tricky replies (hedges, two answers) graded correct; 336/336 clean answers correct; 3,215/3,216 saved grades reproduce; blind human-agreement sheet of 100 replies prepared but **not labelled**.

## Limitations (own)
4 originals per question type (screening, not rankings); hosted models covered only 6 families; Mistral run stopped mid-way (NVIDIA slowed); one model/one training run/~30 tasks per held-out family; organisers' "frontier" eligibility unconfirmed; mostly small/free models.

## Where they beat us
- **Redraw-based "understanding" metric + repeat-ask noise floor + text-only split** — the cleanest causal story for "why it fails". We have no noise floor.
- **The only team to actually fine-tune and publish before/after** with pre-registered rule and an honest negative on transfer. Our teaching attempt was only in-context.
- **Trust Audit of the grader** (we trust our own scorer).
- 25 families (breadth); $0 cost; Docker + web app with saved studies replayable offline; "always answer X" baselines for every study.
## Where we beat them
Frontier evaluation (Opus/Gemini/GPT with tool-check) vs their small/free models; difficulty (our models near 0 vs their top model 95–100%); proof strength (CP-SAT); engineering-drawing novelty; calibration.
## What we should change / borrow
1. **Repeat-ask noise floor** for our headline cell (ask the same bolt-circle image twice; report how often answers change). Cheap, big credibility gain.
2. **Redraw twin test**: redraw a bolt circle with the same N but rotated/different hole size → answer must stay; add/remove a hole → answer must change; report "kept answer" / "followed the change" / "repeated old answer".
3. **Text-only split** per family (we have geometry-as-text control) → publish a 2×2 table: right both / misread / right only with image / wrong both.
4. **Fine-tune a small VLM (LoRA) on our families** with a pre-registered split + success rule + held-out *family*; report transfer honestly even if negative. This answers "how can we improve the model".
5. **Always-most-common-answer baseline** shown beside every score (we balance answers; show the number).
6. **Trust-audit our scorer** (tricky replies "75 or 76", hedges, format errors).
