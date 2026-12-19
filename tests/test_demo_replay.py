from demo.replay import Replay


def test_replay_rows_for_known_item():
    rows = Replay().rows("boltcircle-L1-0002")
    assert {r["model"] for r in rows} == {"claude:opus", "agy:gemini-4-hydrogen-medium", "codex:gpt-6-luna"}
    assert all(set(r) >= {"pred", "gold", "confidence", "correct", "seconds", "tool_use"} for r in rows)
    assert len({r["gold"] for r in rows}) == 1


def test_replay_unknown_item_empty():
    assert Replay().rows("nope-L9-9999") == []


def test_replay_covers_voxel_sets():
    assert Replay().rows("section-L1-0000")
