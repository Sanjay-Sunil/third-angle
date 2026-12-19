# Fine-tune + layer study: hand-out for Sanjay (Qwen3.5-4B)

**How to use this file:** open it in Claude Code (or any coding agent) in a clone of the
`third-angle` repo and say: *"Read this file fully and do everything in it. Ask me before guessing."*
Everything you need is in this one file. You do not need the other three.

---

## 0. Instructions for the AI agent reading this

You are helping **Sanjay** fine-tune **Qwen3.5-4B** and inspect its layers. Follow this file as written.

**Ask the human, do not guess.** Stop and ask Sanjay (one short question at a time, with your
suggested answer) when:
- a value is missing in this file (for example a Kaggle login problem). There is no fixed deadline and the success rule is already frozen (section 5), so do not ask about those;
- a model ID, package, API name or Kaggle limit does not match what you see (this file was written
  from model cards and memory, nothing in it has been run);
- a check in section 9 fails, or a result looks too good or too bad (for example accuracy jumps
  20+ points, loss is NaN, blank-image accuracy is high);
- you would change anything in the **frozen** parts: seeds, test sets, target format, prompts,
  success rule, training settings. If a change is forced (memory), change only that one setting,
  say so, and record it in `notes.md`.

**Work order:** (1) read all of this file, (2) tell Sanjay the plan and your open questions,
(3) section 9 checks, (4) data step (section 2; the data is built and uploaded to Kaggle (link and hashes in section 2.2); everyone else attaches it and verifies the hashes),
(5) baseline G0-G2 and G6, (6) train, (7) G3-G5, (8) layer work in section 7, (9) hand-in files
(section 8). There is no fixed deadline: respect the priority order in section 10 (P0 first) and report whatever is finished.

**Where code runs:** training needs a GPU. If you cannot run Kaggle yourself, write a ready-to-run
Kaggle notebook or script, say exactly what Sanjay must click and paste, and wait for the outputs
before going on. Never invent results. Mark anything not run as "not run".

**Safety:** never print, paste or commit API keys, Hugging Face or Kaggle tokens. Never commit
images or adapters (small files only). Work on a branch, never on `main`. Ask Sanjay before every
`git commit` and every `git push`. Do not force-push.

**Hand-in folder:** `finetuning/results/sanjay_qwen3.5-4b/` (files listed in section 8).

### Who is doing what (same data and rules for all four)

| Person | Model |
|---|---|
| Nevil | Qwen2.5-VL-3B |
| Sanjay | Qwen3.5-4B |
| Abhijit | SmolVLM2-2.2B |
| Johnston | Gemma3-4B |

If any statement below disagrees with itself, the **shared protocol parts (sections 1-11) win over
the "Your model" part**, except for model-specific facts.

---

# PART A. SHARED PROTOCOL (the same text is in all four hand-outs)

## 1. The claim we want to be able to make

> Our task factory can produce unlimited certified, cause-labelled training data. Fine-tuning an
> open model on it (a) raises bolt-circle accuracy on **new seeds**, (b) is **not** just the model
> learning the answer range (the blank-image test proves it), and (c) we can **point to the layers**
> where the count is read correctly, where it is lost, and which layers training changed.

Why bolt circle: `docs/EXPLAINABILITY.md` shows 92-97 % of wrong answers (Haiku, Sonnet, Opus) are
a **perception failure** (the model miscounts a quadrant), not a reasoning failure. Giving the
correct quadrant counts as text lifts every tier to ~100 %. So "teach it to count the quarters"
is a targeted fix, and the result is measurable with `thirdangle/eval/diagnose.py`.

An honest negative result is still a good result (EkaYantra's LoRA helped trained families and
hurt unseen ones, and they got credit for reporting it). Do not tune the rule after seeing numbers.

---

## 2. Frozen data (everyone uses the same files)

### 2.1 Seeds

The generator is deterministic from one **master seed** (`thirdangle/generate.py`:
`item_seed(master, family, level, idx)`). The frozen v4 set used master seed **5150**
(recovered from `data/v4/items.jsonl`: boltcircle L1 idx 0 has seed 855098290).

