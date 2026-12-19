"""Test 2b: ridge probe per layer. Can the TRUE hole count be read from the hidden states?

Fit on probe-train (300), report on probe-val (100): mean absolute error in holes, R^2, and exact-count accuracy,
against the baseline of always guessing the training mean. alpha is chosen by 5-fold CV on train only.
    .venv/bin/python scripts/layer_probe_fit.py --tag 700
"""
import argparse, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="700"); a = ap.parse_args()
R = Path("runs/probe")
tr, va = np.load(R / f"feats_train_{a.tag}.npz"), np.load(R / f"feats_val_{a.tag}.npz")
ytr, yva = tr["y"].astype(float), va["y"].astype(float)
ALPHAS = [1e-1, 1, 10, 100, 1e3, 1e4]


def ridge(Xtr, y, Xte, alpha):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    A, B = (Xtr - mu) / sd, (Xte - mu) / sd
    ym = y.mean()
    K = A @ A.T
    c = np.linalg.solve(K + alpha * A.shape[1] * np.eye(len(A)) * 1e-3, y - ym)
    return B @ (A.T @ c) + ym


def cv_alpha(X, y):
    idx = np.random.default_rng(0).permutation(len(y)); folds = np.array_split(idx, 5); best = (1e9, None)
    for al in ALPHAS:
        err = 0
        for f in folds:
            m = np.ones(len(y), bool); m[f] = False
            err += np.abs(ridge(X[m], y[m], X[f], al) - y[f]).sum()
        best = min(best, (err / len(y), al))
    return best[1]


res = {}
base_mae = float(np.abs(yva - ytr.mean()).mean())
for kind in ("img", "last"):
    rows = []
    for L in range(tr[kind].shape[1]):
        Xtr, Xva = tr[kind][:, L].astype(np.float32), va[kind][:, L].astype(np.float32)
        al = cv_alpha(Xtr, ytr); p = ridge(Xtr, ytr, Xva, al)
        mae = float(np.abs(p - yva).mean()); r2 = float(1 - ((p - yva) ** 2).sum() / ((yva - yva.mean()) ** 2).sum())
        rows.append({"layer": L, "alpha": al, "mae": round(mae, 2), "r2": round(r2, 3), "exact": round(float((np.round(p) == yva).mean()), 3)})
    res[kind] = rows
res["baseline_mae"] = round(base_mae, 2)
(R / f"probe_results_{a.tag}.json").write_text(json.dumps(res, indent=1))

fig, ax = plt.subplots(figsize=(9, 4.6))
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False})
for kind, col, lab in (("img", "#2c4a8a", "image tokens (is it in the picture?)"), ("last", "#c93d2c", "last position (what it answers from)")):
    ax.plot([r["layer"] for r in res[kind]], [r["mae"] for r in res[kind]], color=col, lw=3, label=lab)
ax.axhline(base_mae, color="grey", ls="--", label=f"guess the average ({base_mae:.1f})")
ax.set(xlabel="layer", ylabel="error in holes (lower = count is readable)", title="Can the true hole count be read from each layer?")
ax.legend(frameon=False); fig.tight_layout(); fig.savefig(R / f"probe_{a.tag}.png", dpi=200)
for kind in ("img", "last"):
    b = min(res[kind], key=lambda r: r["mae"]); print(kind, "best layer", b["layer"], "MAE", b["mae"], "R2", b["r2"], "exact", b["exact"], "| baseline MAE", res["baseline_mae"])
