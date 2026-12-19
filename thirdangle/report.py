"""Build out/report: charts (PNG) + a self-contained HTML report with tables and a failure gallery."""
from __future__ import annotations

import base64
import html
import json
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .eval.score import consistency, load, summarize, wilson  # noqa: E402
from .items import read_dataset  # noqa: E402

# Validated default categorical palette (dataviz reference instance), fixed order.
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
INK, INK2, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e6e5e1", "#fcfcfb"
MODEL_ORDER = ["claude:haiku", "claude:sonnet", "claude:opus", "codex:default", "gemini:default"]
CHANCE = {"mirror": 0.5, "match": 0.25, "count": None, "section": 0.25, "assembly": 0.25, "boltcircle": None,
          "routing": None, "spot": 1 / 3, "scale": 0.25, "impossible": 0.5,
          # chance changes with the level (options or ports vary), select-all or integer answers: no single line
          "depth": None, "shadow": None, "laser": None, "rowshift": None, "uniqueshape": None}
FAMILY_TITLE = {"mirror": "Mirror or rotation (F3)", "match": "Views to isometric (F2)", "count": "Count from three views (F1)",
                "section": "Section view A-A (F4)", "assembly": "Assembly fit (F5)", "boltcircle": "Bolt circle (F6)",
                "routing": "Pipe routing (F7)", "spot": "Spot the error (F8)", "scale": "Scale reading (F9)",
                "impossible": "Impossible figure (F10)", "depth": "Depth order (F11)", "shadow": "Shadow match (F12)",
                "laser": "Laser and mirrors (F13)", "rowshift": "Row shift (F14)", "uniqueshape": "Unique shapes (F15)"}


NICE = {"agy:gemini-4-hydrogen-medium": "Gemini 4 Hydrogen", "codex:gpt-6-luna": "GPT-6 Luna",
        "claude:haiku": "Claude Haiku", "claude:sonnet": "Claude Sonnet", "claude:opus": "Claude Opus"}


def nice(m: str) -> str:
    return NICE.get(m, m)


def _color_map(models):
    ordered = [m for m in MODEL_ORDER if m in models] + sorted(m for m in models if m not in MODEL_ORDER)
    return {m: SERIES[i % len(SERIES)] for i, m in enumerate(ordered)}, ordered


def _style(ax):
    ax.set_facecolor(SURFACE)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def chart_levels(rows, human_rows, path: Path):
    img = [r for r in rows if r["mode"] == "image"]
    fams = [f for f in FAMILY_TITLE if any(r["family"] == f for r in img)]
    models = sorted({r["model"] for r in img})
    cmap, ordered = _color_map(models)
    ncol = min(len(fams), 5)
    nrow = -(-len(fams) // ncol)
    fig, grid = plt.subplots(nrow, ncol, figsize=(4.2 * ncol, 3.6 * nrow), sharey=True, facecolor=SURFACE,
                             squeeze=False)
    axes = [a for row in grid for a in row]
    for a in axes[len(fams):]:
        a.set_visible(False)
    for ax, fam in zip(axes, fams):
        _style(ax)
        for i, m in enumerate(ordered):
            pts = sorted(((r["level"], r) for r in img if r["family"] == fam and r["model"] == m
                          and r["acc"] is not None), key=lambda t: t[0])
            if not pts:
                continue
            xs = [p[0] + (i - (len(ordered) - 1) / 2) * 0.07 for p in pts]
            ys = [p[1]["acc"] for p in pts]
            lo = [max(0.0, p[1]["acc"] - p[1]["ci_lo"]) for p in pts]
            hi = [max(0.0, p[1]["ci_hi"] - p[1]["acc"]) for p in pts]
            ax.errorbar(xs, ys, yerr=[lo, hi], color=cmap[m], linewidth=2, marker="o", markersize=6,
                        capsize=3, elinewidth=0.8, label=nice(m))
        hs = sorted(((r["level"], r) for r in human_rows if r["family"] == fam and r["level"] != "all"),
                    key=lambda t: t[0])
        if hs:
            ax.plot([h[0] for h in hs], [h[1]["acc"] for h in hs], color=INK, linewidth=2, linestyle="--",
                    marker="s", markersize=6, label="Humans")
        if CHANCE.get(fam):
            ax.axhline(CHANCE[fam], color=MUTED, linewidth=1, linestyle=":")
            ax.text(0.6, CHANCE[fam] + 0.02, "chance", color=MUTED, fontsize=8)
        ax.set_title(FAMILY_TITLE[fam], fontsize=11, color=INK, loc="left")
        levels = sorted({r["level"] for r in img if r["family"] == fam})
        ax.set_xticks(levels)
        ax.set_xlabel("Difficulty level", color=INK2, fontsize=9)
        ax.set_ylim(0, 1.05)
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    axes[0].set_ylabel("Accuracy (95% Wilson CI)", color=INK2, fontsize=9)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(labels), frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)


