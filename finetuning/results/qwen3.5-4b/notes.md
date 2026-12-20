# notes.md (auto-written by run.py)

Outcome: **No gain**. Smoke run: False.

- Settings: {"model": "Qwen/Qwen3.5-4B", "precision": "fp16 base, fp32 LoRA", "max_image_tokens": 700, "lora": "r16 a32 d0.05 on q,k,v,o,gate,up,down (language model)", "lr": 0.0001, "effective_batch": 16, "train_items": 1000, "optimizer_steps": 62, "seed": 42, "smoke": false, "max_new_tokens": 320}
- Deviations from the frozen plan: ['Trained on 1000 of the 3000 TRAIN items (plan: 3000) because of the time limit. Everything else as frozen.']
- Probes use teacher-forced TRUE chain text (7.1); position PT is the colon before the total.
- Not done here: attention maps (7.3), logit lens (7.4), answer-only ablation (G7), patching (7.6), checkpoint choice by VAL (final adapter used).
- Total wall time: 108 min