# Third Angle: TODO

Updated 19 Dec 2026, 20:30 IST. Finale is 20 Dec per `docs/FINALE.md` (confirm the real time with Hack2Skill).
We keep the 15 task types we have. **No new tasks, no new test items, no new families.**
Do not change the success rule after seeing numbers (it is frozen: `finetuning/success_rule.sha256`, checked by a test).

Tags: **[LAPTOP]** can be done on this laptop. **[KAGGLE]** needs a GPU (free Kaggle T4). **[KEY]** needs an `ANTHROPIC_API_KEY` in a local `.env`. **[DOCKER]** needs the Docker service started.
`[ ]` = not done, `[x]` = done.

## This laptop

16 CPU threads, 22 GB RAM, 700 GB free disk. **No NVIDIA GPU**, so no training here. Docker is installed but its service is not running. No `ANTHROPIC_API_KEY`.

---

## 1. Study the model (the main work)

Plan lives in `finetuning/` (one file per person). `finetuning/00_SHARED_PROTOCOL.md` wins if anything disagrees.

### 1a. Check the model really looks at the picture
- [ ] Blank-image test on the base model (white 960x960 picture, same question). **[KAGGLE]** (a small model on CPU is possible but slow)
- [ ] Repeat-ask test: same item twice, 50 items. **[KAGGLE]**
- [x] Most-common-answer baseline: now shown beside every score (`baseline_acc` in `score.summarize`, the report tables and the README results table).

### 1b. Fine-tune small open models on bolt circle
- [x] Shared data built: TRAIN 3000, VAL 200, T2 100, T4 blank 140 (`python scripts/build_ft_data.py`), leak check passed and scripted (`--check`, tested in `tests/test_ft_leak_check.py`), manifest hashes recorded in protocol section 2.2. Images stay out of git (`data/ft/` is ignored).
- [ ] Upload `data/ft/` as the Kaggle Dataset `thirdangle-ft-v1`; the other three verify the hashes first. **[LAPTOP]** then everyone
- [x] Success rule written and frozen (19 Dec 2026, 20:15 IST). Team can veto before training starts.
- [ ] Section 9 checks, G0 to G2, G6, LoRA training, G3 to G5, hand in result files. **[KAGGLE]**

### 1c. Find which layer inside the model loses the count
- [ ] Layer probes, weight change per layer, plots. **[KAGGLE]** / **[LAPTOP]** for plots once results exist

### 1d. Label why each answer is wrong
- [x] `thirdangle/eval/attribution.py` (+ `tests/test_attribution.py`), run on the v4 answers: `docs/evidence/cause_labels_v4.md`. Bolt circle and pipe routing only; 30-38% of bolt-circle wrong answers match no cause.

### 1e. Write up
- [ ] One result table (model, base score, tuned score, blank score, outcome label, layer) once training has run.
- [ ] State which ideas were **tested** (worked examples: failed; hand the correct reading: works; fine-tune: pending) and which are only **ideas**.

---

## 2. Make our proof stronger

- [x] CI: `.github/workflows/ci.yml` runs `pytest` and `python -m thirdangle.gates data/v4 --strict` on every push. (Not yet seen running on GitHub.)
- [x] Doc fixes: byte-identical wording (Docker vs elsewhere), "check every certificate", scale "re-measured" wording, report error-bar sentence (now computed from the data), human-quiz claim (v2 only). The other 3 of the "8 logged" were in a local file we do not have; **[ ]** re-check `innodata/local/05_meeting_prep.md` section 16 if you have it.
- [x] Scorer edge-case tests (`tests/test_score_edge_cases.py`); `parse()` no longer reads "75 or 76" as 75, "7.5" as 7 or "1,200" as 1 (checked against all 1,735 recorded int answers: no score changed).
- [x] Break-the-generator tests (`tests/test_break_generator.py`) and fault injection widened from 3 to 9 kinds, each caught by the gate meant for it: 594/594 on v4 (66 per kind).
- [x] Stray-ink gate (G3b) for bolt-circle pictures.
- [x] One-script evidence folder: `scripts/collect_evidence.sh` -> `docs/evidence/`.
- [x] Judging rule next to proof table (README and deck slide 10).
- [ ] **Known gap**: a bolt-circle picture with one hole erased and its hash edited to match is not caught (the hole recount shares our render). An independent pixel counter would close it; dropped for now.
- [ ] Frozen v3/v4/v4m rebuilds were not run in Docker today; byte-identical is only proven there (6 Dec).

---

## 3. Numbers in the repo

- [x] Re-ran tests (257) and gates: v2 172/172, v3 48/48, v4 200/200, v4m 60/60, v5 200/200; faults 594/594 (v4, 9 kinds), 45/45 per set; fresh demo set 120/120.
- [x] Updated README, TECHNICAL, FINALE, PORTAL, YOUTUBE (current figures plus a note on what the recording shows), DECK, plan.md, web study text, all three decks.
- [x] Fixed the frozen-set gates: stored v3/v4 certificates lack fields added to the generators later (`quadrant_counts`, `measured_ratio`); with the old comparison 80 of the 200 v4 items failed `check_item` on current code. `certificate_matches` now allows exactly those two late fields.
- [x] Spend recomputed by `scripts/cost_summary.py`: $25.40 and 1,188 uncached calls (the old "1,746 calls" did not reproduce). Count-diagnosis runs add $8.23.
- [ ] Left as written (dated records of earlier runs): `submission/COMPLIANCE.md`, `VIDEO_SCRIPT*.md`.
- [ ] After the fine-tune result arrives, add it to the same places.

---

## 4. Demo

- [x] Live site and quiz answer 200; the factory API wakes in about 20 s and reports 15 families.
- [x] Demo Lab starts and serves its page and options locally.
- [x] Two new beats written into `docs/FINALE.md` (cause labels; fine-tune result + layer plot, to fill on the day). Jury answers added to its Q&A table.
- [ ] Docker fallback test: start the Docker service first. **[DOCKER]**
- [ ] "Ask" button with a real model: needs a key in a local `.env`; without one the button stays disabled with a hint. **[KEY]**
- [ ] Record a 60-second screen capture of the live Factory flow; download a local copy of the video.
- [ ] Fill the fine-tune beat with the real result, or say it did not finish.

---

## 5. Slides

`submission/ThirdAngle_jury_deck.pptx` is now 16 slides (PDF exported).

- [x] Slide 9 "Why it failed", slide 10 judging rule with proof, slide 14 open problems.
- [x] References: **PIA verified** (Tan et al. 2024, arXiv:2410.16983; its real name is Position-Invariant Accuracy). **CAD Bench V3 73% cut**: not found; the paper (arXiv:2611.02659) reports 61.03% overall and 84.66% on drawing-to-CAD. BenchCAD 95.9% (GPT-6 Astra) is still unverified.
- [x] `PORTAL.md` and `YOUTUBE.md` numbers updated; PDFs exported for the jury deck and the 17-slide deck.
- [ ] Fill slide 9 with the layer plot and the fine-tune outcome label once results exist.
- [ ] Verify BenchCAD 95.9% or cut it.
- [ ] Keep a USB copy of the PDF.

---

## Rules
- Work on a branch, not `main`, unless told otherwise. Ask before every commit and every push.
- Never paste API keys or Hugging Face / Kaggle tokens into the repo or public notebooks.
- Never train on, tune on, or peek at the test sets.
