"""Run models over a dataset in three modes and record every response.

Modes:
  image  - the normal task: image + question
  blind  - the question without the image (should land near chance)
  text   - the same task with geometry given as text (separates seeing from reasoning)
  blank  - the question with a plain white image of the same size as the real one, instead of
           no image at all (unlike blind) -- catches a model that answers from the question alone
           whenever *an* image is present, regardless of what's actually drawn in it.
"""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from ..items import Item, read_dataset
from .backends import make_backend

BLANK_DIR = Path(__file__).resolve().parents[2] / "runs" / "blank_images"


BREAKDOWN = (
    "\n\nBefore answering, break this question down into the smallest set of sub-questions you need "
    "to answer to solve it (what to read off the image, what to compute, what to compare). Answer each "
    "sub-question explicitly and briefly, in order, labelled Sub-Q1, Sub-Q2, etc. Then combine your "
    "sub-answers into the final answer."
)


def _blank_image_for(real_path: Path) -> Path:
    """A plain white PNG the same size as real_path, cached by filename (sizes repeat a lot)."""
    from PIL import Image

    BLANK_DIR.mkdir(parents=True, exist_ok=True)
    out = BLANK_DIR / real_path.name
    if not out.exists():
        w, h = Image.open(real_path).size
        Image.new("RGB", (w, h), "white").save(out)
    return out

FORMAT = ("\n\nThink it through, then end your reply with exactly one final line in this format:\n"
          "ANSWER: <your answer> | CONFIDENCE: <integer 0-100, your probability of being correct>")

DIRECT = ("\n\nDo not explain or reason step by step. Reply immediately with exactly one line:\n"
          "ANSWER: <your answer> | CONFIDENCE: <integer 0-100>")

BLIND_PREFIX = ("The image for this question is not available to you. Give your best guess anyway.\n\n")

DECOMPOSE = (
    "\n\nFirst transcribe what you see as three grids, one character per cell, '#' for a filled/covered cell and "
    "'.' for empty, one row of characters per line, rows listed top to bottom. Use exactly this layout, with each "
    "block on its own lines:\n\n"
    "FRONT:\n<grid rows>\n\nTOP:\n<grid rows>\n\nRIGHT:\n<grid rows>\n\n"
    "Then reason about how the three views combine into a cube count."
)

# Per-family decompose prompts for thirdangle.eval.diagnose's subtask-walkthrough chains. count's
# chain predates this registry (thirdangle.eval.certify_grade) and keeps its own prompt above;
# these two follow the same idea for boltcircle (quadrant counts) and scale (the one measured
# ratio) -- ask the model to state each chain step explicitly, in the exact labels
# thirdangle.eval.diagnose.CHAINS knows how to parse back out, before it gives a final answer.
DECOMPOSE_PROMPTS = {
    "boltcircle": (
        "\n\nFirst count one quarter at a time. Reading clockwise from the 3 o'clock position, state each "
        "quarter's count on its own line, exactly like this:\n\n"
        "QUADRANT 1 (3 o'clock to 6 o'clock): <integer>\n"
        "QUADRANT 2 (6 o'clock to 9 o'clock): <integer>\n"
        "QUADRANT 3 (9 o'clock to 12 o'clock): <integer>\n"
        "QUADRANT 4 (12 o'clock to 3 o'clock): <integer>\n\n"
        "Then add the four quadrant counts together for your final answer."
    ),
    "scale": (
        "\n\nFirst state, on its own line, how many times as long the asked-for span is compared to the given "
        "span, exactly like this: RATIO: <number> times. Then multiply that ratio by the given length in mm to "
        "get the asked length, and pick the closest option."
    ),
}


REWORDED = {
    # Same task, options in the opposite order and different wording (consistency probe).
    "mirror": ("Two pictures, A and B, each show a rigid object made of identical cubes glued face to face. "
               "Could B be a reflection of A (a mirror image that no turning can produce), or is B simply A "
               "rotated into a new position? Answer with exactly one word: mirror or same."),
    "match": ("Four isometric sketches (A, B, C, D) appear under a third-angle drawing that shows front, top and "
              "right-side views of one cube-built part (dashed lines mark hidden edges). Only one sketch is that "
              "part. Give its letter: A, B, C or D."),
    "section": ("Look at the cutting plane A-A on the drawing (arrows give the viewing direction). Pick the hatched "
                "shape A, B, C or D that is the true cross-section, oriented like the matching view. Give one letter."),
    "assembly": ("One of the four pieces A-D can be turned (not mirrored) to join the given piece into a complete "
                 "solid block with no gaps. Give the letter of that piece."),
    "count": ("Count the identical unit cubes in the part shown by this orthographic drawing (front, top and "
              "right-side views; dashed lines are hidden edges). No cube floats: each sits on the ground or on "
              "another cube. Reply with one integer."),
}