| Set | Master seed | Family | Levels | Per level | Items | Use |
|---|---|---|---|---|---|---|
| **TRAIN** | 5001 | boltcircle | 1-4 | 750 | **3000** | training only |
| **VAL** | 5002 | boltcircle | 1-4 | 50 | **200** | choose checkpoint, fit layer probes. Never reported as a result |
| **T1 frozen** | 5150 (already in repo) | boltcircle | 1-4 | 10 | **40** | `data/v4_chains` boltcircle rows (same images as v4, with `text_only`) |
| **T2 fresh** | 5003 | boltcircle | 1-4 | 25 | **100** | new seeds the model never saw |
| **T3 unseen task** | 5150 (already in repo) | scale | 1-4 | 10 | **40** | `data/v4_chains` scale rows: a family we never train on |
| **T4 blank** | n/a | boltcircle | n/a | n/a | **140** | blank-white copy of every T1 + T2 item (see 2.3) |

Level meaning for boltcircle: L1 = 61-89 holes, L2 = middle of three close rings, L3 = spur gear
81-140 teeth, L4 = 72-120 holes with 3-8 left out.

### 2.2 Build once, share once (do NOT regenerate separately)

Pixel output is only guaranteed identical in Docker, "pixel-identical elsewhere" (our own caveat).
So **one person builds the data and publishes it as a Kaggle Dataset; the other three attach it.**
Owner of this step: **Nevil**. The data is built and already uploaded to Kaggle (see the records below). Deadline: before anyone trains.

```bash
# in the third-angle repo, venv with the project installed (needs opencv: pip install opencv-python-headless)
python -m thirdangle generate --out data/ft/train --seed 5001 --per-level 750 --families boltcircle --levels 1,2,3,4
python -m thirdangle generate --out data/ft/val   --seed 5002 --per-level 50  --families boltcircle --levels 1,2,3,4
python -m thirdangle generate --out data/ft/t2    --seed 5003 --per-level 25  --families boltcircle --levels 1,2,3,4
# T1 and T3 already exist: data/v4_chains  (filter family=boltcircle for T1, family=scale for T3)
```

Then:
1. Every new set needs `text_only` (the correct quadrant counts). `data/v4` did not have it, which is
   why `scripts/patch_text_only.py` exists. Check that `text_only` is non-empty for all TRAIN, VAL and
   T2 items. If it is empty, rebuild with the current generator (the field was added later) before going on.
2. Run the **leak check** (2.4). It must pass.
3. Build T4 (2.3).
4. Upload `data/ft/` and the `data/v4_chains/` rows used for T1/T3 as the Kaggle Dataset
   **`thirdangle-ft-v1`**. Include each folder's `manifest.sha256`.
5. Everyone, after attaching it, verifies the manifest hashes before doing anything else. Different
   hashes on two machines means we are not testing on the same data.

Do not commit images to git (about 35 KB each, 3000+ files). Commit the seeds, commands and manifest hashes only.

**Build record (19 Dec 2026, Linux laptop, not Docker, `python scripts/build_ft_data.py`).** Leak check passed: no shared
seeds, no shared images, level counts exact, `text_only` filled for every item. SHA-256 of each `manifest.sha256`:

| Set | Items | SHA-256 of its `manifest.sha256` |
|---|---|---|
| `data/ft/train` | 3000 | `803882c2bca95025e30a3ee8bf48cdd5e35c1459556377765bd915045a6920ef` |
| `data/ft/val` | 200 | `1abbde447d08c47219eb917bec774ba7ae033b1d7d1d52f09dfc192d6fbea6dd` |
| `data/ft/t2` | 100 | `47482ddd7c9a17ea0ed89f79b1cdfb73e933e6f51856da8391d5d05c1be304d5` |
| `data/ft/t4_blank` | 140 | `383df5daf0ba48c2d4e75701d26d4f59f9034c9b0a0a49074581a5a799242149` |

Another machine may draw slightly different pixels (see above), so its hashes will differ. The Kaggle Dataset
built from these folders is the single source of truth: everyone checks the hashes inside that Dataset.
Re-run the leak check any time with `python scripts/build_ft_data.py --check`.

**Uploaded to Kaggle (19 Dec 2026, by Nevil): `https://www.kaggle.com/datasets/anonymousguy011/thirdangle-ft-v1`** (slug `anonymousguy011/thirdangle-ft-v1`,
**public**, anyone can use it. Do not ask Nevil for access and do not use his account). Folders: `train`, `val`, `t1`, `t2`, `t3`, `t4_blank`,
each with `images/`, `items.jsonl`, `manifest.sha256`. In a Kaggle notebook it is mounted at `/kaggle/input/thirdangle-ft-v1/`.
SHA-256 of each `manifest.sha256` as downloaded back from Kaggle (matches the local build for all six):

