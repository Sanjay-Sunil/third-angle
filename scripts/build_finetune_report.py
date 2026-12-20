"""Build the visual fine-tune report (self-contained HTML) from finetuning/results/qwen3.5-4b/.
    python scripts/build_finetune_report.py   ->  docs/results/finetune/report.html  (+ /tmp copy without wrapper for publishing)
"""
import gzip, json, statistics as st
from pathlib import Path
R = Path("finetuning/results/qwen3.5-4b")
sc = json.loads((R / "scores.json").read_text()); pr = json.loads((R / "probes.json").read_text())
wd = json.loads((R / "weight_delta.json").read_text()); tl = json.loads((R / "train_loss.json").read_text())
rows = [json.loads(l) for l in gzip.open(R / "per_item.jsonl.gz", "rt")]
t2 = {m: [r for r in rows if r["model"] == m and r["set"] == "t2_chain"] for m in ("base", "tuned")}
gold = {r["id"]: int(r["gold"]) for r in t2["tuned"]}
lvl = {r["id"]: r["level"] for r in t2["tuned"]}
def pts(rs, blank=False):
    out = []
    for r in rs:
        if r["pred"] is not None and r["pred"].lstrip("-").isdigit():
            g = gold[r["id"][3:]] if blank else int(r["gold"])
            out.append([g, int(r["pred"]), lvl.get(r["id"][3:] if blank else r["id"], 1)])
    return out
base_p, tuned_p = pts(t2["base"]), pts(t2["tuned"])
blank_rows = [r for r in rows if r["model"] == "tuned" and r["set"] == "t4_blank" and r["id"].startswith("t2-") and r["id"][3:] in gold]
blank_p = pts(blank_rows, blank=True)
g = [gold[i] for i in gold]; mg = st.mean(g)
def mae(p): return round(st.mean(abs(a - b) for a, b, _ in p), 1)
base_unparsed = sum(r["pred"] is None for r in t2["base"])
def corr(p):
    x = [a for a, b, _ in p]; y = [b for a, b, _ in p]; mx, my = st.mean(x), st.mean(y)
    return round(sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sum((a - mx) ** 2 for a in x) ** .5 * sum((b - my) ** 2 for b in y) ** .5), 2)
layers = {k: [r["mae"] for r in pr[w][k]] for w in ("base", "tuned") for k in ("P1_T2", "PT_T2") for _ in [0]} if False else \
         {f"{w}_{k}": [r["mae"] for r in pr[w][k]] for w in ("base", "tuned") for k in ("P1_T2", "PT_T2")}
wl = {int(l): round(sum(v.values()) / len(v), 5) for l, v in wd.items()}
t3b = [r for r in rows if r["model"] == "base" and r["set"] == "t3_chain"]; t1b = [r for r in rows if r["model"] == "base" and r["set"] == "t1_chain"]
D = {"diag": json.loads((R / "diagnose.json").read_text()), "scores": sc, "base_pts": base_p, "tuned_pts": tuned_p, "blank_pts": blank_p, "base_unparsed": base_unparsed,
     "mae": {"base": mae(base_p), "tuned": mae(tuned_p), "blank": mae(blank_p), "guess_mean": round(st.mean(abs(mg - x) for x in g), 1)},
     "corr": {"tuned": corr(tuned_p), "blank": corr(blank_p)}, "layers": layers, "weight_by_layer": [wl[i] for i in sorted(wl)],
     "loss": [[t["step"], t["loss"]] for t in tl], "val": [[t["step"], t["val_loss"]] for t in tl if "val_loss" in t],
     "t3_base_unparsed": sum(r["pred"] is None for r in t3b), "t1_base_unparsed": sum(r["pred"] is None for r in t1b)}
html = Path("scripts/finetune_report_template.html").read_text().replace("/*DATA*/null", json.dumps(D, separators=(",", ":")))
out = Path("docs/results/finetune"); out.mkdir(parents=True, exist_ok=True)
(out / "report.html").write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    + html.replace('<div class="wrap">', '</head><body><div class="wrap">', 1) + "</body></html>")
Path("/tmp/claude-1000").mkdir(exist_ok=True); Path("/tmp/claude-1000/finetune_report_artifact.html").write_text(html)
print("ok", len(html) // 1024, "KB;", {k: D["mae"][k] for k in D["mae"]}, D["corr"], "n points", len(base_p), len(tuned_p), len(blank_p))
