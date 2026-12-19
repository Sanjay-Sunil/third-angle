"""The fine-tune success rule (protocol section 5) is frozen: editing it after the freeze fails this test."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _rule_text() -> str:
    s = (ROOT / "finetuning" / "00_SHARED_PROTOCOL.md").read_text()
    i = s.index("The run counts as a **real gain**")
    return s[i:s.index("## 6. ")].strip()


def test_success_rule_matches_its_frozen_hash():
    frozen = (ROOT / "finetuning" / "success_rule.sha256").read_text().split()[0]
    assert hashlib.sha256(_rule_text().encode()).hexdigest() == frozen, (
        "protocol section 5 changed after the freeze: write the reason in notes.md and update success_rule.sha256")


def test_rule_still_has_its_five_conditions_and_four_labels():
    t = _rule_text()
    for s in ("S1", "S2", "S3", "S4", "S5", "Real gain", "Shortcut", "No gain", "Partial"):
        assert s in t
