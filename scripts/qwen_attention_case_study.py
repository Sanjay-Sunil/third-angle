"""Mechanistic case study: does Qwen2.5-VL-3B's attention over the image match the "perception,
not combination" failure signature found behaviorally in the closed models (certify_grade.py)?

For each count item: run the model, then re-run the full (prompt + generated-answer) sequence
through a single forward pass with output_attentions=True. Average attention from every generated
answer token back onto the 10x10 grid of merged image patches, then bucket that saliency by which
of the three drawn views (front/top/right) each patch falls under, using the exact panel geometry
from thirdangle/render.py::three_view_sheet (verified 1:1 pixel-to-canvas-unit).

Output: runs/qwen_count.jsonl (per-item answer + per-view attention share) and one annotated
heatmap PNG per wrong answer under runs/qwen_attention/.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration
from qwen_vl_utils import process_vision_info

from thirdangle.items import read_dataset

MODEL_ID = "Qwen/Qwen2.5-VL-3B-Instruct"
DATA = Path("data/pilot")
OUT_JSONL = Path("runs/qwen_count.jsonl")
OUT_DIR = Path("runs/qwen_attention")
PATCH_PX = 28  # merge_size(2) * patch_size(14), in the processor's resized image


def panel_boxes(X: int, Y: int, Z: int, unit: float = 34.0) -> dict[str, tuple[float, float, float, float]]:
    """(x0, y0, x1, y1) pixel boxes for top/front/right, matching render.three_view_sheet exactly
    (convention='third', labels=True, title=None -- the defaults count.make() uses)."""
    gap, margin = 1.6 * unit, 1.2 * unit
    front_x, right_x = margin, margin + X * unit + gap
    top_y_base = margin + Y * unit
    front_base = top_y_base + gap + Z * unit
    return {
        "top": (front_x, margin, front_x + X * unit, top_y_base),
        "front": (front_x, top_y_base + gap, front_x + X * unit, front_base),
        "right": (right_x, top_y_base + gap, right_x + Y * unit, front_base),
    }


def load_model():
    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(MODEL_ID, torch_dtype=torch.bfloat16,
                                                                 device_map="cuda", attn_implementation="eager",
                                                                 use_kernels=False)
    processor = AutoProcessor.from_pretrained(MODEL_ID)
    return model, processor


_ANS = re.compile(r"ANSWER\s*[:：]\s*\**\s*(-?\d+)", re.I)
_BARE_INT = re.compile(r"-?\d+")


def ask(model, processor, image_path: str, question: str):
    messages = [{"role": "user", "content": [{"type": "image", "image": image_path}, {"type": "text", "text": question}]}]
    chat_text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    image_inputs, _ = process_vision_info(messages)
    inputs = processor(text=[chat_text], images=image_inputs, videos=None, padding=True, return_tensors="pt").to("cuda")

    with torch.no_grad():
        gen = model.generate(**inputs, max_new_tokens=200, do_sample=False)
    prompt_len = inputs["input_ids"].shape[1]
    answer_text = processor.batch_decode(gen[:, prompt_len:], skip_special_tokens=True)[0]

    # Teacher-forced single forward pass over prompt+answer to get attentions at every position.
    full_ids = gen
    full_attn_mask = torch.ones_like(full_ids)
    with torch.no_grad():
        out = model(input_ids=full_ids, attention_mask=full_attn_mask, pixel_values=inputs["pixel_values"],
                     image_grid_thw=inputs["image_grid_thw"], output_attentions=True, use_cache=False)

    image_token_id = processor.tokenizer.convert_tokens_to_ids("<|image_pad|>")
    img_pos = (full_ids[0] == image_token_id).nonzero(as_tuple=True)[0]
    answer_pos = torch.arange(prompt_len, full_ids.shape[1], device=full_ids.device)

    n_layers = len(out.attentions)
    last_k = out.attentions[n_layers // 2:]  # second half of the layers
    # attn[layer]: (batch, heads, seq, seq) -> average heads, average last-half layers,
    # average over answer-token rows, keep only image-token columns.
    stacked = torch.stack([a[0].mean(dim=0) for a in last_k])  # (layers, seq, seq)
    saliency = stacked[:, answer_pos][:, :, img_pos].mean(dim=(0, 1)).float().cpu().numpy()  # (n_img_tokens,)

    t, h, w = inputs["image_grid_thw"][0].tolist()
    merge = processor.image_processor.merge_size
    grid_h, grid_w = h // merge, w // merge
    saliency_grid = saliency.reshape(grid_h, grid_w)
    saliency_grid = saliency_grid / saliency_grid.sum()

    return answer_text, saliency_grid, (grid_h, grid_w)


def view_shares(saliency_grid: np.ndarray, grid_hw: tuple[int, int], orig_size: tuple[int, int],
                 dims: tuple[int, int, int]) -> dict[str, float]:
    """Sum saliency mass under each view panel. Patch centers are placed on the ORIGINAL image's
    pixel grid (panel_boxes() is defined in those units) by simple proportional rescale -- the
    processor's resize is near-1:1 here (<3% stretch), so this is an approximation, not a certificate."""
    grid_h, grid_w = grid_hw
    W, H = orig_size
    boxes = panel_boxes(*dims)
    shares = {k: 0.0 for k in boxes}
    cell_w, cell_h = W / grid_w, H / grid_h
    for r in range(grid_h):
        for c in range(grid_w):
            cx, cy = (c + 0.5) * cell_w, (r + 0.5) * cell_h
            for name, (x0, y0, x1, y1) in boxes.items():
                if x0 <= cx <= x1 and y0 <= cy <= y1:
                    shares[name] += float(saliency_grid[r, c])
                    break
    return shares


def save_heatmap(image_path: str, saliency_grid: np.ndarray, out_path: Path) -> None:
    import matplotlib.pyplot as plt

    img = Image.open(image_path).convert("RGB")
    fig, ax = plt.subplots(figsize=(4, 4.2))
    ax.imshow(img)
    ax.imshow(saliency_grid, extent=(0, img.width, img.height, 0), cmap="inferno", alpha=0.45,
              interpolation="bilinear")
    ax.axis("off")
    fig.tight_layout(pad=0.2)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main():
    items = [i for i in read_dataset(DATA) if i.family == "count"]
    model, processor = load_model()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_JSONL.open("w") as f:
        for i, it in enumerate(items):
            img_path = str(DATA / it.image)
            answer_text, sal, grid_hw = ask(model, processor, img_path, it.question + "\n\nAnswer with a single integer.")
            m = _ANS.search(answer_text)
            if m:
                pred = m.group(1)
            else:
                m2 = _BARE_INT.search(answer_text)
                pred = m2.group(0) if m2 else None
            correct = pred == it.answer
            shares = view_shares(sal, grid_hw, Image.open(img_path).size, tuple(it.dials["dims"]))
            rec = {"item": it.id, "level": it.level, "gold": it.answer, "pred": pred, "correct": correct,
                   "view_attention_share": shares, "raw_tail": answer_text[-200:]}
            f.write(json.dumps(rec) + "\n")
            f.flush()
            print(f"[{i+1}/{len(items)}] {it.id} pred={pred} gold={it.answer} correct={correct} shares={shares}")
            if not correct:
                save_heatmap(img_path, sal, OUT_DIR / f"{it.id}.png")


if __name__ == "__main__":
    main()
