"""Controls for the layer probe: (1) total-ink baseline, (2) shuffled-label probe. CPU only."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, "scripts")
R = Path("runs/probe")
tr, va = np.load(R / "feats_train_700.npz"), np.load(R / "feats_val_700.npz")
ytr, yva = tr["y"].astype(float), va["y"].astype(float)


def ink(split):
    rows = json.loads(Path(f"data/probe/{split}.json").read_text())
    return np.array([[(np.asarray(Image.open(Path("data/probe") / split / r["image"]).convert("L")) < 128).mean()] for r in rows])


itr, iva = ink("train"), ink("val")
A = np.hstack([itr, np.ones_like(itr)]); w = np.linalg.lstsq(A, ytr, rcond=None)[0]
p = np.hstack([iva, np.ones_like(iva)]) @ w
base = np.abs(yva - ytr.mean()).mean()
print(f"baseline (guess mean) MAE {base:.2f}")
print(f"total-ink (1 number, linear) MAE {np.abs(p-yva).mean():.2f}  R2 {1-((p-yva)**2).sum()/((yva-yva.mean())**2).sum():.3f}  exact {(np.round(p)==yva).mean():.2f}")


def ridge(Xtr, y, Xte, alpha=1e3):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    a_, b_ = (Xtr - mu) / sd, (Xte - mu) / sd; ym = y.mean()
    c = np.linalg.solve(a_ @ a_.T + alpha * a_.shape[1] * 1e-3 * np.eye(len(a_)), y - ym)
    return b_ @ (a_.T @ c) + ym


rng = np.random.default_rng(0)
for kind, L in (("img", 0), ("last", 30)):
    X, Xv = tr[kind][:, L].astype(np.float32), va[kind][:, L].astype(np.float32)
    ys = rng.permutation(ytr); p = ridge(X, ys, Xv)
    print(f"shuffled labels, {kind} layer {L}: MAE {np.abs(p-yva).mean():.2f} (should be about the {base:.2f} baseline)")
