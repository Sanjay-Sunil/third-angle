import xml.etree.ElementTree as ET

from demo import scene
from thirdangle.families import count, mirror


def _count_scene(tmp_path):
    sc = {}
    it = count.make(5, 2, tmp_path, 0, scene_out=sc)
    return it, sc


def test_viewer_payload_counts_cubes(tmp_path):
    it, sc = _count_scene(tmp_path)
    p = scene.viewer_payload(sc)
    assert len(p["objects"][0]["cubes"]) == int(it.answer)
    assert p["objects"][0]["label"] == "part" and len(p["objects"][0]["dims"]) == 3


def test_viewer_payload_none_for_empty():
    assert scene.viewer_payload({}) is None
    assert scene.svg_for({}) is None


def test_svg_for_sheet_is_valid_svg(tmp_path):
    _, sc = _count_scene(tmp_path)
    svg = scene.svg_for(sc)
    assert svg.startswith("<svg")
    ET.fromstring(svg)


def test_svg_for_mirror_labels_present(tmp_path):
    sc = {}
    mirror.make(5, 1, "same", tmp_path, 0, scene_out=sc)
    svg = scene.svg_for(sc)
    ET.fromstring(svg)
    assert ">A<" in svg and ">B<" in svg