def chart_families(overall, path: Path):
    """Accuracy per family pooled over levels, one bar per model, with 95% Wilson intervals."""
    fams = [f for f in FAMILY_TITLE if any(r["family"] == f for r in overall)]
    models = sorted({r["model"] for r in overall})
    cmap, ordered = _color_map(models)
    fig, ax = plt.subplots(figsize=(1.5 * len(fams) + 2, 3.8), facecolor=SURFACE)
    _style(ax)
    w = 0.8 / max(1, len(ordered))
    for i, m in enumerate(ordered):
        for j, fam in enumerate(fams):
            r = next((r for r in overall if r["model"] == m and r["family"] == fam and r["acc"] is not None), None)
            if not r:
                continue
            x = j + (i - (len(ordered) - 1) / 2) * w
            ax.bar(x, r["acc"], w * 0.9, color=cmap[m], label=nice(m) if j == 0 or not ax.containers else None)
            ax.errorbar(x, r["acc"], yerr=[[r["acc"] - r["ci_lo"]], [r["ci_hi"] - r["acc"]]], color=MUTED,
                        linewidth=1, capsize=4, capthick=1)
            ax.text(x, r["ci_hi"] + 0.02, f"{r['acc']:.0%}", ha="center", fontsize=7.5, color=INK2)
    for j, fam in enumerate(fams):
        if CHANCE.get(fam):
            ax.hlines(CHANCE[fam], j - 0.45, j + 0.45, color=MUTED, linewidth=1, linestyles=":")
    ax.set_xticks(range(len(fams)))
    ax.set_xticklabels([FAMILY_TITLE[f].rsplit(" (", 1)[0] for f in fams], fontsize=9)
    ax.set_ylim(0, 1.12)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_ylabel("Accuracy, all levels", color=INK2, fontsize=9)
    fig.text(0.01, 0.01, "Whiskers: 95% Wilson confidence interval (wide where few items were run, e.g. Opus n=4-8). "
             "Dotted line: chance.", fontsize=7.5, color=MUTED)
    handles, labels = ax.get_legend_handles_labels()
    seen = {}
    for h, lab in zip(handles, labels):
        seen.setdefault(lab, h)
    fig.legend(list(seen.values()), list(seen.keys()), loc="upper center", ncol=len(seen), frameon=False,
               fontsize=9, bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=(0, 0.04, 1, 0.9))
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)


def chart_modes(records, path: Path) -> bool:
    """Image vs text-only vs blind accuracy, per model, for families that have controls."""
    groups = defaultdict(list)
    for r in records:
        if not r.get("error"):
            groups[(r["model"], r["mode"])].append(r["correct"])
    modes = [m for m in ("image", "text", "blind") if any(k[1] == m for k in groups)]
    if len(modes) < 2:
        return False
    models = sorted({k[0] for k in groups if k[1] != "image"})
    cmap, ordered = _color_map(models)
    fig, ax = plt.subplots(figsize=(6.4, 3.4), facecolor=SURFACE)
    _style(ax)
    width = 0.8 / len(modes)
    shades = {"image": 1.0, "text": 0.62, "blind": 0.32}
    for j, mode in enumerate(modes):
        for i, m in enumerate(ordered):
            v = groups.get((m, mode))
            if not v:
                continue
            acc = sum(v) / len(v)
            lo, hi = wilson(sum(v), len(v))
            x = i + (j - (len(modes) - 1) / 2) * width
            ax.bar(x, acc, width * 0.92, color=cmap[m], alpha=shades[mode], edgecolor=SURFACE, linewidth=2)
            ax.errorbar(x, acc, yerr=[[max(0.0, acc - lo)], [max(0.0, hi - acc)]], color=INK2, linewidth=1, capsize=0)
            ax.text(x, 0.02, mode, rotation=90, color=INK if mode != "image" else "white", fontsize=8,
                    ha="center", va="bottom")
    ax.set_xticks(range(len(ordered)))
    ax.set_xticklabels([nice(m) for m in ordered])
    ax.set_ylim(0, 1.05)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_title("Same tasks: drawing vs geometry as text vs no image", fontsize=11, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)
    return True


