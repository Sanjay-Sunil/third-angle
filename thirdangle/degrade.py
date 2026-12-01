"""Medium dial: re-shoot a clean drawing as a photocopy or a phone photo of a printout.

The geometry is untouched, so the answer is unchanged. Every effect is seeded, so
the same item always degrades to the same bytes (gates rebuild it).
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

MEDIA = ("clean", "photocopy", "photo")


def photocopy(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
    h, w = g.shape
    # slight rotation as if fed crooked
    ang = rng.uniform(-1.8, 1.8)
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
    g = cv2.warpAffine(g, M, (w, h), borderValue=255)
    # toner: darken lines, speckle, faint streaks
    g = np.where(g < 200, g * 0.6, g)
    g += rng.normal(0, 9, g.shape)
    speck = rng.random(g.shape) < 0.0015
    g[speck] = rng.uniform(40, 120, speck.sum())
    cols = rng.integers(0, w, 3)
    for c in cols:
        g[:, max(0, c - 1):c + 1] -= rng.uniform(10, 25)
    g = cv2.GaussianBlur(g, (3, 3), 0.6)
    g = np.clip(g, 0, 255).astype(np.uint8)
    return cv2.cvtColor(g, cv2.COLOR_GRAY2RGB)


def phone_photo(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    h, w = img.shape[:2]
    pad = int(0.08 * max(h, w))
    paper = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(250, 249, 245))
    H, W = paper.shape[:2]
    # desk background and a mild perspective tilt
    canvas_w, canvas_h = int(W * 1.12), int(H * 1.12)
    src = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
    j = lambda s: rng.uniform(-s, s)  # noqa: E731
    ox, oy = (canvas_w - W) / 2, (canvas_h - H) / 2
    k = 0.04
    dst = np.float32([[ox + j(k * W), oy + j(k * H)], [ox + W + j(k * W), oy + j(k * H)],
                      [ox + W + j(k * W), oy + H + j(k * H)], [ox + j(k * W), oy + H + j(k * H)]])
    M = cv2.getPerspectiveTransform(src, dst)
    desk = np.array([118, 104, 92], dtype=np.uint8)
    out = cv2.warpPerspective(paper, M, (canvas_w, canvas_h), borderValue=tuple(int(v) for v in desk))
    out = out.astype(np.float32)
    # uneven lighting + a soft glare blob
    yy, xx = np.mgrid[0:canvas_h, 0:canvas_w].astype(np.float32)
    gx, gy = rng.uniform(0.2, 0.8) * canvas_w, rng.uniform(0.2, 0.8) * canvas_h
    glare = np.exp(-(((xx - gx) / (0.25 * canvas_w)) ** 2 + ((yy - gy) / (0.25 * canvas_h)) ** 2))
    shade = 0.82 + 0.18 * (xx / canvas_w if rng.random() < 0.5 else 1 - yy / canvas_h)
    out = out * shade[..., None] + 55 * glare[..., None]
    out += rng.normal(0, 4, out.shape)
    out = cv2.GaussianBlur(np.clip(out, 0, 255).astype(np.uint8), (0, 0), rng.uniform(0.6, 1.1))
    ok, enc = cv2.imencode(".jpg", cv2.cvtColor(out, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, int(rng.integers(55, 75))])
    dec = cv2.imdecode(enc, cv2.IMREAD_COLOR)
    return cv2.cvtColor(dec, cv2.COLOR_BGR2RGB)


def apply(path: Path, medium: str, seed: int) -> None:
    """Degrade the PNG at path in place (lossless PNG container, lossy content for 'photo')."""
    if medium == "clean":
        return
    img = cv2.cvtColor(cv2.imread(str(path), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    rng = np.random.default_rng(seed ^ 0x5EED)
    out = photocopy(img, rng) if medium == "photocopy" else phone_photo(img, rng)
    cv2.imwrite(str(path), cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