| Set | Items | SHA-256 of its `manifest.sha256` |
|---|---|---|
| `train` | 3000 | `803882c2bca95025e30a3ee8bf48cdd5e35c1459556377765bd915045a6920ef` |
| `val` | 200 | `1abbde447d08c47219eb917bec774ba7ae033b1d7d1d52f09dfc192d6fbea6dd` |
| `t1` | 40 | `03c9c5535d61238268a3e36fd4332ee5e400e530117751ec7938f39f39688cf1` |
| `t2` | 100 | `47482ddd7c9a17ea0ed89f79b1cdfb73e933e6f51856da8391d5d05c1be304d5` |
| `t3` | 40 | `0a7aef4bf7f3dd1e847611f349c9debde3d6ec179f55a753a69b12bb6c902846` |
| `t4_blank` | 140 | `383df5daf0ba48c2d4e75701d26d4f59f9034c9b0a0a49074581a5a799242149` |

**Use your OWN Kaggle account, never Nevil's.** Sign in to Kaggle with your own login, open the link above, click *New Notebook* (or *Add Input* in an existing notebook), and the dataset is mounted for you. No sharing or permission from Nevil is needed. Your first step is to attach this dataset and check these six hashes with `sha256sum <folder>/manifest.sha256`, then check each image against its manifest line.

### 2.3 Blank-image test set (T4)

For each T1 and T2 item: same question and same id, but the image is a plain white image of the
same size (960 x 960, `Image.new("RGB", size, "white")`). Save as `data/ft/t4_blank/` with the same
`items.jsonl` fields. The existing `mode="blank"` in `thirdangle/eval/run.py` does the same idea.

### 2.4 Leak check (must pass, script it, don't eyeball)

- No seed in TRAIN or VAL equals any seed in T1, T2, T3. (Seeds are reduced mod 2^31, so collisions
  are possible but unlikely. Check anyway.)
- No `image_sha256` in TRAIN or VAL appears in T1, T2 or T3.
- Level counts are exactly as in the table above.

If the check fails: change that set's master seed (5001 -> 5011, etc.), rebuild, update this file.

### 2.5 Image resolution

The drawings are 960 x 960. Every model resizes them differently, and that changes how fine a hole
the model can see. Rules:
- Use **the same resolution setting for base and tuned** within one model.
- Different models may differ. Write the setting in your `notes.md` (for example `max_pixels`, tile
  splitting, resize size) and in `scores.json`. This is also a finding: "model X cannot see the holes at its fixed resolution".

---

## 3. Prompts and training target (identical for everyone)

### 3.1 Prompt (used for training AND for the main evaluation)

`item.question` + `DECOMPOSE_PROMPTS["boltcircle"]` + `FORMAT`, all taken from
`thirdangle/eval/run.py`. That is "chain mode": count one quarter at a time, then add.

A second evaluation prompt, **direct mode**: `item.question` + `DIRECT`. It checks whether the
skill survives when we do not ask for the chain. Report both. Direct mode is a secondary result.

### 3.2 Training target (what the model learns to write)

Built from the item's `text_only` quadrant counts, in exactly the labels the grader parses
(`BOLTCIRCLE_CHAIN` in `thirdangle/eval/diagnose.py`):

```
QUADRANT 1 (3 o'clock to 6 o'clock): 22
QUADRANT 2 (6 o'clock to 9 o'clock): 22
QUADRANT 3 (9 o'clock to 12 o'clock): 22
QUADRANT 4 (12 o'clock to 3 o'clock): 21
ANSWER: 87
```

- The final line must be `ANSWER: <int>`. The repo parser (`parse()` in `thirdangle/eval/run.py`)
  uses the **last** `ANSWER:` line.
- **Do not train on a confidence number.** The team's calibration result (130/297 wrong answers at
  80 %+ confidence) is an asset. Training a fixed `CONFIDENCE: 100` would erase it. If the evaluation prompt
  asks for confidence, ignore the model's number for the accuracy score.
- The loss is computed on the **target tokens only**, not on the prompt or image tokens.

### 3.3 Optional ablation (do it if time allows)

