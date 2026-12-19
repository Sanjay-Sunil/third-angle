"""Run a GPT-6 tier over the full suite with bounded parallelism, stopping new submissions the
moment any call's error looks like a usage-limit hit -- a few extra in-flight calls may land after
that (workers already running), but nothing like the hundreds burned through last time at full
concurrency with no checks. Safe to re-run: the Backend cache means already-succeeded items
resolve instantly, so a resumed run only pays for what didn't finish.

    python scripts/run_gpt_careful.py gpt-6-sol [--items data/v2,data/v3,data/v4] [--only <ids file>]
"""
from __future__ import annotations

import argparse
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from thirdangle.eval.backends import make_backend
from thirdangle.eval.run import build_prompt, parse
from thirdangle.items import read_dataset

STOP_PATTERNS = ("usage limit", "upgrade to pro", "purchase more credits")


def main(model: str, workers: int = 3, only_ids: set | None = None, out_path: str | None = None):
    be = make_backend(f"codex:{model}")
    out = Path(out_path or f"runs/full_gpt_{model.replace('-', '_')}.jsonl")
    items = []
    for data_dir in ["data/v2", "data/v3", "data/v4"]:
        base = Path(data_dir)
        for it in read_dataset(base):
            if only_ids is None or it.id in only_ids:
                items.append((it, base))
    print(f"{len(items)} items queued for {model}, {workers} workers")

    stop = threading.Event()
    done = 0
    write_lock = threading.Lock()

    def work(it, base):
        if stop.is_set():
            return None
        prompt, with_img = build_prompt(it, "image")
        img = base / it.image if with_img else None
        resp = be.ask(prompt, img)
        if resp.error and any(p in resp.error.lower() for p in STOP_PATTERNS):
            stop.set()
            print(f"\nSTOPPING: usage-limit error on {it.id}: {resp.error}")
            return None
        ans, conf = parse(resp.text, it)
        return {"item": it.id, "family": it.family, "level": it.level, "model": be.label, "mode": "image",
                "repeat": 0, "gold": it.answer, "pred": ans, "confidence": conf,
                "correct": ans is not None and ans == it.answer, "cost_usd": resp.cost_usd,
                "seconds": resp.seconds, "cached": resp.cached, "error": resp.error,
                "response": resp.text[-1500:]}

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(work, it, base) for it, base in items]
        for fut in as_completed(futs):
            rec = fut.result()
            if rec is None:
                continue
            with write_lock:
                with out.open("a") as f:
                    f.write(json.dumps(rec) + "\n")
            done += 1
            if done % 10 == 0:
                print(f"[{done}/{len(items)}]")

    if stop.is_set():
        print(f"\nStopped early. {done}/{len(items)} completed before/around the usage-limit hit.")
    else:
        print(f"\nFinished all items for {model}. {done} completed, wrote {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--only", help="path to a newline-delimited file of item ids to restrict to")
    ap.add_argument("--out")
    a = ap.parse_args()
    ids = set(Path(a.only).read_text().split()) if a.only else None
    main(a.model, a.workers, ids, a.out)
