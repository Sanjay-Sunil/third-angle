"""Self-contained visual story page: docs/results/layers/story.html (real traces embedded, no network needed).
    .venv/bin/python scripts/build_layer_story.py
"""
import base64, io, json
from pathlib import Path
from PIL import Image

CASES = [("impossible-L1-0003", "Flipped at layer 28"), ("impossible-L1-0005", "Flipped at layer 27"),
         ("impossible-L2-0001", "Flipped at layer 28"), ("spot-L1-0003", "Right until the last layers"),
         ("boltcircle-L1-0000", "Never had it")]
T = Path("runs/layer_traces")


def norm(t):
    return t.strip().lower()


def case(cid):
    d = json.loads((T / f"{cid}.json").read_text())
    im = Image.open(d["image"]).convert("RGB"); im.thumbnail((520, 520))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=80)
    g, p = norm(d["gold_token"]), norm(d["pred_token"])
    layers = []
    for r in d["layers"]:
        top = [[t, round(pr, 4)] for t, pr in r["top5"]]
        layers.append({"top": top, "pg": round(r["p_gold"], 4), "pp": round(r["p_pred"], 4), "rank": r["gold_rank"],
                       "kind": "gold" if norm(top[0][0]) == g else ("pred" if norm(top[0][0]) == p else "other")})
    q = d["question"].split("Answer")[0].strip()
    return {"id": cid, "family": d["family"], "question": q, "gold": d["gold"], "pred": d["pred"], "goldTok": d["gold_token"].strip(),
            "predTok": d["pred_token"].strip(), "image": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(),
            "layers": layers, "commit": d["summary"]["commit_layer"], "bestGold": d["summary"]["best_gold_layer"],
            "bestRank": d["summary"]["best_gold_rank"]}


def main():
    data = [dict(case(c), label=l) for c, l in CASES]
    html = TEMPLATE.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    out = Path("docs/results/layers/story.html")
    out.write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                   + html.replace("<title>", "<title>", 1).replace("<div class=\"wrap\">", "</head><body><div class=\"wrap\">", 1) + "</body></html>")
    Path("/tmp/claude-1000/art/layer_story_artifact.html").write_text(html)  # publish skeleton adds the wrapper itself
    print(out, round(len(html) / 1024), "KB")


TEMPLATE = open("scripts/layer_story_template.html").read() if Path("scripts/layer_story_template.html").exists() else ""
if __name__ == "__main__":
    main()
