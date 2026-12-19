import json

import pytest
from fastapi.testclient import TestClient

from demo import server
from thirdangle.eval.backends import Response

client = TestClient(server.app)


def _events(text):
    return [json.loads(l[6:]) for l in text.splitlines() if l.startswith("data: ")]


def _token(family="count", level=1, seed=3):
    ev = _events(client.get("/api/run", params={"family": family, "level": level, "seed": seed}).text)
    return next(e["token"] for e in ev if e["stage"] == "certify"), ev


def test_options_lists_frozen_and_hides_keys(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-secret")
    r = client.get("/api/options")
    assert len(r.json()["frozen"]) == 420 and r.json()["keys"]["claude-api"] is True
    assert "sk-test-secret" not in r.text
    assert r.json()["default_model"] == "claude-api:claude-opus-5-5"


def test_run_stream_events():
    _, ev = _token()
    assert [e["stage"] for e in ev] == ["generate", "render", "determinism", "certify", "gates", "faults"]


def test_run_without_seed_is_random():
    ev = _events(client.get("/api/run", params={"family": "count", "level": 1}).text)
    assert ev[0]["stage"] == "generate" and 0 <= ev[0]["seed"] < 2**31


def test_run_bad_family_400():
    assert client.get("/api/run", params={"family": "zzz", "level": 1}).status_code == 400
    assert client.get("/api/run", params={"family": "count", "level": 9}).status_code == 400
    assert client.get("/api/run", params={"family": "count", "level": 1, "medium": "x"}).status_code == 400


def test_frozen_returns_recorded_rows_and_unknown_404():
    r = client.get("/api/frozen", params={"item": "boltcircle-L1-0002"}).json()
    assert len(r["recorded"]) == 3 and r["token"]
    assert client.get("/api/frozen", params={"item": "nope"}).status_code == 404


class Stub:
    def __init__(self, resp):
        self.resp, self.calls, self.max_tokens = resp, [], 1024

    def ask(self, prompt, image=None, use_cache=True, extra_images=()):
        self.calls.append({"prompt": prompt, "use_cache": use_cache, "max_tokens": self.max_tokens})
        return self.resp


def _ask(monkeypatch, stub, mode="direct", model="claude-api:claude-opus-5-5", key=True):
    if key:
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-secret")
    else:
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        monkeypatch.setattr(server, "_has_key", lambda env: False)
    monkeypatch.setattr(server, "make_backend", lambda spec: stub)
    tok, _ = _token()
    return client.post("/api/ask", json={"token": tok, "model": model, "mode": mode})


def test_ask_uses_stub_backend_without_cache(monkeypatch):
    stub = Stub(Response(text="ANSWER: 12 | CONFIDENCE: 90"))
    r = _ask(monkeypatch, stub)
    d = r.json()
    assert r.status_code == 200 and d["pred"] == "12" and d["confidence"] == 90 and d["correct"] in (True, False)
    assert stub.calls[0]["use_cache"] is False and "Do not explain" in stub.calls[0]["prompt"]


def test_ask_think_sets_max_tokens(monkeypatch):
    stub = Stub(Response(text="ANSWER: 1 | CONFIDENCE: 5"))
    _ask(monkeypatch, stub, mode="think")
    assert stub.calls[0]["max_tokens"] == 3500


def test_ask_missing_key_400(monkeypatch):
    r = _ask(monkeypatch, Stub(Response(text="")), key=False)
    assert r.status_code == 400 and "ANTHROPIC_API_KEY" in r.text and "sk-" not in r.text


def test_ask_provider_error_is_data(monkeypatch):
    r = _ask(monkeypatch, Stub(Response(text="", error="HTTP 401")))
    d = r.json()
    assert r.status_code == 200 and d["pred"] is None and d["error"] == "HTTP 401" and d["correct"] is False
    assert "sk-test-secret" not in r.text


def test_ask_bad_provider_and_unknown_token(monkeypatch):
    tok, _ = _token()
    assert client.post("/api/ask", json={"token": tok, "model": "nope:x", "mode": "direct"}).status_code == 400
    assert client.post("/api/ask", json={"token": "zzz", "model": "claude-api:x", "mode": "direct"}).status_code == 404


def test_download_png_and_svg():
    tok, _ = _token()
    assert client.get("/api/download", params={"token": tok, "kind": "png"}).content[:4] == b"\x89PNG"
    assert client.get("/api/download", params={"token": tok, "kind": "svg"}).text.startswith("<svg")


def test_download_svg_404_for_boltcircle_and_wrong_token():
    tok, _ = _token("boltcircle", 1, 3)
    assert client.get("/api/download", params={"token": tok, "kind": "svg"}).status_code == 404
    assert client.get("/api/download", params={"token": "zzz", "kind": "png"}).status_code == 404


def test_ask_redacts_key_echoed_by_provider(monkeypatch):
    stub = Stub(Response(text="", error="HTTP 401: Incorrect API key provided: sk-test-secret and sk-proj-abc***xyz"))
    r = _ask(monkeypatch, stub)
    assert "sk-test-secret" not in r.text and "sk-proj-abc" not in r.text and r.json()["error"]
