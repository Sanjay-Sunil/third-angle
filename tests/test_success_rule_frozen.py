"""The fine-tune success rule (section 5 of each finetuning/0*.md hand-out) is frozen: editing it after the freeze fails this test."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _rule_texts() -> list[str]:
    """Each of the four hand-out files carries the same section 5; all four must match the frozen hash."""
    out = []
    for f in sorted((ROOT / "finetuning").glob("0*.md")):
        s = f.read_text()
        i = s.index("The run counts as a **real gain**")
        out.append(s[i:s.index("## 6. ")].strip())
    assert len(out) == 4
    return out


def _rule_text() -> str:
    return _rule_texts()[0]


def test_success_rule_matches_its_frozen_hash():
    frozen = (ROOT / "finetuning" / "success_rule.sha256").read_text().split()[0]
    for text in _rule_texts():
        assert hashlib.sha256(text.encode()).hexdigest() == frozen, (
            "section 5 changed after the freeze (or differs between hand-outs): write the reason in notes.md and update success_rule.sha256")


def test_rule_still_has_its_five_conditions_and_four_labels():
    t = _rule_text()
    for s in ("S1", "S2", "S3", "S4", "S5", "Real gain", "Shortcut", "No gain", "Partial"):
        assert s in t
