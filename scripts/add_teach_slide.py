"""Insert the "closing the loop" (coaching) slide into the already-built ThirdAngle_deck.pptx,
right after the findings slide. Run once docs/results/v4/teach_boltcircle.{png,json} exist:

    python scripts/add_teach_slide.py

Not idempotent: python-pptx does not cleanly free a removed slide's XML part, so re-running this
against a deck that already has the slide corrupts the file. To rebuild after the numbers change,
first restore the deck to the version before this slide was added (e.g. `git checkout -- HEAD~N --
submission/ThirdAngle_deck.pptx` or `git log` for the right commit), then run this once.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_deck import ORANGE, box, clear_body, footer_note, heading, picture, text  # noqa: E402

from pptx import Presentation  # noqa: E402

sys.path.insert(0, str(ROOT))
from thirdangle.report import nice  # noqa: E402

DECK = ROOT / "submission" / "ThirdAngle_deck.pptx"
RESULT_JSON = ROOT / "docs" / "results" / "v4" / "teach_boltcircle.json"
CHART_PNG = ROOT / "docs" / "results" / "v4" / "teach_boltcircle.png"


def _fmt_acc(row):
    if not row or row.get("acc") is None:
        return "n/a"
    return f"{row['acc']:.0%} (n={row['n']})"


def main():
    result = json.loads(RESULT_JSON.read_text())
    before = {r["model"]: r for r in result["before"]}
    after = {r["model"]: r for r in result["after"]}
    cont = result["contamination"]

    prs = Presentation(str(DECK))

    if any(sh.has_text_frame and sh.text_frame.text.strip().startswith("Closing the loop")
           for s in prs.slides for sh in s.shapes):
        raise SystemExit("This deck already has the 'Closing the loop' slide -- restore the deck to the "
                          "version before it was added (see the module docstring) before re-running.")

    xml_slides = prs.slides._sldIdLst
    findings_idx = next(i for i, s in enumerate(prs.slides)
                         if any(sh.has_text_frame and sh.text_frame.text.startswith("Findings") for sh in s.shapes))
    layout = prs.slides[findings_idx].slide_layout
    slide = prs.slides.add_slide(layout)
    clear_body(slide)
    heading(slide, "Closing the loop: can the factory fix what it finds?")

    models = sorted(set(before) & set(after))
    lines = [
        [("Every other Track 2 team (and our v1-v4) stops at the gap. ", {}),
         ("We tested whether it can be closed.", {"bold": True, "color": ORANGE})],
        [("Method: ", {"bold": True}),
         ("4 worked examples (fresh seeds, never a real test item) showing a counting method -- "
          "quarters + a recount -- before the certified bolt-circle question.", {})],
    ]
    for m in models:
        b, a = before[m], after[m]
        c = cont.get(m, {})
        share = f", {c['equals_an_example_answer']}/{c['wrong']} of the wrong ones equal an example's own number" \
            if c.get("share") is not None else ""
        lines.append([(f"{nice(m)}: ", {"bold": True}),
                      (f"{_fmt_acc(b)} baseline -> {_fmt_acc(a)} coached{share}.", {})])
    lines.append([("Read either way: ", {"bold": True, "color": ORANGE}),
                  ("a real jump means the factory can generate fixes, not just find gaps; a high "
                   "contamination share means the model copied an example instead of learning the "
                   "method, and we say so.", {})])
    text(slide, 0.45, 1.25, 4.5, 3.6, lines, size=12.5)

    if CHART_PNG.exists():
        picture(slide, CHART_PNG, 5.2, 1.2, 4.35, 3.6)
    footer_note(slide, f"n={result['n_items']} items, both models, same items before and after. "
                       "runs/teach_boltcircle.jsonl, docs/results/v4/teach_boltcircle.json.")

    # Move the new slide to right after the findings slide.
    new_sld = id_list_after = list(xml_slides)[-1]
    xml_slides.remove(new_sld)
    xml_slides.insert(findings_idx + 1, new_sld)

    prs.save(str(DECK))
    print(f"inserted 'Closing the loop' slide after slide {findings_idx}; saved {DECK}")


if __name__ == "__main__":
    main()
