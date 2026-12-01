from thirdangle import certify, voxel
from thirdangle.families import assembly, section


def test_section_certificate_and_answer(tmp_path):
    it = section.make(11, 1, tmp_path, 0)
    assert it.answer in "ABCD" and it.certificate["section_forced_cpsat"]


def test_section_forced_detects_ambiguity():
    # diagonal towers: silhouettes also fit a filled top layer, so the top slice is not forced
    part = {(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 0, 1), (1, 1, 1)}
    assert not certify.section_forced(part, ("z", 1))


def test_assembly_fit_search():
    p = voxel.normalize({(0, 0, 0), (1, 0, 0), (0, 1, 0)})
    q = voxel.normalize({(1, 1, 0)})
    assert certify.fits_into_box(p, q, (2, 2, 1))
    assert not certify.fits_into_box(p, voxel.normalize({(0, 0, 0), (1, 0, 0)}), (2, 2, 1))


def test_assembly_item(tmp_path):
    it = assembly.make(5, 2, tmp_path, 0)
    assert it.answer in "ABCD" and it.certificate["distractors_cannot_fit"]
