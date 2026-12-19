# 01 · Sanjay · Qwen2.5-VL-3B-Instruct

**Owner:** Sanjay  
**Model:** `Qwen/Qwen2.5-VL-3B-Instruct` (Hugging Face)  
**Read first:** [`00_SHARED_PROTOCOL.md`](00_SHARED_PROTOCOL.md). It holds the seeds, test sets, target format and success rule. This file only adds what is specific to your model and your checklist. If the two disagree, 00 wins.

## Why you have this model

- It is our **baseline**. The team already built attention and logit-lens scripts for it
  (`scripts/qwen_attention_case_study.py`, `scripts/qwen_logit_lens.py`, notes in `docs/OPEN_WEIGHTS_README.md`),
  so your layer analysis can start from working code.
- Earlier finding to keep in mind: on the `count` family it gave the **same answer on 13 of 16 items with a blank image**.
  So run the blank check (G1) before you trust any gain.

## You also own the shared data step

You are the one who builds and publishes the data (protocol section 2.2). Nobody else can start training until this is done, so **do it first**.

- [ ] Install the repo with opencv (`pip install opencv-python-headless`) and generate TRAIN, VAL, T2 with the three commands in 2.2.
- [ ] Confirm `text_only` is non-empty for every TRAIN, VAL and T2 item. If not, rebuild with the current generator.
- [ ] Run the leak check (2.4) as a script. Save the script output.
- [ ] Build T4 blank (2.3).
- [ ] Upload to Kaggle as the dataset **`thirdangle-ft-v1`**, with every `manifest.sha256`.
- [ ] Tell the team in chat: dataset name, number of items per set, and the sha256 of each `items.jsonl`.
- [ ] Post the exact `item_seed` master seeds you used, in case a rebuild is ever needed.

## Model facts (check against the model card)

| Item | Value |
|---|---|
| Layers (language model) | 36 (the repo's logit-lens notes say 36) |
| Weights | about 7.5 GB in bf16 |
| Class | `Qwen2_5_VLForConditionalGeneration` + `AutoProcessor` (+ `qwen_vl_utils`) |
| Attention for maps | `attn_implementation="eager"`, `use_kernels=False` (already in the repo scripts) |
| Language model path | `model.model.language_model` (`.layers`, `.norm`), `model.lm_head` |
| Image resolution | controlled by processor `min_pixels` / `max_pixels`. The drawing is 960 x 960. Write your setting down |

## Kaggle plan

- 3B at fp16 is about 7.5 GB, so it should fit a 16 GB T4 with LoRA and gradient checkpointing. Not yet tested by us.
- The T4 has **no bf16**. The repo scripts load `torch.bfloat16` and `device_map="cuda"`. Change to `torch.float16` for the T4.
  Qwen2-VL-style models are known to sometimes produce NaN in fp16. If you see NaN loss, use 4-bit base weights with fp16 compute (QLoRA).
- Keep LoRA weights in fp32 (as EkaYantra did).

```python
import torch
from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor
model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
    "Qwen/Qwen2.5-VL-3B-Instruct", torch_dtype=torch.float16, device_map="cuda",
    attn_implementation="eager")
processor = AutoProcessor.from_pretrained("Qwen/Qwen2.5-VL-3B-Instruct", min_pixels=256*28*28, max_pixels=1280*28*28)
```

(Check the keyword names against your installed `transformers`. Writing from memory.)

## Hook points for the layer work

- Hidden states: `out = model(**inputs, output_hidden_states=True)`. `out.hidden_states` has 37 entries: index 0 is the embeddings, 1..36 are layer outputs.
- LoRA target modules: `q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj` inside `model.model.language_model.layers`. Exclude the vision tower.
- All 36 layers are full attention, so **attention maps work on every layer**. You are the only one who can show the complete layer-by-layer attention picture, so do 7.3 well.

## Your checklist

### A. Before training
- [ ] Data step above is done and shared.
- [ ] Model loads on Kaggle, one image + chain prompt gives a sensible reply (protocol section 9).
- [ ] **G0:** evaluate the base model on T1, T2, T3, and T4 blank (chain prompt). Save per-item rows.
- [ ] **G1:** compare base T4 blank accuracy to base T2. Write the sentence "the model does / does not use the picture".
- [ ] **G2:** most-common-answer baseline on T2.
- [ ] **G6:** noise floor, base model asked twice on 50 T2 items.
- [ ] Build the training file: prompt (chain mode) + target from `text_only` (section 3.2). Print 3 examples and read them.
- [ ] Confirm the loss is on target tokens only.

### B. Training
- [ ] Train `run_chain` with the settings in section 4. Log the loss curve.
- [ ] Save an adapter every 250 steps.
- [ ] Pick the checkpoint using **VAL** only.
- [ ] (Optional) `run_answer_only` ablation.

### C. After training: make sure the gain is real
- [ ] **G3:** evaluate on T1, T2, T3, T4 (chain prompt) and T1, T2 (direct prompt).
- [ ] **G4:** apply the success rule S1-S5, write the outcome label (Real gain / Shortcut / No gain / Partial).
- [ ] **G5:** run `diagnose.py` on the chain output, base vs tuned.

### D. Find which layer causes the error
- [ ] **7.1** probes at P1..P4 and PT for all 36 layers, base and tuned, fit on VAL, report on T2. Add the blank control.
- [ ] **7.2** weight change per layer and module type.
- [ ] **7.3** attention maps on all 36 layers for up to 10 wrong T2 items, base vs tuned. Bucket by drawing quadrant.
- [ ] **7.5** per-wrong-task records.
- [ ] (Optional) **7.4** logit lens (reuse your teammate's script), **7.6** patching.

### E. Hand in
- [ ] Files in `finetuning/results/sanjay_qwen2.5-vl-3b/` as listed in section 8.
- [ ] `notes.md` with 5-10 lines.

## Known risks

- fp16 NaN on this family (see above). Have the 4-bit route ready.
- The repo scripts are hardcoded for `cuda` and bf16 and only handle the `count` family. For bolt circle, the quadrant bucketing is different: the drawing is one circle, so bucket by angle from the centre, not by three views.
- Image token count grows fast with `max_pixels`. Too low and holes disappear, too high and memory runs out. Try 3 values on 10 items before committing.

## Fallback

If the 3B does not fit even in 4-bit: use `Qwen/Qwen2.5-VL-3B-Instruct` with a smaller `max_pixels`, and say so in `notes.md`. Do not change to a different model without telling the team.
