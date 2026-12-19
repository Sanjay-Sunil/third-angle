"""Slide figures from runs/layer_traces/*.json -> docs/results/layers/fig_*.png.

A: one item, probability of the right vs the emitted answer token at each layer (the "flip").
B: how much the picture changes the hidden state, per layer, by family (median over items).
C: where the right answer token ranks at each layer, by family (median over wrong items).
Usage: .venv/bin/python scripts/build_layer_figures.py [--item impossible-L1-0003]
"""
import argparse
import json
import statistics as st
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T = Path("runs/layer_traces")
OUT = Path("docs/results/layers")
COL = {"boltcircle": "#d1495b", "impossible": "#00798c", "scale": "#edae49", "spot": "#30638e"}


def load():
    return [json.loads(p.read_text()) for p in sorted(T.glob("*-L*.json"))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--item", default="impossible-L1-0003")
    a = ap.parse_args()
    data = load()
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False})

    d = json.loads((T / f"{a.item}.json").read_text())
    L = [r["layer"] for r in d["layers"]]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(L, [r["p_gold"] for r in d["layers"]], color="#00798c", lw=3, label=f"right answer {d['gold_token'].strip()!r}")
    ax.plot(L, [r["p_pred"] for r in d["layers"]], color="#d1495b", lw=3, label=f"emitted answer {d['pred_token'].strip()!r}")
    s = d["summary"]
    ax.axvline(s["best_gold_layer"], color="#00798c", ls=":", lw=1.5)
    ax.annotate(f"right token top-1\nat layer {s['best_gold_layer']}", (s["best_gold_layer"], 0.5), xytext=(s["best_gold_layer"] - 12, 0.55),
                arrowprops=dict(arrowstyle="->"))
    ax.annotate(f"overwritten by\nlayer {s['commit_layer']}", (s["commit_layer"], 0.7), xytext=(s["commit_layer"] - 9, 0.85),
                arrowprops=dict(arrowstyle="->"))
    ax.set(xlabel="layer", ylabel="probability (logit lens)", ylim=(0, 1), title=f"{a.item}: the model had it, then lost it")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout(); fig.savefig(OUT / "fig_flip.png", dpi=200); plt.close(fig)

    fams = sorted({r["family"] for r in data})
    fig, ax = plt.subplots(figsize=(9, 4.6))
    for f in fams:
        rows = [r for r in data if r["family"] == f]
        ys = [st.median(r["layers"][i]["blank_divergence"] for r in rows) for i in range(33)]
        ax.plot(range(33), ys, lw=3, color=COL.get(f), label=f"{f} (n={len(rows)})")
    ax.set(xlabel="layer", ylabel="hidden-state change vs blank picture", title="The picture changes the hidden state, but not always the answer")
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(OUT / "fig_picture_effect.png", dpi=200); plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.6))
    for f in fams:
        rows = [r for r in data if r["family"] == f and not r["correct"]]
        if not rows:
            continue
        ys = [st.median(r["layers"][i]["gold_rank"] for r in rows) for i in range(33)]
        ax.plot(range(33), ys, lw=3, color=COL.get(f), label=f"{f} wrong answers (n={len(rows)})")
    ax.set_yscale("log"); ax.invert_yaxis()
    ax.set(xlabel="layer", ylabel="rank of the right token (1 = top)", title="Where the right answer sits, layer by layer")
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(OUT / "fig_gold_rank.png", dpi=200); plt.close(fig)
    print("wrote", sorted(p.name for p in OUT.glob("fig_*.png")), "from", len(data), "traces")


if __name__ == "__main__":
    main()