def chart_calibration(records, path: Path):
    img = [r for r in records if r["mode"] == "image" and r.get("confidence") is not None and not r.get("error")]
    by = defaultdict(list)
    for r in img:
        by[r["model"]].append(r)
    cmap, ordered = _color_map(list(by))
    fig, ax = plt.subplots(figsize=(4.4, 4.0), facecolor=SURFACE)
    _style(ax)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.plot([0, 1], [0, 1], color=MUTED, linewidth=1, linestyle=":")
    ax.text(0.62, 0.55, "perfectly calibrated", color=MUTED, fontsize=8, rotation=38)
    for m in ordered:
        rs = by[m]
        conf = sum(r["confidence"] for r in rs) / len(rs) / 100
        acc = sum(r["correct"] for r in rs) / len(rs)
        ax.scatter([conf], [acc], s=70, color=cmap[m], edgecolor=SURFACE, linewidth=2, zorder=3)
        ax.annotate(nice(m), (conf, acc), xytext=(6, -12), textcoords="offset points",
                    fontsize=9, color=INK)
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xlabel("Mean stated confidence", color=INK2, fontsize=9)
    ax.set_ylabel("Actual accuracy", color=INK2, fontsize=9)
    ax.set_title("Below the line = overconfident", fontsize=11, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)


def chart_medium(records, item_medium: dict, path: Path) -> bool:
    """Accuracy by medium (clean / photocopy / phone photo), one bar group per model.

    item_medium maps a v4m item id to its medium ("clean", "photocopy" or "photo"), since the
    run records themselves only carry the item id.
    """
    rs = [r for r in records if not r.get("error") and r["item"] in item_medium]
    if not rs:
        return False
    media = ["clean", "photocopy", "photo"]
    models = sorted({r["model"] for r in rs})
    cmap, ordered = _color_map(models)
    fig, ax = plt.subplots(figsize=(2.4 * len(ordered) + 2, 3.9), facecolor=SURFACE)
    _style(ax)
    for i, m in enumerate(ordered):
        for j, medium in enumerate(media):
            group = [r for r in rs if r["model"] == m and item_medium[r["item"]] == medium]
            if not group:
                continue
            acc = sum(r["correct"] for r in group) / len(group)
            lo, hi = wilson(sum(r["correct"] for r in group), len(group))
            x = i * 4.2 + j
            ax.bar(x, acc, 0.85, color=cmap[m], alpha=1.0 - j * 0.3)
            ax.errorbar(x, acc, yerr=[[acc - lo], [hi - acc]], color=MUTED, linewidth=1, capsize=4)
            ax.text(x, hi + 0.02, f"{acc:.0%}\n(n={len(group)})", ha="center", fontsize=7.5, color=INK2)
            ax.text(x, -0.07, medium, ha="center", fontsize=8, color=INK2)
        ax.text(i * 4.2 + 1, -0.22, nice(m), ha="center", fontsize=9, color=INK, fontweight="bold")
    ax.set_xticks([])
    ax.set_ylim(0, 1.15)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_ylabel("Accuracy", color=INK2, fontsize=9)
    ax.set_title("Medium dial: clean vs. photocopy vs. phone photo", fontsize=11, color=INK, loc="left")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)
    return True


def _img_tag(path: Path, alt: str, width: str = "100%") -> str:
    data = base64.b64encode(Path(path).read_bytes()).decode()
    return f'<img alt="{html.escape(alt)}" style="max-width:{width}" src="data:image/png;base64,{data}">'


