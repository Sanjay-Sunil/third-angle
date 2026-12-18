"""Logit lens: decode every layer's hidden state (at the position about to generate the answer)
through the model's own final norm + unembedding, to see which layer first commits to "10" instead
of the true digit."""
from __future__ import annotations

import sys
import torch

sys.path.insert(0, "scripts")
from qwen_attention_case_study import load_model  # noqa: E402
from qwen_vl_utils import process_vision_info  # noqa: E402
from thirdangle.items import read_dataset  # noqa: E402
from pathlib import Path


def logit_lens(model, processor, image_path: str, question: str, true_first_digit: str):
    messages = [{"role": "user", "content": [{"type": "image", "image": image_path}, {"type": "text", "text": question}]}]
    text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    image_inputs, _ = process_vision_info(messages)
    inputs = processor(text=[text], images=image_inputs, videos=None, return_tensors="pt").to("cuda")

    with torch.no_grad():
        out = model(**inputs, output_hidden_states=True, use_cache=False)

    lm = model.model.language_model
    norm, lm_head = lm.norm, model.lm_head
    tok = processor.tokenizer
    true_id = tok.encode(true_first_digit, add_special_tokens=False)[0]
    one_id = tok.encode("1", add_special_tokens=False)[0]  # the leading digit of "10"

    n_layers = len(out.hidden_states) - 1  # hidden_states[0] is the embedding, not a layer output
    rows = []
    for layer in range(n_layers + 1):
        h = out.hidden_states[layer][0, -1]  # last prompt position
        with torch.no_grad():
            logits = lm_head(norm(h.unsqueeze(0)))[0].float()
        probs = torch.softmax(logits, dim=-1)
        top5 = torch.topk(probs, 5)
        top_toks = [(tok.decode([i]), round(p, 3)) for i, p in zip(top5.indices.tolist(), top5.values.tolist())]
        rows.append({"layer": layer, "top5": top_toks, "p_true_digit": round(probs[true_id].item(), 4),
                     "p_one": round(probs[one_id].item(), 4)})
    return rows


def main():
    model, processor = load_model()
    items = {i.id: i for i in read_dataset("data/pilot") if i.family == "count"}
    cases = [("count-L1-0000", "6"), ("count-L4-0002", "1")]  # gold 6 -> digit '6'; gold 15 -> leading digit '1'
    for item_id, true_digit in cases:
        it = items[item_id]
        img_path = str(Path("data/pilot") / it.image)
        rows = logit_lens(model, processor, img_path, it.question + "\n\nAnswer with a single integer.", true_digit)
        print(f"\n=== {item_id} gold={it.answer} true_first_digit={true_digit!r} ===")
        for r in rows:
            if r["layer"] % 4 == 0 or r["layer"] == rows[-1]["layer"]:
                print(f"  layer {r['layer']:>2}  p(true_digit)={r['p_true_digit']:.4f}  p('1')={r['p_one']:.4f}  "
                      f"top5={r['top5']}")


if __name__ == "__main__":
    main()
