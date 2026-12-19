"""Join the behavioural stages (runs/local_hf/*.jsonl) with the layer traces (runs/layer_traces/) into one report.

Writes runs/local_hf/report.json and docs/LOCAL_MODEL_EXPLANATION.md.
Stage 1 blank gate | stage 2 chain grading (decompose) | stage 3 causal fix (true intermediate given as text) |
stage 4 layer evidence (where the answer locks in, whether the right token was ever on top).
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from thirdangle.eval import diagnose
from thirdangle.items import read_dataset

HF = Path("runs/local_hf")
TRACES = Path("runs/layer_traces")
OUT_MD = Path("docs/LOCAL_MODEL_EXPLANATION.md")


def load(path: Path):
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


def acc(rows):
    ok = [r for r in rows if not r["error"]]
    return (sum(r["correct"] for r in ok), len(ok)) if ok else (0, 0)


def frac(t):
    return f"{t[0]}/{t[1]}" if t[1] else "-"


def main():
    db = load(HF / "direct_blank.jsonl")
    text = load(HF / "text.jsonl")
    dec = load(HF / "decompose.jsonl")
    fam = defaultdict(lambda: defaultdict(list))
    for r in db:
        fam[r["family"]][r["mode"]].append(r)
    for r in text:
        fam[r["family"]]["text"].append(r)
    report = {"model": "Qwen/Qwen3.5-4B (4-bit, HF)", "families": {}, "chains": {}, "layers": {}}
    lines = ["# Why the open-weight model fails: behaviour + layers", "",
             "Model: Qwen3.5-4B, 4-bit, run in-process from Hugging Face weights (same weights as the layer traces).", "",
             "## Stages 1 and 3: blank gate and causal fix", "",
             "| Family | Real image | Blank image | Picture used? (gate, 5-pt drop) | True intermediate as text, no image |",
             "| --- | --- | --- | --- | --- |"]
    for f in sorted(fam):
        d, b, t = acc(fam[f]["direct"]), acc(fam[f]["blank_direct"]), acc(fam[f]["text"])
        gate = diagnose.blank_gate(d[0] / d[1] if d[1] else None, b[0] / b[1] if b[1] else None)
        report["families"][f] = {"direct": d, "blank": b, "text": t, "picture_used": gate}
        lines.append(f"| {f} | {frac(d)} | {frac(b)} | {'yes' if gate else 'no'} | {frac(t)} |")
    items = {i.id: i for i in read_dataset(Path("data/v4_chains"))}
    lines += ["", "## Stage 2: which step breaks (decompose, graded against the generator's own values)", ""]
    for f, chain in diagnose.CHAINS.items():
        grades = [diagnose.grade_record(items[r["item"]].text_only, r, chain)
                  for r in dec if r["family"] == f and not r["error"] and r["item"] in items]
        if not grades:
            continue
        cls = Counter(g["failure_class"] for g in grades)
        report["chains"][f] = dict(cls)
        lines.append(f"- **{f}** ({len(grades)} items): " + ", ".join(f"{k} {v}" for k, v in cls.most_common()))
    idx = json.loads((TRACES / "index.json").read_text()) if (TRACES / "index.json").exists() else {}
    lines += ["", "## Stage 4: layer evidence (32 layers, logit lens)", "",
              "| Family | Items | Right | Wrong where the right token was on top at some layer | Median lock-in layer of wrong answers |",
              "| --- | --- | --- | --- | --- |"]
    byf = defaultdict(list)
    for k, v in idx.items():
        byf[v["family"]].append((k, v))
    for f, xs in sorted(byf.items()):
        wrong = [v for _, v in xs if not v["correct"]]
        flipped = [v for v in wrong if v["summary"]["best_gold_rank"] == 1]
        commits = sorted(v["summary"]["commit_layer"] for v in wrong if v["summary"]["commit_layer"] is not None)
        med = commits[len(commits) // 2] if commits else "-"
        report["layers"][f] = {"n": len(xs), "wrong": len(wrong), "right_token_was_top": len(flipped), "median_commit": med}
        lines.append(f"| {f} | {len(xs)} | {len(xs) - len(wrong)} | {len(flipped)} of {len(wrong)} | {med} |")
    (HF / "report.json").write_text(json.dumps(report, indent=1))
    OUT_MD.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
