"""Matched blank-picture comparison across local open-weight models -> docs/LOCAL_MODEL_COMPARISON.md.

Reads runs/local_hf/direct_blank.jsonl (Qwen3.5-4B) and runs/local_hf_<name>/direct_blank.jsonl for the others.
Same 20 random items per family (seed 0), same prompt, real vs blank picture, greedy, 4-bit.
"""
import json
from collections import defaultdict
from pathlib import Path

MODELS = [("Qwen3.5-4B", "runs/local_hf"), ("Qwen3.5-2B", "runs/local_hf_Qwen3.5-2B"), ("Gemma-4-E2B", "runs/local_hf_gemma-4-E2B-it")]
FAMS = ["boltcircle", "impossible", "routing", "scale", "spot"]


def load(d):
    p = Path(d) / "direct_blank.jsonl"
    if not p.exists():
        return None
    rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    return rows if rows and not all(r["error"] for r in rows) else None


def main():
    res = {}
    for name, d in MODELS:
        rows = load(d)
        if rows is None:
            continue
        c = defaultdict(lambda: [0, 0]); err = 0
        for r in rows:
            if r["error"]:
                err += 1
                continue
            c[(r["family"], r["mode"])][1] += 1
            c[(r["family"], r["mode"])][0] += bool(r["correct"])
        res[name] = (c, err)
    L = ["# Local open-weight models: is the picture used? (matched blank control)", "",
         "20 random v4 items per family, same prompt, real picture vs a white picture, greedy decoding, 4-bit weights, run in-process from Hugging Face weights.",
         "Cell = correct/answered, real picture | blank picture. A family counts as 'picture used' only if real beats blank by at least 5 points (the project's blank gate).", "",
         "| Family | " + " | ".join(res) + " |", "| --- | " + " | ".join("---" for _ in res) + " |"]
    used = {m: [] for m in res}
    for f in FAMS:
        cells = []
        for m, (c, _) in res.items():
            d, b = c.get((f, "direct"), [0, 0]), c.get((f, "blank_direct"), [0, 0])
            gate = d[1] and b[1] and d[0] / d[1] - b[0] / b[1] >= 0.05
            if gate:
                used[m].append(f)
            cells.append(f"{d[0]}/{d[1]} │ {b[0]}/{b[1]}" + (" **used**" if gate else ""))
        L.append(f"| {f} | " + " | ".join(cells) + " |")
    L += ["", "Picture used on: " + "; ".join(f"{m}: {', '.join(v) or 'none'}" for m, v in used.items()), "",
          "Errored calls: " + ", ".join(f"{m} {e}" for m, (_, e) in res.items()), "",
          "Caveats: 20 items per family means each cell moves 5 points per item; a 'most common answer' guess already scores well on impossible and spot, so compare against that baseline before reading a score as skill."]
    Path("docs/LOCAL_MODEL_COMPARISON.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
