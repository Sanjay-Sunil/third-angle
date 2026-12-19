"""Test 2a: extract per-layer hidden states for the probe (needs the GPU free).

For each probe drawing, one forward pass over the prompt (no generation). Saves, per layer 0..32:
  img  = mean over the image-token positions      (is the count in the picture tokens?)
  last = the last prompt position                 (what the model is about to answer from)
to runs/probe/feats_<split>.npz.  Then run scripts/layer_probe_fit.py.

    HF_MAX_IMAGE_TOKENS=700 .venv/bin/python scripts/layer_probe.py
"""
import json, os, sys
from pathlib import Path
import numpy as np
import torch
from PIL import Image
sys.path.insert(0, ".")
from thirdangle.interp import layer_trace as lt  # noqa: E402

tok_budget = int(os.environ.get("HF_MAX_IMAGE_TOKENS", "700"))
lt.MAX_PIXELS = tok_budget * 28 * 28
out = Path("runs/probe"); out.mkdir(exist_ok=True, parents=True)


def main():
    from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16,
                           llm_int8_skip_modules=["lm_head", "visual"])
    model = AutoModelForImageTextToText.from_pretrained(lt.MODEL_ID, quantization_config=q, device_map="cuda").eval()
    proc = AutoProcessor.from_pretrained(lt.MODEL_ID, max_pixels=lt.MAX_PIXELS)
    img_id = model.config.image_token_id
    for split in ("train", "val"):
        rows = json.loads(Path(f"data/probe/{split}.json").read_text())
        I, Lst = [], []
        for n, r in enumerate(rows):
            inp = lt.build_inputs(proc, Image.open(Path("data/probe") / split / r["image"]).convert("RGB"), r["question"]).to("cuda")
            with torch.no_grad():
                hs = model(**inp, output_hidden_states=True, use_cache=False).hidden_states
            pos = (inp["input_ids"][0] == img_id).nonzero().flatten()
            I.append(torch.stack([h[0, pos].float().mean(0) for h in hs]).cpu().numpy().astype(np.float16))
            Lst.append(torch.stack([h[0, -1].float() for h in hs]).cpu().numpy().astype(np.float16))
            if n % 25 == 0:
                print(split, n, len(rows), "image tokens", len(pos), flush=True)
            torch.cuda.empty_cache()
        np.savez(out / f"feats_{split}_{tok_budget}.npz", img=np.stack(I), last=np.stack(Lst),
                 y=np.array([r["gold"] for r in rows]))


if __name__ == "__main__":
    main()
