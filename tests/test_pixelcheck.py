import pytest
from PIL import Image

from thirdangle import pixelcheck
from thirdangle.generate import build


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    d = tmp_path_factory.mktemp("pix")
    items = build(d, 9, {"boltcircle": 3}, (1, 2, 3, 4), families=("boltcircle",), log=lambda *_: None)
    return d, items


def test_a_clean_drawing_has_no_stray_ink(built):
    d, items = built
    assert len(items) == 12
    for it in items:
        assert pixelcheck.stray_ink(it.level, d / it.image) <= 5, it.id


def test_wrong_size_picture_is_refused(tmp_path):
    p = tmp_path / "x.png"
    Image.new("RGB", (500, 500), "white").save(p)
    with pytest.raises(ValueError):
        pixelcheck.stray_ink(1, p)
