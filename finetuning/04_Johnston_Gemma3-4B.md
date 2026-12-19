# 04 · Johnston · Gemma-3-4B-it

**Owner:** Johnston  
**Model:** `google/gemma-3-4b-it` (Hugging Face; **gated**, you must accept Google's licence on the model page before it will download)  
**Read first:** [`00_SHARED_PROTOCOL.md`](00_SHARED_PROTOCOL.md). It holds the seeds, test sets, target format and success rule. This file only adds what is specific to your model and your checklist. If the two disagree, 00 wins.

## Why you have this model

- A **third model family** (Google), different vision encoder and different attention design.
- The biggest of the four in the language part (4B), so it tests whether more parameters help.
- It has a **fixed image size** (see the trap below). That makes it a useful test of "does the model fail because it cannot see the holes?".

## Model facts (from memory; check the model card)

| Item | Value |
|---|---|
| Size | about 4B parameters (language) + a SigLIP vision encoder |
| Layers | about 34 text layers, hidden size about 2560. Count `len(model.language_model.layers)` yourself |
| Attention | mostly **local sliding-window** layers with a **global** layer every 6th (5 local : 1 global). Check `config.text_config.layer_types` or `sliding_window_pattern` |
| Class | `Gemma3ForConditionalGeneration` + `AutoProcessor` |
| Image input | the processor resizes images to a fixed **896 x 896** and compresses them to a small, fixed number of image tokens (about 256). The 960 x 960 drawing is **downscaled** |
| Licence | Gemma terms; gated on Hugging Face. Kaggle also hosts Gemma under "Models", which can be easier than a Hugging Face token |

## Two traps specific to you

1. **Low image detail.** About 256 tokens for the whole picture. Resolving 61-140 holes may be near impossible. A flat or tiny result is plausible and is a **finding**, not a failure of your work. Write down the number of image tokens in `notes.md`.
   The processor can also crop the image into several 896 x 896 windows ("pan and scan"). If your `transformers` version supports it, try it on 10 items. Keep the setting the same for base and tuned.
2. **fp16 can break Gemma.** Gemma 3 was trained in bf16, and the T4 has no bf16. fp16 can overflow (NaN). Test one forward pass and one training step for NaN **first**.
   If it overflows: use 4-bit base weights with fp16 compute (QLoRA), or float32 for the sensitive parts (slower). Do not "fix" it by ignoring NaN steps.

## Kaggle plan

- 4B in fp16 is about 8-9 GB for the weights; LoRA plus gradient checkpointing should fit a 16 GB T4, but 4-bit is the safe fallback. Not yet tested.
- Gemma's authors recommend **eager** attention for training. Use it (also needed for attention maps).
- Keep LoRA weights in fp32.

## Hook points for the layer work

- Hidden states: `output_hidden_states=True` gives one entry per text layer plus embeddings.
- LoRA target modules: `q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj` inside the **language model**. Leave the vision encoder and projector frozen.
- Attention maps (7.3): local layers only look at a nearby window, so a map from them is small and local. Draw maps for the **global layers** first. Mark local vs global on the probe plot (7.1) the same way Nevil marks attention vs DeltaNet. The comparison "do the global layers read the count?" is your extra finding.

## The extra finding only you can produce

Plot the probe curve (7.1) with the **global layers marked**.
1. Is the count readable only after a global layer (information from the whole image has been gathered)?
2. After tuning, do the global layers or the local layers change more (7.2)?
3. Does the answer depend on the image at all (T4 blank)? With so few image tokens, check it carefully.

## Your checklist

### A. Before training
- [ ] Accept the Gemma licence (Hugging Face account, or use the Kaggle Models copy). **You** must do this yourself.
- [ ] Attach the dataset **`thirdangle-ft-v1`** (built by Sanjay) and verify the `manifest.sha256` hashes.
- [ ] **NaN test:** one forward pass and one training step in fp16. Write the result in the team chat.
- [ ] Model loads, one image + chain prompt gives a sensible reply (section 9). Note the image-token count.
- [ ] **G0:** evaluate the base model on T1, T2, T3, and T4 blank (chain prompt). Save per-item rows.
- [ ] **G1:** compare base T4 blank accuracy to base T2. Write "the model does / does not use the picture".
- [ ] **G2:** most-common-answer baseline on T2.
- [ ] **G6:** noise floor, base model asked twice on 50 T2 items.
- [ ] Build the training file: chain prompt + target from `text_only` (section 3.2). Print 3 examples and read them.
- [ ] Confirm the loss is on target tokens only, and that the chat template inserts the image token(s) correctly.

### B. Training
- [ ] Train `run_chain` (section 4). Log the loss curve. Save an adapter every 250 steps.
- [ ] Pick the checkpoint with **VAL** only.
- [ ] (Optional) `run_answer_only`.

### C. After training: make sure the gain is real
- [ ] **G3:** evaluate on T1, T2, T3, T4 (chain prompt) and T1, T2 (direct prompt).
- [ ] **G4:** apply S1-S5, write the outcome label.
- [ ] **G5:** `diagnose.py`, base vs tuned.

### D. Find which layer causes the error
- [ ] **7.1** probes at P1..P4 and PT over all text layers, base and tuned, with global layers marked. Add the blank control.
- [ ] **7.2** weight change per layer and module type, local vs global layers.
- [ ] **7.3** attention maps for the global layers, up to 10 wrong T2 items, base vs tuned.
- [ ] **7.5** per-wrong-task records.
- [ ] (Optional) 7.4 logit lens, 7.6 patching.

### E. Hand in
- [ ] Files in `finetuning/results/johnston_gemma3-4b/` as listed in section 8.
- [ ] `notes.md` with the image-token count, the precision you ended up using, and the global-vs-local finding.

## Known risks

- **Gated download** (needs an accepted licence) and a possible Hugging Face token. Never paste the token into a shared notebook.
- **fp16 overflow** (see above).
- **Low image detail** may make a real gain impossible. That is a valid result: report the blank test and the probe plot honestly.
- Local-attention layers make attention maps look "empty" far from the token. Do not read a blank map as "ignores the image".

## Fallback

If Gemma cannot run stably in fp16 or 4-bit, use `google/gemma-3-4b-it` through Kaggle's own copy, or switch to `OpenGVLab/InternVL3-2B` (may need extra setup code for hooks). Tell the team before switching so the merge table is right.
