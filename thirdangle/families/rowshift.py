"""F14 Row shift: each row of a pixel picture was slid sideways with wrap-around; which pictures could be the result?

Targets pixel-exact comparison. The picture is a line of bitmap letters; every row of it may have been slid
sideways by its own amount (pixels that leave one side come back on the other). The reader must check each
row of each option for the same pattern of gaps and blocks, then give every option that passes (more than one
may). Wrong options each break one rule: a single pixel moved inside one row, or two rows exchanged.
Levels raise the width of the picture, the number of options and how subtle the wrong options are.
Certificate: the set of valid options found by two independent row tests (brute-force slides, and
minimum-rotation canonical form) equals the set found by re-reading every bitmap from the rendered pixels;
every wrong option fails both tests; all options differ; every valid option changes at least 4 rows.
Scoring is exact set match ("A,C").
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from .. import render
from ..items import Item, sha256_file

FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
}
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LEVELS = {
    1: {"letters": 3, "options": 4, "correct": (1, 1), "kinds": ("row_swap",), "px": (14, 11)},
    2: {"letters": 4, "options": 4, "correct": (1, 2), "kinds": ("pixel_moved", "row_swap"), "px": (12, 9)},
    3: {"letters": 5, "options": 5, "correct": (1, 3), "kinds": ("pixel_moved", "row_swap"), "px": (11, 8)},
    4: {"letters": 6, "options": 6, "correct": (2, 3), "kinds": ("pixel_moved",), "px": (10, 7)},
}
BG, FG, GAP = "#f6d5a8", "#2c3e9e", 2
MIN_CHANGED_ROWS = 4


# ---------------------------------------------------------------- the two row tests and the option test

def rot(row: str, k: int) -> str:
    """Slide a row right by k places, wrapping around."""
    k %= len(row)
    return row[-k:] + row[:-k] if k else row


def row_equivalent(a: str, b: str) -> bool:
    """Solver 1: is b some wrap-around slide of a? (try every slide)"""
    return len(a) == len(b) and any(rot(a, k) == b for k in range(len(a)))


def _canon(row: str) -> str:
    return min(rot(row, k) for k in range(len(row)))


def row_equivalent_canonical(a: str, b: str) -> bool:
    """Solver 2: same smallest rotation."""
    return len(a) == len(b) and _canon(a) == _canon(b)


def valid(original: list[str], option: list[str], test=row_equivalent) -> bool:
    return len(original) == len(option) and all(test(a, b) for a, b in zip(original, option))


# ---------------------------------------------------------------- generation helpers

def _bitmap(text: str) -> list[str]:
    return [".".join(FONT[ch][r] for ch in text) for r in range(7)]


def _slid(rows, rng):
    for _ in range(200):
        out = [rot(r, int(rng.integers(1, len(r)))) for r in rows]
        if sum(a != b for a, b in zip(rows, out)) >= MIN_CHANGED_ROWS:
            return out
    raise RuntimeError("could not slide enough rows")


def _pixel_moved(rows, rng):
    for _ in range(200):
        r = int(rng.integers(len(rows)))
        row = rows[r]
        w = len(row)
        cand = [i for i in range(w) if row[i] == "#" and row[(i + 1) % w] == "."]
        if not cand:
            continue
        i = int(rng.choice(cand))
        lst = list(row)
        lst[i], lst[(i + 1) % w] = ".", "#"
        out = list(rows)
        out[r] = "".join(lst)
        return out
    raise RuntimeError("no pixel to move")


def _row_swap(rows, rng):
    for _ in range(200):
        i, j = (int(x) for x in rng.choice(len(rows), size=2, replace=False))
        out = list(rows)
        out[i], out[j] = out[j], out[i]
        return out
    raise RuntimeError("no rows to swap")


def _panel(cv, rows, x0, y0, px, label=None, label_dx=0):
    w = len(rows[0])
    cv.add(f'<rect x="{x0 - 8}" y="{y0 - 8}" width="{w * px + 16}" height="{len(rows) * px + 16}" fill="{BG}"/>')
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == "#":
                cv.add(f'<rect x="{x0 + c * px}" y="{y0 + r * px}" width="{px}" height="{px}" fill="{FG}" '
                       f'stroke="{BG}" stroke-width="{GAP / 2}"/>')
    if label:
        cv.text(x0 - 8 + label_dx, y0 - 14, label, size=18, anchor="start", weight="bold")


def _read(img_arr, x0, y0, px, cols, nrows=7):
    rows = []
    for r in range(nrows):
        line = ""
        for c in range(cols):
            line += "#" if img_arr[y0 + r * px + px // 2, x0 + c * px + px // 2] < 128 else "."
        rows.append(line)
    return rows


def read_original(img: Image.Image, dials: dict) -> list[str]:
    lay = dials["layout"]
    return _read(np.asarray(img.convert("L")), lay["orig"][0], lay["orig"][1], lay["px_orig"], len(dials["original"][0]))


def read_option(img: Image.Image, dials: dict, k: int) -> list[str]:
    lay = dials["layout"]
    x, y = lay["options"][k]
    return _read(np.asarray(img.convert("L")), x, y, lay["px_opt"], len(dials["original"][0]))


def make(seed: int, level: int, out_dir: Path, idx: int) -> Item:
    rng = np.random.default_rng(seed)
    spec = LEVELS[level]
    n_opt = spec["options"]
    for _attempt in range(400):
        text = "".join(rng.choice(list(FONT), size=spec["letters"], replace=True))
        if len(set(text)) < spec["letters"] - 1:
            continue
        original = _bitmap(text)
        k_ok = int(rng.integers(spec["correct"][0], spec["correct"][1] + 1))
        try:
            good = [_slid(original, rng) for _ in range(k_ok)]
            bad, kinds = [], []
            for j in range(n_opt - k_ok):
                kind = spec["kinds"][j % len(spec["kinds"])]
                base = _slid(original, rng)
                bad.append(_pixel_moved(base, rng) if kind == "pixel_moved" else _row_swap(base, rng))
                kinds.append(kind)
        except RuntimeError:
            continue
        allo = good + bad
        if len({tuple(o) for o in allo}) != n_opt or tuple(original) in {tuple(o) for o in allo}:
            continue
        flags_b = [valid(original, o) or valid(original, o, row_equivalent_canonical) for o in bad]
        flags_g = [valid(original, o) and valid(original, o, row_equivalent_canonical) for o in good]
        if any(flags_b) or not all(flags_g):
            continue
        break
    else:
        raise RuntimeError(f"no row-shift item for seed {seed}")

    order = [int(i) for i in rng.permutation(n_opt)]
    shown = [allo[i] for i in order]
    is_good = [order[i] < k_ok for i in range(n_opt)]
    kinds_shown = [None if g else kinds[order[i] - k_ok] for i, g in enumerate(is_good)]
    letters = list(LETTERS[:n_opt])
    answer = ",".join(L for L, g in zip(letters, is_good) if g)

    cols = len(original[0])
    po, pp = spec["px"]
    pad, title_h = 30, 34
    orig_w, orig_h = cols * po, 7 * po
    opt_w, opt_h = cols * pp, 7 * pp
    ncol = 2
    nrow = (n_opt + 1) // 2
    gap = 34
    W = max(orig_w + 2 * pad + 16, ncol * opt_w + (ncol - 1) * gap + 2 * pad + 16)
    H = pad + title_h + orig_h + 40 + nrow * (opt_h + title_h + 16) + pad
    cv = render.Canvas(W, H)
    ox, oy = (W - orig_w) // 2, pad + title_h
    _panel(cv, original, ox, oy, po, "ORIGINAL")
    x_start = (W - (ncol * opt_w + (ncol - 1) * gap)) // 2
    opt_pos = []
    for k in range(n_opt):
        x = x_start + (k % ncol) * (opt_w + gap)
        y = oy + orig_h + 40 + title_h + (k // ncol) * (opt_h + title_h + 16)
        opt_pos.append((x, y))
        _panel(cv, shown[k], x, y, pp, letters[k])
    cv.text(18, H - 10, "SCAN-LINE DISPLAY - SAMPLE", size=11, anchor="start", fill="#333333")

    item_id = f"rowshift-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    cv.png(str(path))
    img = Image.open(path)

    dials = {"word": text, "original": original, "options_rows": shown, "distractor_kinds": [k for k in kinds_shown if k],
             "px": [po, pp], "correct": answer.count(",") + 1,
             "layout": {"orig": [ox, oy], "px_orig": po, "options": [list(p) for p in opt_pos], "px_opt": pp}}
    orig_px = read_original(img, dials)
    opts_px = [read_option(img, dials, k) for k in range(n_opt)]
    valid_px = [L for L, o in zip(letters, opts_px) if valid(orig_px, o) and valid(orig_px, o, row_equivalent_canonical)]
    valid_gen = [L for L, o in zip(letters, shown) if valid(original, o) and valid(original, o, row_equivalent_canonical)]
    changed = min(sum(a != b for a, b in zip(original, o)) for o, g in zip(shown, is_good) if g)
    q = ("The picture on top is the original. For each lettered picture, imagine sliding every row of the original "
         "sideways, each row by its own amount (a row can stay put or move any number of places); a pixel that "
         "slides off one side comes back in on the other side, and the rows keep their order. Which lettered "
         "pictures could be made from the original this way? More than one may be correct. Answer with the "
         "letters in alphabetical order separated by commas, for example A,C.")
    block = lambda rows: "\n".join(rows)  # noqa: E731
    text_only = ("ORIGINAL (7 rows, '#' = filled):\n" + block(original) + "\n" +
                 "\n".join(f"{L}:\n{block(o)}" for L, o in zip(letters, shown)) +
                 "\nEach row of the original may be slid sideways with wrap-around by its own amount. Which lettered "
                 "bitmaps could be made from the original this way? More than one may be correct. Answer with the "
                 "letters in alphabetical order separated by commas, for example A,C.")
    return Item(
        id=item_id, family="rowshift", level=level, seed=seed, question=q, answer=answer, answer_type="multi",
        options=letters, image=f"images/{item_id}.png", text_only=text_only, dials=dials,
        certificate={"valid_set": valid_gen, "valid_set_pixels": valid_px, "distractors_invalid_both_solvers": True,
                     "all_options_distinct": len({tuple(o) for o in shown}) == n_opt,
                     "min_changed_rows": int(changed)},
        image_sha256=sha256_file(path),
    )
