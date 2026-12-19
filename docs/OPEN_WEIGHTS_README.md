# Experimenting on open-weight models: how to look inside, and what we found

Claude/GPT/Gemini/Nemotron only give you text in, text out — no way to see what happened
internally when they got something wrong. An open-weight model is the opposite: you have the
actual numbers, so instead of just checking if it's right, you can watch *how* it got there. This
is a practical guide to running that experiment on this project's tasks, plus what we learned the
first time we did it.

## Why this matters

Everywhere else in this project, "why did it fail" has to be inferred from behavior: does accuracy
drop on a blank image, does the final answer match a certificate, does giving it the right
intermediate fix it (see [`docs/EXPLAINABILITY.md`](EXPLAINABILITY.md)). Those are all strong,
real evidence, but they're still inference from the outside. An open-weight model lets you check
the inference directly, on at least one model, as a corroborating data point — not a replacement
for the behavioral pipeline, a cross-check on it.

## Picking a model

What you need: a vision-language model small enough to run on the GPU you have, with weights you
can actually download (not a closed API), using a standard-enough architecture that
`output_attentions=True` and `output_hidden_states=True` just work in `transformers`.

We used **Qwen2.5-VL-3B-Instruct** (`Qwen/Qwen2.5-VL-3B-Instruct` on Hugging Face). It fits
comfortably in bf16 on an 8GB GPU (~7.5GB of weights), is a current, actively-maintained
architecture with first-class `transformers` support, and is small enough that a full
attention/logit-lens pass over a dataset runs in minutes, not hours.

**If you try a bigger model for comparison** (the natural next experiment — does the same failure
mode persist at a larger scale?), prefer a **pre-quantized checkpoint** (e.g. an AWQ or GGUF
release) only if you're prepared for real dependency friction — see "What went wrong" below. A
plain bf16 checkpoint quantized on load (via `bitsandbytes`) is more reliable if you have the
disk space for the full download (a 7B-class model is ~15-17GB, not downloadable in the ~6-8GB an
AWQ release needs).

## Setup

```bash
uv pip install --python .venv/bin/python torch --index-url https://download.pytorch.org/whl/cu124
uv pip install --python .venv/bin/python torchvision --index-url https://download.pytorch.org/whl/cu124
uv pip install --python .venv/bin/python transformers accelerate qwen-vl-utils pillow huggingface_hub setuptools
```

Then download the weights once:

```bash
.venv/bin/python -c "
from huggingface_hub import snapshot_download
snapshot_download('Qwen/Qwen2.5-VL-3B-Instruct')
"
```

Sanity-check it loads and runs before building anything on top of it:

```python
import torch
from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor

model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
    "Qwen/Qwen2.5-VL-3B-Instruct", torch_dtype=torch.bfloat16, device_map="cuda",
    attn_implementation="eager", use_kernels=False)
processor = AutoProcessor.from_pretrained("Qwen/Qwen2.5-VL-3B-Instruct")
```

`attn_implementation="eager"` is required — the fused/flash attention kernels don't expose
attention weights at all, so `output_attentions=True` silently returns nothing useful without it.
`use_kernels=False` avoids an unrelated network call to a kernel-hub registry on every load.

## The three experiments

All three are already built as standalone scripts; read them before extending, they're short and
the comments explain the geometry math:

### 1. Blank-image control — is it even looking?

The cheapest, most decisive test, and the one to run *first*. Swap the real image for a plain
white one of the identical size, ask the identical question. If the answer doesn't change, the
model isn't using the picture's content at all — whatever explanation you build on top of this
(attention maps, logit lens) needs to account for that, because there's no "perception" to explain
if perception never happened.

```python
blank = Image.new("RGB", real_image.size, "white")
# ask the model the same question with `blank` instead of the real image, compare answers
```

**What we found**: on the `count` family, Qwen2.5-VL-3B gave the exact same answer ("10") on 13 of
16 items regardless of whether it saw the real drawing or a blank image. Not a perception error —
it never attempted the task. This is the single most important finding from this whole
experiment, and it came from the cheapest test.

### 2. Attention rollout — if it is looking, where?

