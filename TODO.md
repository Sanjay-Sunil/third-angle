# Third Angle: TODO

Written 19 Dec 2026. Finale is 20 Dec per `docs/FINALE.md` (confirm the real time with Hack2Skill).
Sources: our repo as it is now, `finetuning/00_SHARED_PROTOCOL.md`, and
`research_notes/competitor_analysis/17-WHAT-OTHERS-DID-THAT-WE-DIDNT.md` (35-item list).

How to read this file:
- `[ ]` = not done, `[x]` = done. Hours are rough guesses for one person.
- **MUST** = we decided to do it for sure. **SHOULD** = do if MUST is finished. **LATER** = after the finale.
- Rival numbers are what they say about themselves. I did not run their code.

## Honest status (read this first)

| Thing | Truth today |
|---|---|
| Fine-tuning | **Nothing has been run.** Only plans exist in `finetuning/`. Model IDs, memory sizes and Kaggle limits are from memory and must be checked (protocol section 9). |
| Open-weight inspection | Done only for **one** model (Qwen2.5-VL-3B, on the `count` family): blank-image test, attention, logit lens. See `docs/OPEN_WEIGHTS_README.md`. Not done for bolt circle. |
| "How to improve the model" | We only tried worked examples in the prompt. It did **not** help (Luna 2/24 to 2/24). That is our only improvement result. |
| Time | About one day. Four people share one free Kaggle T4 each. A fine-tune plus layer probes in one day is tight. A failed or negative result is still a valid result if the rule was written first. |
| CI | Only `keepwarm.yml`. No tests or gates run on push. |
| Stale docs | 8 fixes logged, not applied (see `innodata/local/05_meeting_prep.md` section 16, if you have it). |

Do not add new task families. Do not change the success rule after seeing numbers.

---

## MUST 1. Open-weight study: why did the model fail, and can we improve it

Plan lives in `finetuning/` (one file per person). This section is the checklist. The protocol file wins if anything disagrees.

### 1a. Shared data (owner: Sanjay, before anyone trains)
- [ ] Generate TRAIN (seed 5001, 3000 items), VAL (5002, 200), T2 fresh (5003, 100) for `boltcircle` L1-4. Commands are in protocol section 2.2.
- [ ] Check `text_only` (the true quarter counts) is filled for every item. If empty, rebuild with the current generator.
- [ ] Build T4 blank copies (white 960x960 image, same question) for T1 + T2.
- [ ] Write and run the **leak check** as a script (no shared seeds, no shared `image_sha256`, exact level counts). It must pass.
- [ ] Upload as Kaggle Dataset `thirdangle-ft-v1` with each folder's `manifest.sha256`. The other three verify the hashes first.
- [ ] Do not commit images. Commit only seeds, commands and hashes.

### 1b. Before training (every person: Sanjay, Nevil, Abhijit, Johnston)
- [ ] Section 9 checks: model ID loads, disk fits, `transformers` version supports it, one chain-mode answer looks sensible, one LoRA step does not run out of memory.
- [ ] **Fill in and freeze the success rule** (protocol section 5: freeze time, then no edits).
- [ ] G0: base model score on T1, T2, T3, T4 (chain prompt).
- [ ] G1: blank-image check on the base model. If blank is close to real, the model ignores the picture.
- [ ] G2: most-common-answer baseline on T2 (the floor to beat).
- [ ] G6: repeat-ask noise floor (ask the base model twice on 50 T2 items, count how often the answer changes). 1 hour, big credibility gain.

### 1c. Train (about 1.5 to 3 hours per model on a T4, unconfirmed)
- [ ] LoRA, rank 16, LR 1e-4, 1 epoch over 3000 items, fp16 with fp32 LoRA weights, save adapter every 250 steps (protocol section 4).
- [ ] Target text is the quarter counts plus `ANSWER: N`. **No confidence number in the target** (it would erase our calibration result).
- [ ] Optional: `run_answer_only` ablation (answer with no quarter lines). Skip if short on time.

