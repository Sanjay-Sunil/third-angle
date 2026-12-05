"""Before/after report for the bolt-circle "coaching" experiment: does showing a model four
worked examples of a counting method (thirdangle.teach) close the gap on the family it does
worst on?

Compares mode="image" (baseline, runs/v4.jsonl) against mode="teach" (runs/teach_boltcircle.jsonl)
on the *same* items per model, and separately reports a contamination check: how often a coached
answer equals one of the four teaching examples' own answers (75, 84, 123, 83) rather than the
item's own gold count, which would mean the model latched onto an example instead of applying
the method.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .eval.score import load, summarize, wilson  # noqa: E402
from .report import INK, INK2, MUTED, NICE, SURFACE, _color_map, _style, nice  # noqa: E402
from .teach import build_set  # noqa: E402


def compare(baseline_path: Path, teach_path: Path, family: str = "boltcircle") -> dict:
    base = [r for r in load(baseline_path) if r["family"] == family and r["mode"] == "image"]
    teach = load(teach_path)
    teach_ids = {r["item"] for r in teach}
    base = [r for r in base if r["item"] in teach_ids]  # same items only, for a fair before/after
    before = summarize(base, ("model",))
    after = summarize(teach, ("model",))
    examples = build_set(Path("runs/_teach_check"))
    example_answers = {e.answer for e in examples}
    contamination = {}
    for m in {r["model"] for r in teach}:
        rs = [r for r in teach if r["model"] == m and not r.get("error") and r["pred"] is not None]
        wrong = [r for r in rs if not r["correct"]]
        hits = sum(1 for r in wrong if int(r["pred"]) in example_answers)
        contamination[m] = {"wrong": len(wrong), "equals_an_example_answer": hits,
                             "share": hits / len(wrong) if wrong else None}
    return {"before": before, "after": after, "contamination": contamination,
            "n_items": len(teach_ids), "example_answers": sorted(example_answers)}


def chart(result: dict, path: Path) -> None:
    before = {r["model"]: r for r in result["before"]}
    after = {r["model"]: r for r in result["after"]}
    models = sorted(set(before) & set(after))
    if not models:
        return
    cmap, _ = _color_map(models)
    fig, ax = plt.subplots(figsize=(1.8 * len(models) + 2, 4.0), facecolor=SURFACE)
    _style(ax)
    xticks, xlabels = [], []
    for i, m in enumerate(models):
        for j, (label, rows) in enumerate((("baseline", before), ("coached", after))):
            r = rows[m]
            x = i * 2.6 + j
            alpha = 0.45 if label == "baseline" else 1.0
            ax.bar(x, r["acc"] or 0, 0.85, color=cmap[m], alpha=alpha)
            if r["acc"] is not None:
                ax.errorbar(x, r["acc"], yerr=[[r["acc"] - r["ci_lo"]], [r["ci_hi"] - r["acc"]]], color=MUTED,
                            linewidth=1, capsize=4, capthick=1)
                ax.text(x, r["ci_hi"] + 0.02, f"{r['acc']:.0%}\n(n={r['n']})", ha="center", fontsize=7.5,
                        color=INK2)
            xticks.append(x)
            xlabels.append(label)
        ax.text(i * 2.6 + 0.5, -0.22, nice(m), ha="center", fontsize=9, color=INK, fontweight="bold")
    ax.set_xticks(xticks)
    ax.set_xticklabels(xlabels, fontsize=8, color=INK2)
    ax.set_ylim(0, 1.15)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_ylabel("Bolt-circle accuracy", color=INK2, fontsize=9)
    ax.set_title("Baseline vs. coached (4 worked examples before the question)", fontsize=11, color=INK, loc="left")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)


def main(baseline: str = "runs/v4.jsonl", teach: str = "runs/teach_boltcircle.jsonl",
          out: str = "docs/results/v4/teach_boltcircle") -> dict:
    result = compare(Path(baseline), Path(teach))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    chart(result, out.with_suffix(".png"))
    out.with_suffix(".json").write_text(json.dumps(result, indent=1))
    return result


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