[`scripts/qwen_attention_case_study.py`](../scripts/qwen_attention_case_study.py). For each item:
run the model once normally to get its answer, then feed the full (prompt + generated answer)
sequence through a single forward pass with `output_attentions=True`. Average the attention from
every generated-answer token back onto the image's patch grid, then bucket that by which drawn
view (front/top/right) each patch geometrically falls under (the script derives the exact pixel
boxes from the renderer's own layout math, not a guess).

```bash
.venv/bin/python scripts/qwen_attention_case_study.py
```

Writes `runs/qwen_attention/<item>.png` (a heatmap overlay) for every item it got wrong, plus
`runs/qwen_count.jsonl` with the per-view attention share.

**What we found**: attention *does* shift meaningfully per image — the model is genuinely looking
at different things on different items, so the visual signal reaches the network. But that signal
doesn't show up in the final answer (see #1). The disconnect between "it's looking at the right
place" and "it still says the wrong thing" is itself the finding.

### 3. Logit lens — when does it commit to the (wrong) answer?

[`scripts/qwen_logit_lens.py`](../scripts/qwen_logit_lens.py). Decode the hidden state at *every*
layer through the model's own final norm + unembedding (the same projection it uses to produce
real output), to see what each layer would say if generation stopped there.

```python
h = out.hidden_states[layer][0, -1]          # last prompt position, at this layer
logits = lm_head(norm(h.unsqueeze(0)))[0]    # the model's own readout, decoded early
probs = torch.softmax(logits.float(), dim=-1)
```

```bash
.venv/bin/python scripts/qwen_logit_lens.py
```

**What we found**: across all 36 layers, the correct digit never becomes legible — intermediate
layers decode to near-noise (code fragments, unrelated tokens), and the wrong answer only
crystallizes at the very last layer. This argues *against* "the right answer was computed and then
suppressed" (which would show the correct token briefly surfacing mid-network) and *for* "no real
computation happened — the output is a shallow, late-binding default." Caveat worth stating
honestly: plain (untuned) logit lens is known to be unreliable on middle layers for models not
specifically trained with that readout in mind, so "never legible" is evidence of absence, not
proof of absence — say it that way, not as a certainty.

## What went wrong (so you don't repeat it)

- **AWQ / `gptqmodel` dependency hell.** We initially tried a 7B-class model via a pre-quantized
  AWQ checkpoint (smaller download than a full bf16 7B) to fit our remaining disk space.
  `transformers`' AWQ path now requires `gptqmodel`, which (a) silently upgraded `torch` to a
  version incompatible with our `torchvision+cu124` build (symptom: `RuntimeError: operator
  torchvision::nms does not exist` — fix: pin `torch==<matching version>` again), (b) pulled in a
  `torchao` version too new for that torch (symptom: `AttributeError:
  torch.utils._pytree.register_constant` — fix: pin an older `torchao`), and (c) has a hardcoded
  CVE-based safety gate that refuses to run on some torch versions at all regardless of actual
  relevance (fix if you've verified it's irrelevant to your use: `GPTQ_BYPASS_SAFETY_CHECKS=1`),
  and (d) still crashed on a `.item()` call on a meta tensor during HF's lazy model-loading
  context. We gave up on this specific path rather than keep fighting it — if you hit the same
  wall, strongly consider a plain bf16 checkpoint with on-load `bitsandbytes` quantization instead,
  which doesn't touch any of this.
- **Disk space.** HF's cache uses a shared, content-addressed `blobs/` pool now (not one folder per
  model), so `du -sh` on a model's own directory undercounts wildly and deleting that directory
  doesn't free the blobs. Use `huggingface_hub.scan_cache_dir()` to see real usage, and its
  `delete_revisions` path (or `huggingface-cli delete-cache`) to actually free space — not `rm -rf`
  on the per-model folder.
- **Network flakiness mid-download.** Large safetensors shards failing partway through (HF's `xet`
  CDN backend) is common enough to expect; `snapshot_download` resumes cleanly on retry, it just
  needs to be retried, not debugged.

## Extending this

- **To a different task family**: the attention/logit-lens scripts are written against `count`
  specifically (the panel-geometry math is `count`'s three-view layout). Pointing them at another
  family needs that family's own panel geometry, or simplifies away entirely for single-view
  families (match/mirror/etc. don't have the three-panel split, so the "which view" bucketing step
  just isn't needed there — the heatmap and logit lens still work unchanged).
- **To a bigger model**: re-run the blank-image control first, on the new model, before investing
  in attention/logit-lens analysis. If the bigger model's failures are already perception-grade
  (uses the image, gets individual facts wrong) rather than Qwen-3B's complete non-engagement, that
  itself is the finding — the mechanism changes qualitatively with scale, which is a stronger
  result than confirming the same bug twice.
