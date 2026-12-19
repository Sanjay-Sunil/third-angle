"""Turn the scene a family's make() captured (see scene_out) into viewer JSON and SVG."""
from __future__ import annotations

from thirdangle import render, voxel


def viewer_payload(scene: dict) -> dict | None:
    if not scene or not scene.get("objects"):
        return None
    out = []
    for o in scene["objects"]:
        cells = [tuple(c) for c in o["cells"]]
        out.append({"label": o["label"], "cubes": [list(c) for c in cells],
                    "dims": list(voxel.dims(cells))})
    return {"objects": out}


def svg_for(scene: dict) -> str | None:
    if not scene or not scene.get("objects"):
        return None
    sheet = scene.get("sheet")
    if sheet:
        return render.three_view_sheet(sheet["cells"], unit=30, convention=sheet["convention"],
                                       cut=sheet["cut"]).svg()
    unit, pad = 26, 40
    ext = [render.iso_extent(o["cells"], unit) for o in scene["objects"]]
    cw = max(w for w, _ in ext) + pad
    ch = max(h for _, h in ext) + 2 * pad + 20
    cv = render.Canvas(cw * len(ext), ch)
    for i, o in enumerate(scene["objects"]):
        render.iso_picture(cv, o["cells"], cw * i + cw / 2, ch / 2 - 10, unit, label=o["label"])
    return cv.svg()
