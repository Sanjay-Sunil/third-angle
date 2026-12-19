"""Test 3: activation patching on bolt circle. Does swapping a layer's hidden state change the count the model gives?

Pairs of probe-val drawings (A, B) with different tens digit of the hole count. Run A, but at layer L overwrite
  img  = the hidden states at the image-token positions   with B's
  last = the hidden state at the last position            with B's (sanity control: should transplant the answer late)
Measure, at the first answer-digit position, how far P(tens digit of B) rises from A's clean value.
If swapping the picture's states never moves the answer at any layer, later layers ignore the picture's information.
    .venv/bin/python scripts/layer_patch.py --pairs 20
Output: runs/probe/patch_results.json, runs/probe/patch.png
"""
import argparse, json, random, sys
from pathlib import Path
import numpy as np
import torch
from PIL import Image
sys.path.insert(0, ".")
from thirdangle.interp import layer_trace as lt  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--pairs", type=int, default=20); ap.add_argument("--step", type=int, default=2)
a = ap.parse_args()
out = Path("runs/probe"); out.mkdir(parents=True, exist_ok=True)


def main():
    from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16,
                           llm_int8_skip_modules=["lm_head", "visual"])
    model = AutoModelForImageTextToText.from_pretrained(lt.MODEL_ID, quantization_config=q, device_map="cuda").eval()
    proc = AutoProcessor.from_pretrained(lt.MODEL_ID, max_pixels=lt.MAX_PIXELS)
    tok = proc.tokenizer; tm = lt.text_model(model); img_id = model.config.image_token_id
    digit_ids = [sorted({tok.encode(s, add_special_tokens=False)[0] for s in (str(d), " " + str(d))}) for d in range(10)]
    rows = json.loads(Path("data/probe/val.json").read_text())
    rng = random.Random(0); pairs = []
    while len(pairs) < a.pairs:
        A, B = rng.sample(rows, 2)
        if A["gold"] // 10 != B["gold"] // 10 and abs(A["gold"] - B["gold"]) >= 10:
            pairs.append((A, B))

    def prep(r):
        inp = lt.build_inputs(proc, Image.open(Path("data/probe/val") / r["image"]).convert("RGB"), r["question"])
        gen, _ = lt.generate(model, proc, inp); k = lt.first_answer_token_index(tok, gen)
        return lt.extend(inp, gen[:k]) if k is not None else None

    def digit_probs(logits):
        p = torch.softmax(logits[0, -1].float(), -1)
        return np.array([float(p[ids].sum()) for ids in digit_ids])

    layers = list(range(1, 33, a.step)) + ([32] if (32 - 1) % a.step else [])
    res = {m: {L: [] for L in layers} for m in ("img", "last")}; ctrl = []
    for n, (A, B) in enumerate(pairs):
        ia, ib = prep(A), prep(B)
        if ia is None or ib is None or ia["input_ids"].shape != ib["input_ids"].shape:
            continue
        pos = (ia["input_ids"][0] == img_id).nonzero().flatten()
        with torch.no_grad():
            oa = model(**ia, output_hidden_states=True, use_cache=False); ob = model(**ib, output_hidden_states=True, use_cache=False)
        pa, pb = digit_probs(oa.logits), digit_probs(ob.logits)
        dA, dB = A["gold"] // 10, B["gold"] // 10
        ctrl.append({"A": A["gold"], "B": B["gold"], "argA": int(pa.argmax()), "argB": int(pb.argmax()), "pA_dB": float(pa[dB]), "pB_dB": float(pb[dB])})
        for L in layers:
            for mode in ("img", "last"):
                src = ob.hidden_states[L][0]

                def hook(_m, _i, o, src=src, mode=mode):
                    h = (o[0] if isinstance(o, tuple) else o).clone()
                    if mode == "img":
                        h[0, pos] = src[pos].to(h.dtype)
                    else:
                        h[0, -1] = src[-1].to(h.dtype)
                    return (h,) + tuple(o[1:]) if isinstance(o, tuple) else h
                hd = tm.layers[L - 1].register_forward_hook(hook)
                try:
                    with torch.no_grad():
                        pp = digit_probs(model(**ia, use_cache=False).logits)
                finally:
                    hd.remove()
                res[mode][L].append({"elig": int(pa.argmax() != pb.argmax()), "to_B_clean": int(pp.argmax() == pb.argmax()), "stays_A": int(pp.argmax() == pa.argmax())})
        print("pair", n + 1, "/", len(pairs), A["gold"], B["gold"], flush=True)
        torch.cuda.empty_cache()
    summ = {}
    for m, d in res.items():  # only pairs where the model's clean first digit differs between A and B can show a transplant
        summ[m] = {}
        for L, v in d.items():
            e = [r for r in v if r["elig"]]
            if e:
                summ[m][str(L)] = {"transplant": float(np.mean([r["to_B_clean"] for r in e])), "stays": float(np.mean([r["stays_A"] for r in e])), "n": len(e)}
    (out / "patch_results.json").write_text(json.dumps({"summary": summ, "control": ctrl}, indent=1))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4.6)); plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False})
    for m, col, lab in (("img", "#2c4a8a", "swap the picture's states (image tokens)"), ("last", "#c93d2c", "swap the answer position (control)")):
        Ls = sorted(int(k) for k in summ[m]); ax.plot(Ls, [summ[m][str(L)]["transplant"] for L in Ls], color=col, lw=3, label=lab)
    ax.axhline(0, color="grey", ls="--"); ax.set(xlabel="layer patched", ylabel="share of answers that become the other drawing's answer", ylim=(0, 1.02), title="Which layers still take the picture from the image tokens?")
    ax.legend(frameon=False); fig.tight_layout(); fig.savefig(out / "patch.png", dpi=200)


if __name__ == "__main__":
    main()
