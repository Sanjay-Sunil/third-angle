# 02 · Nevil · Qwen3.5-4B

**Owner:** Nevil  
**Model:** `Qwen/Qwen3.5-4B` (Hugging Face; the ModelScope card is `qwen/Qwen3.5-4B`)  
**Read first:** [`00_SHARED_PROTOCOL.md`](00_SHARED_PROTOCOL.md). It holds the seeds, test sets, target format and success rule. This file only adds what is specific to your model and your checklist. If the two disagree, 00 wins.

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
- [ ] Attach the dataset **`thirdangle-ft-v1`** (built by Sanjay) and verify the `manifest.sha256` hashes.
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
- [ ] Files in `finetuning/results/nevil_qwen3.5-4b/` as listed in section 8.
- [ ] `notes.md` with the go/no-go result, the speed, and the attention-vs-DeltaNet finding.

## Known risks

- **Speed and memory** (see Kaggle plan). Highest risk of the four.
- **Fast-path packages** may not install on Kaggle. Test first.
- **Thinking mode**: a reply that spends all its tokens reasoning and never prints the `ANSWER:` line scores as wrong or unparsed.
  EkaYantra's Nemotron-120B lost 22 % of replies that way. Count unparsed replies separately.
- **Brand-new model:** fewer guides if something breaks. Do not spend more than the go/no-go time on debugging before using the fallback.

## Fallback

`Qwen/Qwen3-VL-2B-Instruct` (all normal attention, smaller, EkaYantra already ran it). If you switch, rename the file and the results folder, and tell the team so the merge table names the right model.