### 1d. After training
- [ ] G3: tuned model on T1, T2, T3, T4 (chain) and T1, T2 (direct).
- [ ] G4: apply the success rule and write the label: Real gain / Shortcut / No gain / Partial. No excuses after the fact.
- [ ] G5: run `thirdangle/eval/diagnose.py` on tuned output. Did the "perception failure" share go down?
- [ ] Report accuracy with 95% Wilson interval and paired McNemar p-value. n is small (100 on T2), so do not claim gaps smaller than the interval.
- [ ] Hand in the 7 files in protocol section 8 under `finetuning/results/<name>/` (no adapters, no images).

### 1e. "Which layer causes the error" (inspection)
Priority order if time runs out:
- [ ] **P1** Layer probes (7.1): fit a simple regression from each layer's hidden state to the true quarter count. Fit on VAL, report on T2. Plot error by layer, base vs tuned. Run the same probe on blank images as a control.
- [ ] **P1** Per-wrong-item record (7.5): `per_item.jsonl`, with the first layer where the count is readable.
- [ ] **P2** Weight change per layer (7.2): `||delta_W|| / ||W||` per layer and module. Cheap, no extra generation.
- [ ] **P3** Attention by quarter of the drawing (7.3). Needs eager attention.
- [ ] **P3** Logit lens (7.4). Side check only, it is unreliable in middle layers.
- [ ] **P3** Activation patching (7.6). Stretch.

### 1f. Merge (one person, at the end)
- [ ] One table: model, base T2, tuned T2, base blank, tuned blank, unseen-task change, outcome label, layer where the count first becomes readable.
- [ ] Three plots: probe error by layer (four models), weight change by layer, before/after bars.
- [ ] Answer three questions on one slide: Did tuning help every model? Is the layer band similar across model families? Did anyone learn a shortcut?
- [ ] Put the result in the README and `docs/` whether it is positive or negative. EkaYantra's honest negative result (gain on trained families, none on unseen ones) is the model to copy.

### 1g. Label the cause of each wrong answer (SUBTEXT idea, 4-6 h, High value)
Our current labels: "perception vs combination" and "round-number share". SUBTEXT re-solves the item under a list of "what if the model made mistake X" and labels the wrong answer with the first mistake that reproduces it.
- [ ] Write `thirdangle/eval/attribution.py`. For bolt circle, hypotheses: counted only visible holes, skipped one quarter, double-counted at a quarter seam, rounded to nearest 10, answered the usual range value, took ring A instead of ring B.
- [ ] Run it on existing v4 model answers (free, no new model calls).
- [ ] Add a test and a table: share of wrong answers per cause, per model. Say how many match no cause (SUBTEXT: about 20%).
- [ ] Do the same for pipe routing: took the neighbouring pipe at a crossing, stopped at a bend, etc.

### 1h. Other ways to improve a model that we can at least write up
- [ ] Export certified items as a **training pack**: SFT (step text above), DPO pairs (certified answer vs a wrong one from our own failures), a reward that scores answer plus quarter counts. Extend `harbor_export.py` or `teach.py`. (Knotwork built the same idea but shows no before/after.) 6-8 h. SHOULD, not MUST.
- [ ] State clearly in all docs which ideas we **tested** (worked examples: failed; hand the correct reading: works, 0 to 81%, 25 to 100%; fine-tune: result of 1d) and which are only **ideas** (crop and count, train on "one fact changed" pairs, train to say "can't tell").

---

## MUST 2. Demo

Existing: Demo Lab on `demo/` (`scripts/demo_lab.sh`), live site https://thirdangle-study.vercel.app, script in `docs/FINALE.md`.

- [ ] Open the live link 10 minutes early, wait for "Factory online".
- [ ] Download a local copy of the video. Record a 60-second screen capture of the live Factory flow (the old video was made before that tab existed).
- [ ] Docker fallback works with no network: `docker build -t thirdangle . && docker run --rm thirdangle`. Test it once on the laptop that will be on stage.
- [ ] Run Demo Lab end to end once. Live "Ask" was **never tested** (no `ANTHROPIC_API_KEY` at the time). Test with a key in a local `.env`, or hide the button for the demo. The "Think-first" browser check was also not done.
- [ ] Add one new demo beat: the **fine-tune result** (1f) and the **layer plot**, with a plain-words line: "here is where inside the model the count is lost".
- [ ] Add one demo beat for **cause labels** (1g): click a wrong answer, see "why it failed".
- [ ] Ask Hack2Skill: slot length, Q&A length, jury, screen size, wifi.
- [ ] Rehearse the 6-minute version twice with a timer. Prepare the 3-minute cut.
- [ ] Do a clean-clone test: a fresh clone runs the demo with the README commands only.

