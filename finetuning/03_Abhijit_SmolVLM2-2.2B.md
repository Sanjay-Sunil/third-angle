# 03 · Abhijit · SmolVLM2-2.2B-Instruct

**Owner:** Abhijit  
**Model:** `HuggingFaceTB/SmolVLM2-2.2B-Instruct` (Hugging Face; check the exact ID on the Hub)  
**Read first:** [`00_SHARED_PROTOCOL.md`](00_SHARED_PROTOCOL.md). It holds the seeds, test sets, target format and success rule. This file only adds what is specific to your model and your checklist. If the two disagree, 00 wins.

## Why you have this model

- A **different model family** from the two Qwens and Gemma. If the same layers fail across families, the finding is general.
- It is small, so it is the **safest on a free T4**. You are the team's insurance: you should finish first.
- EkaYantra already fine-tuned its smaller sibling, **SmolVLM-500M**, with LoRA on a free T4 in 95 minutes
  (`09-ekayantra/EkaYantra/kaggle/teach_a_model.py`). Their training script is a template you can adapt, not a black box.
  Their result is the number to beat in spirit: **+26.9 points on trained families, but worse on unseen ones**.

## Model facts (from memory; check the model card)

| Item | Value |
|---|---|
| Size | about 2.2B parameters |
| Language model | a SmolLM2-style decoder (about 24 layers, hidden size 2048 for the 1.7B text part). Count `len(model.model.text_model.layers)` yourself |
| Vision | SigLIP-style encoder |
| Class | `AutoModelForImageTextToText` + `AutoProcessor` (Idefics3-style) |
| Precision | fp16 is normally fine for this family; the T4 has no bf16 |
| Image handling | the processor may **split a big image into tiles** plus a small global view. A 960 x 960 drawing can become many tiles. Check `do_image_splitting` and the longest-edge setting |

## The image-resolution trap (important for you)

Counting 60-140 tiny holes needs resolution. SmolVLM-style models often rescale the image to a fixed size and split into tiles.
- Test 3 settings on 10 items before choosing (for example splitting on at a larger size, splitting off at default size, a smaller size).
- Pick one, keep it the same for base and tuned, and write it in `scores.json`.
- If the holes are simply not visible at the model's resolution, say that in the report. It explains a no-gain result.

## Kaggle plan

- Should fit comfortably in fp16 with LoRA. A single T4 run, similar to EkaYantra's 95 minutes but with a bigger model and longer prompts, so expect more than that.
- Start from EkaYantra's settings (rank 16, alpha 32, lr 1e-4, batch 2 x accumulation 8, fp32 adapters). They are already in the shared protocol.
- Their script pins one GPU (`CUDA_VISIBLE_DEVICES=0`). Do the same if Kaggle gives two T4s, because the trainer's multi-GPU split can break these models.

## Hook points for the layer work

- Hidden states: `output_hidden_states=True`. For an Idefics3-style model the **language-model** hidden states are what you want, not the vision encoder's. Check which tuple you get.
- LoRA target modules: the language model's `q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj`. Leave the vision encoder and connector frozen.
- Attention maps (7.3): eager attention, all text layers. Image tokens may be spread over many tiles, so map attention back to image position carefully. If you cannot map it reliably, report layer-level attention mass on image tokens only.

## Your checklist

### A. Before training
- [ ] Attach the dataset **`thirdangle-ft-v1`** (built by Sanjay) and verify the `manifest.sha256` hashes.
- [ ] Model loads, one image + chain prompt gives a sensible reply (section 9). Note the resolution setting you chose.
- [ ] **G0:** evaluate the base model on T1, T2, T3, and T4 blank (chain prompt). Save per-item rows.
- [ ] **G1:** compare base T4 blank accuracy to base T2. Write "the model does / does not use the picture".
- [ ] **G2:** most-common-answer baseline on T2.
- [ ] **G6:** noise floor, base model asked twice on 50 T2 items.
- [ ] Adapt EkaYantra's training script: change the model ID, the data loader (our items, our chain prompt, our target), and the loss mask (target tokens only).
- [ ] Print 3 training examples (prompt + target) and read them.

### B. Training
- [ ] Train `run_chain` (section 4). Log the loss curve. Save an adapter every 250 steps.
- [ ] Pick the checkpoint with **VAL** only.
- [ ] (Optional) `run_answer_only`.

### C. After training: make sure the gain is real
- [ ] **G3:** evaluate on T1, T2, T3, T4 (chain prompt) and T1, T2 (direct prompt).
- [ ] **G4:** apply S1-S5, write the outcome label.
- [ ] **G5:** `diagnose.py`, base vs tuned.
- [ ] Compare honestly with EkaYantra's pattern (gain on trained task, drop on unseen): is T3 (unseen `scale`) better or worse?

### D. Find which layer causes the error
- [ ] **7.1** probes at P1..P4 and PT over all text layers, base and tuned. Add the blank control.
- [ ] **7.2** weight change per layer and module type.
- [ ] **7.3** attention maps for up to 10 wrong T2 items, base vs tuned.
- [ ] **7.5** per-wrong-task records.
- [ ] (Optional) 7.4 logit lens, 7.6 patching.

### E. Hand in
- [ ] Files in `finetuning/results/abhijit_smolvlm2-2.2b/` as listed in section 8.
- [ ] `notes.md` with the resolution you chose and why.

## Known risks

- **Resolution** (see above). Most likely reason for a flat result.
- **Tile splitting** makes sequences long, so memory can run out at batch 2. Drop to batch 1 with more accumulation.
- **Weak base model:** very low base accuracy means few "wrong but fixable" items. Still report; the story is "does training lift a weak model".
- The repo's old family names and EkaYantra's data loader will not match ours. Do not copy their data code, only their training loop.

## Fallback

If SmolVLM2-2.2B has a loading problem, use `HuggingFaceTB/SmolVLM-500M-Instruct` (the model EkaYantra used, known to work). Rename the file and results folder and tell the team.