Second run with the same data but the target is only `ANSWER: 87` (no quadrant lines).
If chain beats answer-only, that supports "teach the intermediate step". Name the runs
`run_chain` (mandatory) and `run_answer_only` (optional).

---

## 4. Training settings (same unless the GPU forces a change)

Starting point taken from EkaYantra's `kaggle/teach_a_model.py` (SmolVLM-500M, LoRA, 95 minutes on a free T4).

| Setting | Value |
|---|---|
| Method | LoRA on the **language model** linear layers (q, k, v, o, gate, up, down). Vision tower frozen |
| Rank / alpha / dropout | 16 / 32 / 0.05 |
| Learning rate | 1e-4, cosine, 20 warmup steps |
| Epochs | 1 over the 3000 TRAIN items (2 only if the validation score is still climbing) |
| Effective batch | 16 (e.g. batch 2 x accumulation 8) |
| Precision | T4 has **no bf16**: use fp16 compute and **keep LoRA weights in fp32** |
| Memory | gradient checkpointing on. 4-bit base weights (QLoRA) only if it does not fit |
| Random seed | 42 |
| Checkpoint | save the adapter after every 250 steps (Kaggle sessions end) |

If a setting must change to fit memory, change only that, and write it in `notes.md`.

---

## 5. Success rule (written BEFORE training, edit only until the freeze time)

> **FROZEN: 19 Dec 2026, 20:15 IST.** Written down before any model was trained or scored. Do not edit the rule
> below. `tests/test_success_rule_frozen.py` fails if it changes; a change needs a reason in `notes.md` and a new hash
> in `finetuning/success_rule.sha256`. (Frozen from this laptop session; the team can veto it before training starts.)

The run counts as a **real gain** only if ALL of these hold, on **T2 fresh, chain prompt**:

1. **S1, accuracy:** exact-match accuracy rises by at least **15 percentage points** over the base
   model, and a paired test (McNemar) gives p < 0.05.
2. **S2, not a shortcut:** accuracy on **T4 blank** (the same items with no picture) rises by less than **5 points**.
3. **S3, it is seeing:** the share of wrong answers that are **perception failures**
   (a quadrant count is wrong) goes **down**, measured with `diagnose.py`.
4. **S4, no hidden harm:** on T3 (unseen task, `scale`) we simply **report** the change. It is not a
   pass/fail condition, but a drop of more than 5 points is written up as harm.
5. **S5, consistent:** the T1 frozen set moves in the same direction as T2.

Outcome labels (use these words in the report):
- **Real gain:** S1 + S2 + S3 hold.
- **Shortcut:** S1 holds but S2 fails (blank accuracy also rose).
- **No gain:** S1 fails.
- **Partial:** S1 holds, S3 unclear.

Statistics: report accuracy with a 95 % Wilson interval (the repo already uses it) and the paired
McNemar p-value. n is small (100 on T2); do not claim differences smaller than the interval.

---

## 6. "Make sure the gain is real": the exact steps (every person)

| Step | When | What | Why |
|---|---|---|---|
| G0 | before training | Evaluate the **base** model on T1, T2, T3 (chain prompt) and T4 blank | the baseline for all comparisons |
| G1 | before training | **Blank-image check**: if base accuracy on T4 is close to T2, the model ignores the picture | if it ignores the image, training may only teach the answer range 61-140 |
| G2 | before training | Record the **most-common-answer baseline** (always answering the mode of TRAIN answers) on T2 | the floor we must beat |
| G3 | after training | Evaluate the **tuned** model on T1, T2, T3, T4 (chain prompt) and T1, T2 (direct prompt) | the result |
| G4 | after training | Apply the success rule (section 5) and write the outcome label | no after-the-fact excuses |
| G5 | after training | Run `diagnose.py` on the tuned model's chain output: perception vs combination vs unparsed | does the failure share move |
| G6 | after training | **Repeat-ask noise floor:** run the base model twice on 50 T2 items at the same settings and count how often the answer changes | tells us how big a change must be to matter |
| G7 | optional | Answer-only ablation (3.3) | chain vs answer-only |

Score every reply with the repo's existing `parse()` and write one row per item (section 8).

---

## 7. "Find which layer causes the error": the exact steps (every person)

Run everything on **both the base and the tuned model** (same code, adapter on/off).

### 7.1 Layer probes (the main method)

