"""Layer-by-layer flight recorder for one open-weight model (Qwen3.5-4B, 4-bit) on Third Angle items.

For every item it records, at the position that is about to emit the first token of the answer:
  * logit lens at all layers: top-5 tokens, p(model's own answer token), p(gold token), rank of gold, entropy
  * real-vs-blank hidden-state divergence per layer (cosine distance): the layer where the picture starts
    to matter (flat curve = the model never used the picture)
  * attention from the answer position onto the image, for the full-attention layers (Qwen3.5 has one every
    4th layer; the others are linear attention and expose no attention map), with the patch-grid heatmap
  * the same questions asked with a blank white image (does the answer change?)
  * summary: layer where the final (wrong or right) answer first becomes top-1 and stays there ("commit layer"),
    best layer for the gold token, and whether the answer is image-dependent.

Writes runs/layer_traces/<item>.json (one per item, saved as it goes), index.json and progress.log so the
replay page can be built at any moment and you can watch it fill.

    .venv/bin/python scripts/layer_trace.py --per-family 6 --families spot,scale,impossible,boltcircle,routing
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from pathlib import Path

import torch
from PIL import Image

sys.path.insert(0, ".")
from thirdangle.eval.run import DIRECT, parse  # noqa: E402
from thirdangle.items import read_dataset  # noqa: E402

MODEL_ID = "Qwen/Qwen3.5-4B"
DATA = Path("data/v4")
OUT = Path("runs/layer_traces")
MAX_PIXELS = 700 * 28 * 28  # cap image tokens so eager attention fits in 6 GB


def log(msg: str):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "progress.log", "a") as f:
        f.write(line + "\n")


def load():
    from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16,
                           llm_int8_skip_modules=["lm_head", "visual"])
    model = AutoModelForImageTextToText.from_pretrained(MODEL_ID, quantization_config=q, device_map="cuda",
                                                        attn_implementation="eager")
    model.eval()
    proc = AutoProcessor.from_pretrained(MODEL_ID, max_pixels=MAX_PIXELS)
    return model, proc


def text_model(model):
    m = model.model
    return getattr(m, "language_model", m)


def build_inputs(proc, image: Image.Image, question: str):
    msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": question + DIRECT}]}]
    try:
        text = proc.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except TypeError:
        text = proc.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    return proc(text=[text], images=[image], return_tensors="pt").to("cuda")


_ANS = re.compile(r"ANSWER\s*[:：]\s*\**\s*([^|\n*]+?)\s*\**\s*(?:\||\n|$)", re.I)


def generate(model, proc, inputs):
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=24, do_sample=False)
    gen = out[0, inputs["input_ids"].shape[1]:].tolist()
    return gen, proc.tokenizer.decode(gen, skip_special_tokens=True)


def first_answer_token_index(tok, gen: list[int]) -> int | None:
    """Index in `gen` of the first token whose text starts the answer after 'ANSWER:'."""
    text = tok.decode(gen, skip_special_tokens=True)
    m = _ANS.search(text)
    if not m:
        return None
    start = m.start(1)
    for k in range(len(gen)):
        if len(tok.decode(gen[:k + 1], skip_special_tokens=True)) > start:
            return k
    return None


def gold_token_id(tok, gold: str, pred_tok_str: str) -> int:
    """First token of the gold answer, written the way the model writes its answer (leading space or not)."""
    g = gold.strip()
    ids = tok.encode((" " if pred_tok_str.startswith(" ") else "") + g, add_special_tokens=False)
    return ids[0]


def readout(model, hs_last_pos, layer_idx, n_layers, gold_id, pred_id, tok):
    tm = text_model(model)
    h = hs_last_pos.unsqueeze(0).to(torch.bfloat16)
    if layer_idx < n_layers:  # hidden_states[-1] is already past the final norm
        h = tm.norm(h)
    logits = model.lm_head(h)[0].float()
    probs = torch.softmax(logits, -1)
    top = torch.topk(probs, 5)
    ent = float(-(probs * torch.log(probs + 1e-12)).sum())
    rank = int((probs > probs[gold_id]).sum().item()) + 1
    return {
        "layer": layer_idx,
        "top5": [[tok.decode([i]), round(p, 4)] for i, p in zip(top.indices.tolist(), top.values.tolist())],
        "p_pred": round(float(probs[pred_id]), 5), "p_gold": round(float(probs[gold_id]), 5),
        "gold_rank": rank, "entropy": round(ent, 3),
    }


def extend(inp, extra: list[int]):
    """Copy of the processor inputs with `extra` text tokens appended (keeps mm_token_type_ids in step)."""
    out = {kk: v for kk, v in inp.items()}
    if extra:
        add = torch.tensor([extra], device=inp["input_ids"].device, dtype=inp["input_ids"].dtype)
        out["input_ids"] = torch.cat([inp["input_ids"], add], 1)
        if "mm_token_type_ids" in inp:
            out["mm_token_type_ids"] = torch.cat([inp["mm_token_type_ids"], torch.zeros_like(add)], 1)
    out["attention_mask"] = torch.ones_like(out["input_ids"])
    return out


def forward_trace(model, inputs_prefix):
    with torch.no_grad():
        out = model(**inputs_prefix, output_hidden_states=True, output_attentions=True, use_cache=False)
    return out


def trace_item(model, proc, it, real: Image.Image, blank: Image.Image):
    tok = proc.tokenizer
    inp = build_inputs(proc, real, it.question)
    gen, text = generate(model, proc, inp)
    k = first_answer_token_index(tok, gen)
    p_ans, _ = parse(text, it)
    answer = p_ans if p_ans is not None else text.strip()[:40]
    correct = p_ans is not None and p_ans == it.answer
    rec = {"id": it.id, "family": it.family, "level": it.level, "question": it.question, "gold": str(it.answer),
           "response": text, "pred": answer, "correct": correct, "image": str(DATA / it.image)}
    if k is None:
        rec["error"] = "no ANSWER: line parsed"
        return rec

    pred_id = gen[k]
    pred_str = tok.decode([pred_id])
    gold_id = gold_token_id(tok, str(it.answer), pred_str)

    # prefix = prompt + everything generated before the first answer token
    pre = extend(inp, gen[:k])
    ids = pre["input_ids"]
    out = forward_trace(model, pre)
    hs = out.hidden_states
    n_layers = len(hs) - 1
    rows = [readout(model, hs[l][0, -1], l, n_layers, gold_id, pred_id, tok) for l in range(n_layers + 1)]

    # blank twin: identical question + blank image, same prefix
    binp = build_inputs(proc, blank, it.question)
    bgen, btext = generate(model, proc, binp)
    bp, _ = parse(btext, it)
    bans = bp if bp is not None else btext.strip()[:40]
    bpre = extend(binp, gen[:k])
    with torch.no_grad():
        bout = model(**bpre, output_hidden_states=True, use_cache=False)
    div = []
    for l in range(n_layers + 1):
        a, b = hs[l][0, -1].float(), bout.hidden_states[l][0, -1].float()
        div.append(round(1 - float(torch.nn.functional.cosine_similarity(a, b, dim=0)), 5))
    for r, d in zip(rows, div):
        r["blank_divergence"] = d

    # attention from the answer position onto image tokens (full-attention layers only)
    img_id = model.config.image_token_id
    pos = (ids[0] == img_id).nonzero().flatten()
    grid = inp["image_grid_thw"][0].tolist()
    merge = getattr(model.config.vision_config, "spatial_merge_size", 2)
    gh, gw = grid[1] // merge, grid[2] // merge
    att = {}
    types = getattr(model.config.text_config, "layer_types", None) or []
    full_idx = [i for i, t in enumerate(types) if t == "full_attention"]
    attn = [a for a in (out.attentions or []) if a is not None]
    if len(attn) != len(full_idx):
        full_idx = list(range(len(attn)))
    for j, a in enumerate(attn):
        hl = full_idx[j] + 1  # hidden_states index = output of that layer
        v = a[0, :, -1, :].float().mean(0)  # heads-averaged attention of last position
        img_mass = float(v[pos].sum())
        heat = v[pos].reshape(gh, gw)
        att[str(hl)] = {"image_share": round(img_mass, 4),
                        "heat": [[round(float(x), 5) for x in row] for row in heat.cpu()]}
        rows[hl]["image_share"] = round(img_mass, 4)

    # summary
    pred_top1 = [r["top5"][0][0] == pred_str for r in rows]
    commit = n_layers
    for l in range(n_layers, -1, -1):
        if pred_top1[l]:
            commit = l
        else:
            break
    if not pred_top1[-1]:
        commit = None
    best_gold = min(range(len(rows)), key=lambda l: (rows[l]["gold_rank"], -rows[l]["p_gold"]))
    gold_top1_layers = [l for l, r in enumerate(rows) if r["top5"][0][0] == tok.decode([gold_id])]
    rec.update({
        "pred_token": pred_str, "gold_token": tok.decode([gold_id]), "n_layers": n_layers,
        "grid": [gh, gw], "layers": rows, "attention": att,
        "blank_pred": bans, "answer_changes_without_image": bans.strip().lower() != answer.strip().lower(),
        "summary": {
            "commit_layer": commit, "best_gold_layer": best_gold, "best_gold_rank": rows[best_gold]["gold_rank"],
            "gold_top1_layers": gold_top1_layers,
            "max_blank_divergence": max(div), "divergence_peak_layer": div.index(max(div)),
            "final_p_pred": rows[-1]["p_pred"], "final_p_gold": rows[-1]["p_gold"],
        },
    })
    return rec


def pick_items(families: list[str], per_family: int):
    items = read_dataset(DATA)
    chosen, seen = [], {}
    for it in items:
        if it.family in families and seen.get(it.family, 0) < per_family:
            seen[it.family] = seen.get(it.family, 0) + 1
            chosen.append(it)
    return chosen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-family", type=int, default=6)
    ap.add_argument("--families", default="spot,impossible,scale,boltcircle")
    ap.add_argument("--ids", default="", help="comma-separated item ids (overrides families)")
    a = ap.parse_args()
    items = pick_items(a.families.split(","), a.per_family)
    if a.ids:
        want = set(a.ids.split(","))
        items = [i for i in read_dataset(DATA) if i.id in want]
    OUT.mkdir(parents=True, exist_ok=True)
    log(f"loading {MODEL_ID} (4-bit) ...")
    model, proc = load()
    log(f"loaded; {len(items)} items; GPU {torch.cuda.memory_allocated() / 1e9:.1f} GB")
    index = json.loads((OUT / "index.json").read_text()) if (OUT / "index.json").exists() else {}
    for n, it in enumerate(items, 1):
        if it.id in index and "summary" in index[it.id]:
            continue
        t0 = time.time()
        real = Image.open(DATA / it.image).convert("RGB")
        blank = Image.new("RGB", real.size, "white")
        try:
            rec = trace_item(model, proc, it, real, blank)
        except Exception as e:  # noqa: BLE001
            log(f"{n}/{len(items)} {it.id} FAILED {e!r}"[:300])
            torch.cuda.empty_cache()
            continue
        (OUT / f"{it.id}.json").write_text(json.dumps(rec))
        s = rec.get("summary", {})
        index[it.id] = {"family": it.family, "gold": rec["gold"], "pred": rec["pred"], "correct": rec["correct"],
                        "blank_pred": rec.get("blank_pred"), "summary": s}
        (OUT / "index.json").write_text(json.dumps(index, indent=1))
        log(f"{n}/{len(items)} {it.id} gold={rec['gold']} pred={rec['pred']} ok={rec['correct']} "
            f"commit_layer={s.get('commit_layer')} blank_pred={rec.get('blank_pred')} ({time.time() - t0:.1f}s)")
        torch.cuda.empty_cache()
    log("DONE")


if __name__ == "__main__":
    main()
