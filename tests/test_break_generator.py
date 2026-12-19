"""Break things on purpose and prove the checks notice.

Each test damages the generator, or a finished item, in one specific way and expects a named
gate to reject it. If one of these ever passes silently, a bad task could reach the dataset.
"""
import copy
import shutil

import pytest
from PIL import Image, ImageDraw

from thirdangle.families import routing
from thirdangle.gates import (FAULT_KINDS, certificate_matches, check_item, fault_injection, run_gates)
from thirdangle.generate import build
from thirdangle.items import sha256_file


@pytest.fixture(scope="module")
def bolt(tmp_path_factory):
    d = tmp_path_factory.mktemp("bolt")
    items = build(d, 5, {"boltcircle": 1}, (1, 2, 3, 4), families=("boltcircle",), log=lambda *_: None)
    return d, items


def test_stray_mark_is_rejected(bolt, tmp_path):
    ds, items = bolt
    it = next(i for i in items if i.level == 4)
    work = tmp_path / "ds"
    shutil.copytree(ds, work)
    im = Image.open(work / it.image).convert("RGB")
    ImageDraw.Draw(im).rectangle([200, 200, 240, 240], fill="black")  # a blot nobody declared
    im.save(work / it.image)
    bad = copy.deepcopy(it)
    bad.image_sha256 = sha256_file(work / it.image)
    fails = check_item(bad, work, tmp_path / "rb")
    assert any("stray ink" in f for f in fails), fails


def test_wrong_routing_walk_is_rejected(tmp_path):
    items = build(tmp_path, 3, {"routing": 1}, (1,), families=("routing",), log=lambda *_: None)
    bad = copy.deepcopy(items[0])
    letters = bad.options
    bad.certificate["walk_outlet"] = letters[(letters.index(bad.answer) + 1) % len(letters)]
    assert any("G3" in f for f in check_item(bad, tmp_path, tmp_path / "rb"))


def test_swapped_pipe_segments_break_the_geometry_check():
    # two pipes whose segments are made to touch at a corner are ambiguous: geometry_ok must say no
    a = [(0, 0), (4, 0), (4, 4)]
    b = [(0, 2), (4, 2), (4, 6)]  # shares the vertical line x=4 with a: collinear overlap
    assert routing.geometry_ok([a, b]) is False
    b_ok = [(0, 2), (3, 2), (3, 6)]  # crosses a only at an interior point
    c = [(0, 1), (6, 1)]
    assert routing.geometry_ok([a, b_ok]) is True
    assert routing.geometry_ok([a, [(0, 0), (6, 0)]]) is False  # runs along a's first segment


def test_routing_walk_fails_if_a_segment_is_missing():
    segs = [((0, 0), (2, 0)), ((2, 0), (2, 3)), ((2, 3), (5, 3))]
    assert routing.walk(segs, (0, 0), 5) == (5, 3)
    assert routing.walk(segs[:2], (0, 0), 5) is None  # a gap: the walk cannot reach the outlet


def test_shifted_extension_line_fails_the_scale_check(tmp_path):
    items = build(tmp_path, 3, {"scale": 1}, (1,), families=("scale",), log=lambda *_: None)
    bad = copy.deepcopy(items[0])
    bad.certificate["remeasured_mm"] += 3  # the dimension line now measures a different span
    assert any("scale remeasure" in f for f in check_item(bad, tmp_path, tmp_path / "rb"))


def test_certificate_matching_rules():
    new = {"a": 1, "quadrant_counts": [1, 2, 3, 4]}
    assert certificate_matches({"a": 1}, new)                      # a frozen item may lack a late field
    assert certificate_matches(new, new)
    assert not certificate_matches({"a": 2}, new)                  # changed value
    assert not certificate_matches({}, new)                        # emptied: required field gone
    assert not certificate_matches({"a": 1, "extra": 5}, new)      # invented field


def test_every_fault_kind_is_caught_by_the_gate_meant_for_it(tmp_path):
    build(tmp_path, 11, {"mirror": 2, "match": 2, "count": 2, "boltcircle": 1}, (1, 2),
          log=lambda *_: None)
    out = fault_injection(tmp_path, n_per_kind=4)
    assert set(out) == set(FAULT_KINDS) and len(FAULT_KINDS) >= 9
    for kind, v in out.items():
        assert v["total"] > 0
        assert v["caught"] == v["total"], (kind, v)
        assert v["caught_by_expected_gate"] == v["total"], (kind, v)


def test_clean_dataset_passes_the_gates_including_the_stray_ink_gate(bolt):
    ds, items = bolt
    g = run_gates(ds)
    assert g["passed"] == g["items"] == len(items) and not g["dataset_failures"]