Question: at which layer can the true quadrant count be **read out** of the model's inner state?

1. Take the teacher-forced text for an item: prompt (with image) + the **true** chain text from `text_only`.
   Teacher forcing keeps earlier quadrants correct, so each quadrant is tested on its own.
2. Read `hidden_states` at each layer (`output_hidden_states=True`) at these positions:
   - **P1:** the colon token just before the value of QUADRANT 1 (the model must already hold the count here),
   - **P2, P3, P4:** the same for quadrants 2, 3, 4,
   - **PT:** the colon token before the final `ANSWER:` value (the total).
3. For each layer and position, fit a simple **ridge regression** (or a linear classifier over count bins)
   from the hidden state to the true count. Fit on **VAL** (200 items). Report on **T2** (100 items), never on data used for the fit.
4. Record per layer: mean absolute error (MAE) and the share of items within +/- 1 of the true count.
5. Plot MAE against layer number, for base and tuned, one line per position.

How to read it:
- Count readable in some middle layer **but the final output is wrong** -> the model saw it and lost it later (a **use / read-out failure**).
- Count **never** readable at any layer -> the model never saw it correctly (an **encoding / perception failure**).
- After tuning, which layers move from "unreadable" to "readable"? That is where training helped.
- Control: also run the probe on **T4 blank** items. A probe that still "reads" the count from a blank image is learning the answer prior, not the picture. Report the gap.

### 7.2 Weight change per layer ("weight assessment")

For every LoRA module, `delta_W = (alpha / r) * B @ A`. Report, per layer and per module type
(q, k, v, o, gate, up, down): the relative size `||delta_W||_F / ||W||_F`. Plot it by layer.
It shows which layers training changed most, and can be lined up with the probe plot from 7.1.

### 7.3 Attention maps (where it looks)

Needs `attn_implementation="eager"` (fused kernels hide the weights). Reuse the idea of
`scripts/qwen_attention_case_study.py`: average attention from the answer tokens back onto the image
patches and overlay it. For bolt circle, bucket the attention by **quadrant of the drawing**
(the drawing is a circle about the centre, 3 o'clock to 6 o'clock = lower-right, and so on).
Question: after tuning, does the model look at the quadrant it is counting?
Some architectures have fewer attention layers (see your personal file). Say which layers you could use.

### 7.4 Logit lens (optional, with a warning)

`scripts/qwen_logit_lens.py` shows what each layer would output if generation stopped there. The repo's own
README says it is unreliable in the middle layers for models not trained for it. Use it as a side check,
not as the evidence.

### 7.5 Per-wrong-task record ("inspect each wrong task")

For every wrong T2 item, store one JSON line in `per_item.jsonl`:

```json
{"id":"boltcircle-L3-0007","level":3,"gold_total":112,"gold_q":[28,28,28,28],
 "pred_total":104,"pred_q":[28,24,28,24],"wrong_quadrants":[2,4],
 "base_correct":false,"tuned_correct":true,
 "first_layer_probe_right":{"P1":14,"P2":17,"P3":14,"P4":19,"PT":22},
 "blank_pred_total":96,"attn_quadrant_share":[0.31,0.18,0.30,0.21]}
```

`first_layer_probe_right` = the first layer where the probe is within +/- 1 of the true count
for that item (or null). This is the "which layer, which task" table.

### 7.6 Stretch goal (only if everything above is done)

**Activation patching:** copy one layer's hidden state from a correct run into a wrong run of the same
model and see if the answer flips. This tests cause directly, not just correlation. Skip if short on time.

---

## 8. What each person hands in (same file names so we can merge)

Put under `finetuning/results/<name>/` in the repo (small files only, **no adapters, no images**):

| File | Content |
|---|---|
| `scores.json` | accuracy + 95 % Wilson CI for base and tuned on T1, T2, T3, T4, chain and direct prompts; most-common baseline; noise floor; McNemar p; outcome label; the settings used (resolution, precision, LoRA, seed, number of steps) |
| `per_item.jsonl` | one line per item (all T1/T2/T3/T4 items) with gold, base answer, tuned answer, quadrant values; wrong T2 items carry the full record from 7.5 |
| `diagnose.json` | perception / combination / unparsed shares, base and tuned |
| `probes.json` | MAE and within-1 per layer, per position, base and tuned, plus the blank-image control |
| `weight_delta.json` | relative change per layer and module |
| `attention/` | overlay PNGs for up to 10 wrong T2 items, base vs tuned |
| `notes.md` | 5-10 lines: what surprised you, what broke, what you would do next |