def build_prompt(item: Item, mode: str) -> tuple[str, bool]:
    if mode == "image":
        return item.question + FORMAT, True
    if mode == "direct":
        return item.question + DIRECT, True
    if mode == "reworded":
        if item.family not in REWORDED:
            raise ValueError(f"no reworded prompt written for family {item.family!r}")
        return REWORDED[item.family] + FORMAT, True
    if mode == "blind":
        return BLIND_PREFIX + item.question + FORMAT, False
    if mode == "text":
        if not item.text_only:
            raise ValueError("item has no text-only version")
        return item.text_only + FORMAT, False
    if mode == "decompose":
        if item.family == "count":
            return item.question + DECOMPOSE + FORMAT, True
        if item.family in DECOMPOSE_PROMPTS:
            return item.question + DECOMPOSE_PROMPTS[item.family] + FORMAT, True
        raise ValueError(f"decompose mode is not defined for family {item.family!r}")
    if mode == "blank":
        return item.question + FORMAT, True
    if mode == "blank_direct":  # matched control for "direct": same prompt, blank image
        return item.question + DIRECT, True
    if mode == "breakdown":
        return item.question + BREAKDOWN + FORMAT, True
    raise ValueError(mode)


_ANS = re.compile(r"ANSWER\s*[:：]\s*\**\s*([^|\n*]+?)\s*\**\s*(?:\||\n|$)", re.I)
_CONF = re.compile(r"CONFIDENCE\s*[:：]\s*\**\s*(\d{1,3})", re.I)


_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def _parse_int(raw: str) -> str | None:
    """The one whole number in an int answer, or None when it is ambiguous or not whole.

    "75", "75.0", "about 75", "~75 holes" -> "75". "1,200" -> "1200". Two different numbers
    ("75 or 76", "75-80"), a fraction ("7.5") or no number give None, so a hedge is never
    scored as if its first number were the answer.
    """
    nums = {float(x) for x in _NUM.findall(re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", raw))}
    if len(nums) != 1:
        return None
    v = nums.pop()
    return str(int(v)) if v == int(v) else None


def parse(text: str, item: Item) -> tuple[str | None, int | None]:
    """Extract (answer, confidence). Uses the LAST ANSWER line."""
    answers = _ANS.findall(text or "")
    confs = _CONF.findall(text or "")
    conf = min(100, int(confs[-1])) if confs else None
    if not answers:
        return None, conf
    raw = re.split(r"CONFIDENCE", answers[-1], maxsplit=1, flags=re.I)[0].strip().strip(".`'\"").strip()
    if item.answer_type == "int":
        return _parse_int(raw), conf
    if item.answer_type == "multi":
        # select-all: the distinct option letters named, sorted and comma-joined; words like "none" name nothing
        found = sorted(set(re.findall(r"\b([A-Z])\b", raw.upper())) & set(item.options))
        return (",".join(found) if found else None), conf
    if item.answer_type == "choice":
        letters = "".join(item.options) if item.options else "ABCD"
        m = re.search(rf"\b([{letters}])\b", raw.upper())
        return (m.group(1) if m else None), conf
    low = raw.lower()
    for opt in item.options:
        if re.search(rf"\b{re.escape(opt.lower())}\b", low):
            return opt, conf
    return None, conf


def run(dataset: Path, models: list[str], modes: list[str], out: Path, workers: int = 3,
        filter_fn=None, repeats: int = 1) -> Path:
    dataset = Path(dataset)
    items = read_dataset(dataset)
    if filter_fn:
        items = [i for i in items if filter_fn(i)]
    base = dataset if dataset.is_dir() else dataset.parent
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    jobs = []
    for spec in models:
        be = make_backend(spec)
        for mode in modes:
            for it in items:
                if mode == "text" and not it.text_only:
                    continue
                for r in range(repeats):
                    jobs.append((be, mode, it, r))

    def do(job):
        be, mode, it, r = job
        prompt, with_img = build_prompt(it, "image" if mode == "swap" else mode)
        if r:
            prompt += f"\n(attempt {r + 1})"
        img = base / it.image if with_img else None
        if mode == "swap":  # wrong-image control: another item of the same family and format
            pool = [o for o in items if o.family == it.family and o.answer_type == it.answer_type and o.id != it.id]
            img = base / pool[(items.index(it) * 7) % len(pool)].image if pool else img
        elif mode in ("blank", "blank_direct"):  # same question, plain white image instead of the real drawing
            img = _blank_image_for(base / it.image)
        resp = be.ask(prompt, img)
        ans, conf = parse(resp.text, it)
        return {"item": it.id, "family": it.family, "level": it.level, "model": be.label, "mode": mode,
                "repeat": r, "gold": it.answer, "pred": ans, "confidence": conf,
                "correct": ans is not None and ans == it.answer, "cost_usd": resp.cost_usd,
                "seconds": resp.seconds, "cached": resp.cached, "error": resp.error,
                "response": resp.text if mode in ("decompose", "breakdown") else resp.text[-1500:]}

    done = 0
    with out.open("a") as f, ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(do, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            f.write(json.dumps(rec) + "\n")
            f.flush()
            done += 1
            if done % 10 == 0 or done == len(jobs):
                print(f"[run] {done}/{len(jobs)}", flush=True)
    return out