## MUST 3. Presentation

Existing: `submission/ThirdAngle_jury_deck.pptx` (13 slides, built 19 Dec), `ThirdAngle_deck.pptx`, `DECK.md`, `VIDEO_SCRIPT.md`.

- [ ] Add a slide: **"Why it failed, and what we did about it"** with the layer plot, the cause-label table, and the fine-tune outcome label. Lead with the honest result.
- [ ] Add a slide or panel: **judging criterion next to proof** (see SHOULD 4). Dum Aloo has this table, it is cheap and judges like it.
- [ ] Add one honest slide of open problems (what we did not do): no human check on v4, no CI yet, fine-tune is small and short.
- [ ] Verify the two unverified references in the jury deck before showing them: **CAD Bench V3 73%** and **PIA (Tan et al. 2024)**. If you cannot confirm them, cut them.
- [ ] Update `submission/PORTAL.md` and `YOUTUBE.md` numbers if the headline changes.
- [ ] Prepare answers for: "why not charts?", "does fine-tuning fix it?", "is the fine-tune a shortcut?" (blank-image test), "why trust the answers?" (two independent derivations plus gates).
- [ ] Export the deck to PDF and keep a USB copy. Commit it only after asking.

---

## SHOULD 4. Proof and trust (cheap, changes how judges see us)

Numbers in brackets point to the 35-item list in `research_notes/competitor_analysis/17-...md`.

