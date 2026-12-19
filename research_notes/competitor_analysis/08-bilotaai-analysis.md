# 08 · BilotaAI — "Knotwork" (swaritbkp/vsfactory) — Track 2 (visual) — CLOSEST to "how to improve the model"

Read: README sections 1–2, 5 (Arena + Claude test), 6 (post-training vCoT), 9–10 (limitations, failure cases), top table, CLAUDE.md (build manual), tree. Did NOT read the SPEC, model_tests markdown, or code. Self-reported numbers. Large repo (~1,000 files, 62 KB README).

## What it is
A **proof-carrying visual task factory** for industrial scenes: rack patch bays, cable tangles, analog gauges, panels, meter boards, PCBs. 6 domains, 12 question families. Same certified tasks drive (a) a **Model Arena** evaluation and (b) a **post-training pipeline** (grounded chain-of-thought, preference pairs, GRPO data, reward verifier), all offline. Live demo on GCP Cloud Run (offline mock mode, no live model calls).

## Architecture idea (the strongest in the field)
A **trusted kernel `knotcore`** (≈1,254 executable LOC, import-isolated, rasters + JSON only) *re-derives* each answer from renderer **object masks** (D3) and must equal the plugin's symbolic answer (D1). Five extra checks tie it to the visible image: beauty-only sanity oracle, **colour-vision-deficiency gate** (protanopia/deuteranopia), **stray-ink witness** (every inked pixel explained by a declared object), OCR on labels, 768-px legibility. Fail ⇒ quarantine with an exact `E_*` error code. Untrusted plugins; import-linter enforces isolation (3/3 contracts kept).

## Numbers
- Fault-injection matrix: 256/256 caught across 16 fault classes (4 seeds); 2/256 clean controls wrongly rejected. Golden self-test 102/102. 742 offline tests. Certification 384/385.
- Diversity (Vendi score) 2.1×–3.7× a recolour-only baseline.
- Throughput 544–831 certified items/hour on one vCPU ($48–$74 per 1M items).
- **Claude test (Dec 1), 96 fresh items, 6 domains, asked twice:** Opus 5.5 79.2%, Sonnet 5.5 54.2%, Haiku 5.5 43.8% (guess ≈24%). Per domain Opus: rack 62.5, PCB 68.8, panel 75, tangle 81, gauge 93.8, meterboard 93.8.
- v2 live audit (GPT-5.4, Gemini 2.5 Flash, Qwen3-VL-235B), k=3, T=0.7, 531 calls, $0.67; pack 55 SFT / 354 DPO / 59 GRPO. v1 audit 1,069 trials, $1.12.

## WHY models fail (their findings)
- **Tracing one cable/trace is the weakest skill**: rack patch-bay and PCB hardest for all Claude models; dial reading near ceiling.
- **Colour stood in for tracing (v1):** GPT-5.4 traced 59.4% of unique-colour cables but 3.1% of monochrome ones with identical geometry (McNemar p=4e-5) ⇒ shortcut, not path-following.
- **No model checked the premise** ("Yes" rate on true vs false premises equal: 23 vs 24).
- **Reliability gap:** 11 of 15 block×model cells have pass@3 − pass^3 ≥ 10 points (GPT-5.4 on tangle monochrome: solves 83% at least once, only 17% every time) ⇒ answers are lucky, not systematic.
- **Multi-hop floor:** panel hard logic 11–17% for every model.
- Combined monochrome + high stress on rack patch: GPT-5.4 61→27%.
- `knot counterfactual` builds certified twin suites to **separate perception failures from reasoning failures**.

## HOW they improve the model (post-training engine) — most relevant
- **Grounded visual chain-of-thought (`vcot.py`):** step trace built only from bundle files; every step cites a pixel box (0–1000 grid) of a real object; no model writes it; final answer = certified answer. Extraction ran on 400 bundles with 0 failures.
- **Anti-reward-hacking reward (`reward.py`):** a correct answer with full-image box, no boxes, or IoU<0.5 is capped at 0.150 and flagged `reward_hack_flag`.
- **Adaptive curriculum + Post-Training Pack** (SFT / DPO / GRPO).
- Counterfactual twins feed targeted training.
- Note: they report no before/after fine-tune result in what I read; it's infrastructure, not a proven gain. (EkaYantra *did* fine-tune and published before/after; see `09`.)

## Limitations (own)
Blocker 3.6 open: one shortcut-probe row (`panel P1_READ_TRACE`) beats chance 0.173 vs 0.164 limit, gate red; phase 3–5 gate records `ok:false` and not re-run; live results at floor; abstention not measured; `rack_patch` not in golden set; 2D orthographic renders; CPU-bound; English only.

## Where they beat us
- **Trusted kernel with import isolation + error codes** vs our single-pass generator-side checks; makes "independent proof" real (our weak spot #4).
- **Beauty-only oracle, CVD gate, stray-ink witness** — extra validity checks we lack.
- **Post-training pack** (SFT/DPO/GRPO) and **grounded vCoT with box citations** — we only have an in-context teaching experiment that failed.
- **Anti-reward-hacking reward** design.
- **pass@k vs pass^k** reliability metric + finding "gap ≥ 10 points".
- Fault matrix 16 classes (ours: 3 kinds ×5).
- Per-item throughput and unit-economics table; Vendi diversity metric.
## Where we beat them
Frontier-vendor failure stories: bolt circle 1/40; tool-use cheating discovery; confidence calibration; their open blocker/red gates and 3 different model sets across runs ("compare within one run, not across runs") weaken their headline; our families are all certified.
## What we should change / borrow
1. **Export our certified items as a post-training pack**: SFT with a grounded trace (e.g. "Step 1 locate circle; Step 2 count holes in arcs of 10; boxes of each arc"), DPO pairs (certified vs wrong), GRPO reward = answer + localisation. We have `harbor_export` and `teach.py`; extend to an SFT/DPO JSONL.
2. **Run one real fine-tune on a small open VLM** (LoRA) and report before/after on held-out *seeds* AND a held-out family (do what EkaYantra did).
3. Add **pass@k / pass^k** at T>0 for 1–2 models on bolt circle.
4. Add **monochrome/shortcut ablation** for pipe routing: same geometry with unique vs identical line colours (they found colour stood in for tracing).
5. Add a **stray-ink witness / OCR legibility** check to our renderer gates.
6. Add `knot counterfactual`-style **perception-vs-reasoning separation**: same question on (a) the drawing, (b) the geometry as text; we already have a "geometry as text" control — report it per family as a perception/reasoning split.