def _table(rows, cols, fmt=None) -> str:
    fmt = fmt or {}
    head = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
    body = []
    for r in rows:
        cells = []
        for c in cols:
            v = r.get(c)
            if c in fmt and v is not None:
                v = fmt[c](v)
            elif isinstance(v, float):
                v = f"{v:.2f}"
            cells.append(f"<td>{html.escape('' if v is None else str(v))}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def chart_breakpoints(results: list[dict], path: Path) -> bool:
    """Accuracy as one dial rises (breaking-point searches), one line per model."""
    if not results:
        return False
    cmap, _ = _color_map(sorted({r["model"] for r in results}))
    fig, ax = plt.subplots(figsize=(6, 3.4), facecolor=SURFACE)
    _style(ax)
    for r in results:
        st = [s for s in r["steps"] if s["acc"] is not None]
        ax.errorbar([s["value"] for s in st], [s["acc"] for s in st],
                    yerr=[[s["acc"] - s["ci"][0] for s in st], [s["ci"][1] - s["acc"] for s in st]],
                    color=cmap[r["model"]], linewidth=2, marker="o", capsize=4, elinewidth=1,
                    label=f"{nice(r['model'])} ({r['family']})")
    ax.set_xlabel(f"{results[0]['dial']} (dial)", color=INK2, fontsize=9)
    ax.set_ylabel("Accuracy (95% CI)", color=INK2, fontsize=9)
    ax.set_ylim(0, 1.05)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)
    return True


