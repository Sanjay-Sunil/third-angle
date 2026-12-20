"""The live factory's /api/part3d endpoint returns the cube geometry a task was drawn from."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "space"))
import app as factory  # noqa: E402

client = TestClient(factory.app)


@pytest.mark.parametrize("family", factory.PART3D_FAMILIES)
def test_part3d_returns_cells_for_every_supported_family(family):
    r = client.get("/api/part3d", params={"family": family, "level": 2, "seed": 1})
    assert r.status_code == 200
    objs = r.json()["objects"]
    assert objs and all(o["cells"] and all(len(c) == 3 for c in o["cells"]) for o in objs)


def test_part3d_is_deterministic_and_matches_count_answer():
    a = client.get("/api/part3d", params={"family": "count", "level": 2, "seed": 7}).json()
    b = client.get("/api/part3d", params={"family": "count", "level": 2, "seed": 7}).json()
    assert a == b
    item = client.get("/api/generate", params={"family": "count", "level": 2, "seed": 7}).json()["item"]
    assert len(a["objects"][0]["cells"]) == int(item["answer"])


def test_part3d_rejects_unsupported_input():
    assert client.get("/api/part3d", params={"family": "boltcircle"}).status_code == 400
    assert client.get("/api/part3d", params={"family": "count", "level": 9}).status_code == 400