- [ ] **Judging rule next to proof table** in README and deck (#29, 1 h).
- [ ] **CI**: add `.github/workflows/ci.yml` to run `pytest` and `python -m thirdangle.gates data/demo` on every push (#27, 2 h). Today only `keepwarm.yml` exists.
- [ ] **Fix stale doc lines** (8 logged). Highest priority:
  - "byte-identical on this machine and in Docker" should read "byte-identical in Docker, pixel-identical elsewhere".
  - "check every certificate": section and assembly have no family-specific third check.
  - scale "re-measured from extension lines": it is recomputed from generator coordinates.
  - Report error-bar sentence ("Opus 4-8 items") is wrong for v4 (40 each).
  - Human-quiz claim ("same certified items") is only true for v2.
- [ ] **Tests for our own scorer** (#19, 2 h): `75`, `75.0`, `about 75`, `75 or 76`, `~75`, hedged replies, two answers, missing answer, scale slip (7.5 vs 75), thousands separator. File: `thirdangle/eval/score.py` and `run.py` `parse()`. Add `tests/test_score_edge_cases.py`.
- [ ] **Break-the-generator tests** (#17, 3-4 h): drop one hole from a bolt-circle drawing and prove the pixel recount gate fails; swap two pipe segments and prove the routing check fails; shift an extension line and prove scale fails. Today we only damage finished files (15/15 caught).
- [ ] **Bigger fault injection** (#18, 3 h): at least 6 fault types, 100 cases each, report "caught by the right gate". We have 3 kinds x 5.
- [ ] **Open-problems register** (`BLOCKERS.md`, #31, 1 h). Say our weak spots before the judges do.
- [ ] **Rejected-task funnel page** (#30, 2 h): how many items each gate rejected and why.
- [ ] **One-script evidence folder** (#28, 3 h): `scripts/collect_evidence.sh` saves test logs, gate results, timings, fault catches to `docs/evidence/`.
- [ ] Add "most-common-answer baseline" beside every score (#9, 1 h). We balance answers but do not show the baseline number.
- [ ] Untrack `webstudy/.vercel/` and `supabase/.temp/` if still tracked.

## SHOULD 5. New test types that answer "is it really looking?"

All for bolt circle first, then one more family if time allows. No new families.

- [ ] **"Change one fact" twins** (#3, 4 h): redraw with the same count but rotated or a different hole size (answer must stay), and add or remove one hole (answer must change). Report: kept answer / followed the change / repeated old answer. Same idea in EkaYantra, PipeForge, Dum Aloo.
- [ ] **"Cannot tell" items** (#4, 4 h): hide part of the circle or the key evidence. Correct answer is "cannot determine". Score confident answers separately. SUBTEXT and Needlepoint found cheap models invent a number (Needlepoint: 65%).
- [ ] **Harmless-extra twin** (#5, 2 h): add irrelevant holes or dimensions. The answer must not change.
- [ ] **Same-colour test for pipe routing** (#7, 2 h): same geometry with unique vs identical line colours. Knotwork found accuracy fell from 59% to 3%.
- [ ] **Perception vs thinking table per family** (we have the data from chain grading): 2x2 of right both / misread / right only with image / wrong both.
- [ ] **pass@k vs pass^k** on bolt circle for 1-2 models at temperature above 0 (#10, 3 h).

## SHOULD 6. Independent proof from the pixels

- [ ] **Second, independent counter for bolt circle** (#16, 6-8 h): count holes from the image with a different method (connected components or a Hough circle search) and keep the generator out of it. Today the recount shares our render.
- [ ] **Independent tracer for pipe routing** from pixels (#16). Needlepoint did this for wires.
- [ ] **Decision-margin gate** (#21): reject bolt-circle items where hole spacing is below what a person or tool can detect.
- [ ] **OCR read-back** of dimension labels and scale numbers (#22, 2 h). `tesseract` is already installed here.
- [ ] **Stray-ink check** (#20, 4 h): every drawn mark belongs to a declared object.

## SHOULD 7. Real human check (#25, 3 h plus people)

- [ ] 30 bolt-circle, pipe-routing, scale items, blind, 5 items each for about 10 people. Answers "vision or patience?" (our #1 weak spot, no human baseline on v4).
- [ ] Report number, tool used and any item people found unclear. Needlepoint found a real defect from 30 items.

---

## LATER (after the finale)

- [ ] Dataset recipe JSON that rebuilds the frozen v4 set byte for byte (#33).
- [ ] Partial credit for multi-part answers (#24).
- [ ] Colour-blind and text-size checks (#23), recolour/regeometry robustness triples (#6).
- [ ] Cost per 1M items and CPU speed table (#15).
- [ ] `DATA_CARD.md`, `llms.txt` (#32).
- [ ] Larger open model for the "does the failure change with scale" test (first re-run the blank-image test, see `docs/OPEN_WEIGHTS_README.md`).
- [ ] More items for the headline cell (bolt circle) to tighten the interval.

## Not worth doing now
- More families.
- Bigger models over bitsandbytes/AWQ (we already lost time to dependency problems, see `docs/OPEN_WEIGHTS_README.md`).
- Re-ranking all 15 teams. Not needed for the finale.

---

## Suggested order for the one day left

| When | Do |
|---|---|
| Now (morning) | Sanjay: shared data + leak check + upload. Everyone else: section 9 checks, freeze the success rule, G0/G1/G2. Someone else: CI, stale docs, scorer tests (1h each). |
| Midday | Start training on all four T4s. While it runs: cause labels (1g), "cannot tell" and "one fact changed" items, judging-rule table. |
| Afternoon | Evaluate, label outcome, run layer probes (P1) and weight change (P2). |
| Evening | Merge table and plots, add the two slides, rehearse the demo twice, test Docker fallback. |
| Before sleep | Download video copy, export PDF, ask before any commit or push. |

If training fails or is too slow: report the baseline, blank-image and noise-floor numbers, the layer probes on the **base** model only, and the cause labels. That is still a real result.

## Rules
- Work on a branch, not `main`. Ask before every commit and every push.
- Never paste API keys or Hugging Face / Kaggle tokens into the repo or public notebooks.
- Never train on, tune on, or peek at T1 to T4.