def build(dataset: Path, runs: list[Path], out_dir: Path, gates: dict | None = None,
          human: list[dict] | None = None, breakpoints: list[dict] | None = None,
          medium_dataset: Path | None = None, medium_runs: list[Path] | None = None) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    records = [r for p in runs for r in load(p)]
    items = {i.id: i for i in read_dataset(dataset)}
    human = human or []
    has_medium = False
    if medium_dataset and medium_runs:
        medium_records = [r for p in medium_runs for r in load(p)]
        item_medium = {i.id: (i.dials.get("medium") or "clean") for i in read_dataset(medium_dataset)}
        has_medium = chart_medium(medium_records, item_medium, out_dir / "medium.png")
    rows = summarize(records, ("model", "mode", "family", "level"))
    chart_levels(rows, human, out_dir / "accuracy_by_level.png")
    has_modes = chart_modes(records, out_dir / "modes.png")
    chart_calibration(records, out_dir / "calibration.png")

    overall = summarize([r for r in records if r["mode"] == "image"], ("model", "family"))
    chart_families(overall, out_dir / "accuracy_by_family.png")
    has_bp = chart_breakpoints(breakpoints or [], out_dir / "breakpoints.png")
    from .eval.score import prior_pull
    pull = prior_pull(records)
    pull_rows = [{"model": m, **v} for m, v in pull.items()]
    pct = {"acc": lambda v: f"{v:.0%}", "baseline_acc": lambda v: f"{v:.0%}", "ci_lo": lambda v: f"{v:.0%}", "ci_hi": lambda v: f"{v:.0%}",
           "ece": lambda v: f"{v:.2f}", "cost_usd": lambda v: f"${v:.2f}"}
    # failure gallery: items most models got wrong in image mode
    wrong = defaultdict(list)
    for r in records:
        if r["mode"] == "image" and not r.get("error"):
            wrong[r["item"]].append(r)
    worst = sorted(wrong.items(), key=lambda kv: -sum(not x["correct"] for x in kv[1]))[:8]
    gallery = []
    for iid, rs in worst:
        it = items.get(iid)
        if not it or all(x["correct"] for x in rs):
            continue
        answers = "; ".join(f"{x['model'].split(':')[-1]}: {x['pred']} ({x['confidence']}%)" for x in rs)
        gallery.append(f"<figure>{_img_tag(Path(dataset) / it.image, it.id, '520px')}<figcaption><b>{it.id}</b>"
                       f" - correct answer <b>{html.escape(it.answer)}</b>. Models: {html.escape(answers)}</figcaption></figure>")
    cons = consistency(records)
    gate_html = ""
    if gates:
        g = gates["gates"]
        fi = gates["fault_injection"]
        gate_html = (f"<p>{g['passed']} of {g['items']} items pass every model-free gate; dataset-level failures: "
                     f"{len(g['dataset_failures'])}. Fault injection: " +
                     ", ".join(f"{k.replace('_', ' ')} caught {v['caught']}/{v['total']}" for k, v in fi.items()) + ".</p>")
    ns = sorted({r["n"] for r in overall if r["n"]})
    span = f"{ns[0]}" if len(ns) == 1 else f"{ns[0]} to {ns[-1]}" if ns else "few"
    n_sentence = f"each bar rests on {span} items, and fewer items means a wider whisker"
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Third Angle results</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
body{{font:15px/1.5 system-ui,sans-serif;color:{INK};background:#f9f9f7;margin:0}}main{{max-width:1000px;margin:auto;padding:16px}}
table{{border-collapse:collapse;margin:8px 0 20px;font-size:13px}}td,th{{border-bottom:1px solid #ddd;padding:4px 10px;text-align:left}}
img{{max-width:100%;background:white;border-radius:6px}}figure{{margin:16px 0}}figcaption{{font-size:13px;color:{INK2}}}
</style></head><body><main><h1>Third Angle: results</h1>
<p>Dataset: {len(items)} certified items. Model calls: {len(records)}. Total cost ${sum(r.get('cost_usd') or 0 for r in records):.2f}.</p>
<h2>Validity</h2>{gate_html}
<h2>Accuracy by family</h2>{_img_tag(out_dir / 'accuracy_by_family.png', 'accuracy by family')}
<p>The whisker on each bar is the 95% Wilson confidence interval: the range the true accuracy is likely in, given
the number of items run: {n_sentence}.</p>
<h2>Accuracy by difficulty</h2>{_img_tag(out_dir / 'accuracy_by_level.png', 'accuracy by level')}
{_table(overall, ['model', 'family', 'n', 'acc', 'baseline_acc', 'ci_lo', 'ci_hi', 'confident_wrong', 'ece', 'cost_usd'], pct)}
{('<h2>Seeing vs reasoning</h2>' + _img_tag(out_dir / 'modes.png', 'modes')) if has_modes else ''}
{('<h2>Breaking point: accuracy as the dial rises</h2>' + _img_tag(out_dir / 'breakpoints.png', 'breakpoints', '600px')) if has_bp else ''}
{('<h2>Medium dial: clean vs. photocopy vs. phone photo</h2>' + _img_tag(out_dir / 'medium.png', 'medium dial', '640px')) if has_medium else ''}
{('<h2>Prior pull (bolt circle): are wrong counts round numbers?</h2>' + _table(pull_rows, ['model', 'wrong', 'round_share_wrong', 'round_share_truth', 'mean_signed_error', 'mean_abs_rel_error'], {'round_share_wrong': lambda v: f"{v:.0%}", 'round_share_truth': lambda v: f"{v:.0%}", 'mean_signed_error': lambda v: f"{v:+.1f}", 'mean_abs_rel_error': lambda v: f"{v:.1%}"})) if pull_rows else ''}
<h2>Calibration</h2>{_img_tag(out_dir / 'calibration.png', 'calibration', '480px')}
{('<p>Answer consistency across repeats: ' + ', '.join(f'{k}: {v:.0%}' for k, v in cons.items()) + '</p>') if cons else ''}
{('<h2>Humans</h2>' + _table(human, ['family', 'level', 'n', 'acc', 'ci_lo', 'ci_hi', 'median_seconds'], pct)) if human else ''}
<h2>Where models fail</h2>{''.join(gallery)}
<h2>All cells</h2>{_table(rows, ['model', 'mode', 'family', 'level', 'n', 'acc', 'baseline_acc', 'ci_lo', 'ci_hi', 'confident_wrong', 'ece'], pct)}
</main></body></html>"""
    path = out_dir / "index.html"
    path.write_text(page)
    (out_dir / "summary.json").write_text(json.dumps({"cells": rows, "overall": overall, "consistency": cons,
                                                      "human": human}, indent=1))
    return path