The adapter itself stays in your Kaggle output (and optionally a private Hugging Face repo). Do not commit it.

The **merge** (one person, at the end) builds one table and three plots:

| Model | Base T2 | Tuned T2 | Base blank | Tuned blank | Unseen T3 change | Outcome | Layer where count first becomes readable (base -> tuned) |
|---|---|---|---|---|---|---|---|

Plots: probe MAE by layer (four models); weight change by layer (four models); before/after accuracy bars.
Three questions for one slide: did tuning help every model? Is the layer band similar across model families? Did anyone learn a shortcut?

---

## 9. Check before spending GPU hours (10 minutes each)

- The exact Hugging Face model ID loads, and the file size matches your Kaggle disk.
- Kaggle's current GPU limits (hours per week, session length, GPU memory). These are not written here on purpose: they change.
- Your `transformers` version supports the model (the newest models need a recent version).
- One image + one prompt generates a sensible answer in **chain mode** (before any training).
- LoRA wraps the model and does one training step without running out of memory.
- Eager attention returns attention weights (if you plan to do 7.3).

If any check fails, tell the team early and use the fallback written in your personal file.

---

## 10. Priority order (time is short)

The earlier notes put the finale at **20 Dec**. **No fixed deadline has been set.** Work in the priority order below and report whatever is finished.

| Priority | Work | If we run out of time |
|---|---|---|
| **P0** | G0 + G1 + G2 (baseline + blank check) -> train -> G3 + G4 (result and outcome label) | this is the minimum result |
| **P1** | 7.1 layer probes + 7.5 per-item records | the main "which layer" evidence |
| **P2** | 7.2 weight change + G5/G6 | cheap, no extra generation |
| **P3** | 7.3 attention, 7.4 logit lens, G7 ablation, 7.6 patching | stretch |

---

## 11. Shared rules

- Never train on, tune on, or peek at T1, T2, T3 or T4.
- Do not change the success rule after seeing results. If you must, write the change and the reason in `notes.md`.
- Do not paste API keys, Hugging Face or Kaggle tokens into notebooks that are public or into the repo.
- Gemma is a gated model (you must accept the licence on Hugging Face). Whoever accepts it does it with their own account.
- Work on a branch, not on `main`. Ask the team before any force-push.

---

# PART B. YOUR MODEL: Sanjay · Qwen3.5-4B

## Why you have this model

- It is the **newest** model in the study. Qwen's card says early-fusion multimodal training and results
  ahead of Qwen3-VL on vision benchmarks. If a modern model still fails the bolt circle, that is a strong point.
- Its inside is different: only **8 of 32 layers are normal attention**; the other 24 are a newer linear kind (Gated DeltaNet).
  That gives us a result nobody else in the competition can show: **does the count get read in the attention layers or in the DeltaNet layers?**

## Model facts (from the Qwen3.5-4B model card; re-check the numbers)

| Item | Value |
|---|---|
| Parameters | 4.66B total (4B language model + vision encoder) |
| Weights | about 9.34 GB (bf16 safetensors) |
| Licence | Apache-2.0 |
| Layers | 32, hidden size 2560 |
| Layout | 8 x (3 x [Gated DeltaNet -> FFN] then 1 x [Gated Attention -> FFN]) |
| Attention layers | 0-based layer index 3, 7, 11, 15, 19, 23, 27, 31 (every 4th). Verify from `config.layer_types` if it exists, do not trust this list blindly |
| Gated Attention | 16 query heads, 4 key/value heads, head dim 256 |
| Class | probably `AutoModelForImageTextToText` + `AutoProcessor` (model type `qwen3_5`) |
| Thinking mode | the Qwen3 family thinks out loud by default. For short chain answers, turn it off in the chat template (look for `enable_thinking=False`; check the card for the Qwen3.5 way) |

## Kaggle plan

- 9.34 GB of weights is tight on a 16 GB T4 once training starts. **Plan on 4-bit (QLoRA)** with fp16 compute. Not tested by us.
- No bf16 on the T4. A brand-new architecture may behave badly in fp16. Test one forward pass for NaN first.
- The DeltaNet layers may need extra fast-kernel packages (look in the model card for `flash-linear-attention` and `causal-conv1d`).
  Without them it may fall back to a slow path. **Time one generation before committing.** If one reply takes more than a minute or so, the whole plan is at risk.
