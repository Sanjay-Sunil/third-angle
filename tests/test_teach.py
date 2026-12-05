from pathlib import Path

from thirdangle import teach
from thirdangle.eval.backends import Backend


def test_quadrant_counts_sum_to_n():
    assert sum(teach._quadrant_counts(75)) == 75
    assert sum(teach._quadrant_counts(83, skip=(0, 5, 10))) == 80


def test_example_solution_matches_answer(tmp_path):
    for level in (1, 2, 3, 4):
        ex = teach.make_example(level, 0, tmp_path)
        assert ex.image.exists()
        assert f"ANSWER: {ex.answer}" in ex.solution
        counts = [int(x) for x in ex.solution.split("here, going around from the top: ")[1].split(".")[0]
                  .split(" = ")[0].split(" + ")]
        assert sum(counts) == ex.answer


def test_build_set_is_deterministic(tmp_path):
    a = teach.build_set(tmp_path / "a")
    b = teach.build_set(tmp_path / "b")
    assert [e.answer for e in a] == [e.answer for e in b]
    assert [Path(e.image).read_bytes() for e in a] == [Path(e2.image).read_bytes() for e2 in b]


def test_teach_examples_use_disjoint_seeds_from_generate():
    from thirdangle.generate import FAMILIES, item_seed
    used = {item_seed(m, f, lvl, i) for m in range(1, 50) for f in FAMILIES for lvl in (1, 2, 3, 4)
            for i in range(50)}
    for level in (1, 2, 3, 4):
        assert teach.TEACH_SEED_BASE + level * 1013 not in used


class _Dummy(Backend):
    name = "dummy"

    def _call(self, prompt, image, extra_images=()):
        raise NotImplementedError


def test_extra_images_change_cache_key(tmp_path):
    img = tmp_path / "a.png"
    img.write_bytes(b"fake-png-bytes")
    other = tmp_path / "b.png"
    other.write_bytes(b"other-bytes")
    be = _Dummy("x")
    k0 = be._key("q", img, ())
    k1 = be._key("q", img, ((other, "a worked solution"),))
    k2 = be._key("q", img, ((other, "a different worked solution"),))
    assert k0 != k1 != k2 and k0 != k2