- Needs a recent `transformers` (the card says it works with Transformers, vLLM, SGLang). Install the version the card names.

## Hook points for the layer work

- Hidden states: `output_hidden_states=True` gives one entry per layer for all 32 layers, **including the DeltaNet layers**. The probes (7.1) work everywhere.
- Weight change (7.2): LoRA works on the attention projections **and** the DeltaNet's own projection modules and the FFN. List the module names with `named_modules()` and group them as `attention-layer` vs `deltanet-layer`. The report must split by layer type.
- Attention maps (7.3): **only the 8 attention layers have an attention matrix.** Load with eager attention. The 24 DeltaNet layers have nothing to draw. Say so in the report, do not fake it.

## The extra finding only you can produce

Plot the probe curve (7.1) and the weight-change curve (7.2) with the **attention layers marked** (vertical lines at layers 3, 7, ..., 31).
Questions to answer:
1. Does the count become readable **right after** an attention layer (the model "looks" there) or inside the DeltaNet stretches?
2. After tuning, does training change attention layers or DeltaNet layers more?

Both answers are results, whichever way they go.

## Your checklist

### A. Before training
- [ ] **Go / no-go test (30 minutes max):** load in 4-bit on Kaggle, run 1 image in chain mode, time it, check for NaN. Write the result in the team chat.
  If it fails, switch to the fallback below and tell the team.
- [ ] Attach the dataset **`thirdangle-ft-v1`** (link and hashes in section 2.2) and verify the `manifest.sha256` hashes.
- [ ] **G0:** evaluate the base model on T1, T2, T3, and T4 blank (chain prompt), thinking off. Save per-item rows.
- [ ] **G1:** compare base T4 blank accuracy to base T2. Write "the model does / does not use the picture".
- [ ] **G2:** most-common-answer baseline on T2.
- [ ] **G6:** noise floor, base model asked twice on 50 T2 items.
- [ ] Build the training file: chain prompt + target from `text_only` (section 3.2). Print 3 examples and read them.
- [ ] Check the training text does not contain a thinking block. Targets are exactly the five lines in 3.2.
- [ ] Confirm the loss is on target tokens only.

### B. Training
- [ ] Train `run_chain` (section 4). Log the loss curve. Save an adapter every 250 steps.
- [ ] Pick the checkpoint with **VAL** only.
- [ ] (Optional) `run_answer_only`.

### C. After training: make sure the gain is real
- [ ] **G3:** evaluate on T1, T2, T3, T4 (chain prompt) and T1, T2 (direct prompt).
- [ ] **G4:** apply S1-S5, write the outcome label.
- [ ] **G5:** `diagnose.py`, base vs tuned.

### D. Find which layer causes the error
- [ ] **7.1** probes at P1..P4 and PT over all 32 layers, base and tuned. Mark attention layers on the plot. Add the blank control.
- [ ] **7.2** weight change per layer, split `attention-layer` vs `deltanet-layer` and by module type.
- [ ] **7.3** attention maps for the 8 attention layers only, up to 10 wrong T2 items, base vs tuned.
- [ ] **7.5** per-wrong-task records.
- [ ] (Optional) 7.4 logit lens, 7.6 patching.

### E. Hand in
- [ ] Files in `finetuning/results/sanjay_qwen3.5-4b/` as listed in section 8.
- [ ] `notes.md` with the go/no-go result, the speed, and the attention-vs-DeltaNet finding.

## Known risks

- **Speed and memory** (see Kaggle plan). Highest risk of the four.
- **Fast-path packages** may not install on Kaggle. Test first.
- **Thinking mode**: a reply that spends all its tokens reasoning and never prints the `ANSWER:` line scores as wrong or unparsed.
  EkaYantra's Nemotron-120B lost 22 % of replies that way. Count unparsed replies separately.
- **Brand-new model:** fewer guides if something breaks. Do not spend more than the go/no-go time on debugging before using the fallback.

## Fallback

`Qwen/Qwen3-VL-2B-Instruct` (all normal attention, smaller, EkaYantra already ran it). If you switch, rename the file and the results folder, and tell the team so the merge table names the right model.
