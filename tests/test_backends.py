import io
import json
import os
from unittest.mock import patch

from thirdangle.eval.backends import ClaudeAPI, GeminiAPI, OpenAIAPI, make_backend


def test_make_backend_dispatches_api_key_backends():
    assert isinstance(make_backend("claude-api:claude-opus-4-5"), ClaudeAPI)
    assert isinstance(make_backend("openai-api:gpt-5"), OpenAIAPI)
    assert isinstance(make_backend("gemini-api:gemini-2.5-pro"), GeminiAPI)


def _fake_urlopen(body: dict):
    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps(body).encode()
    return lambda req, timeout=None: Resp()


def test_claude_api_builds_expected_request(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    img = tmp_path / "a.png"
    img.write_bytes(b"fake-png")
    ex = tmp_path / "ex.png"
    ex.write_bytes(b"example-png")
    be = ClaudeAPI("claude-opus-4-5")
    captured = {}

    def fake_urlopen(req, timeout=None):
        captured["body"] = json.loads(req.data)
        captured["headers"] = dict(req.header_items())
        return _fake_urlopen({"content": [{"type": "text", "text": "ANSWER: 7 | CONFIDENCE: 90"}],
                              "usage": {"input_tokens": 10, "output_tokens": 5}})(req, timeout)

    with patch("urllib.request.urlopen", fake_urlopen):
        resp = be.ask("what is it?", img, use_cache=False, extra_images=((ex, "worked example"),))

    assert resp.error == ""
    assert "ANSWER: 7" in resp.text
    body = captured["body"]
    assert body["model"] == "claude-opus-4-5"
    content = body["messages"][0]["content"]
    # example image, its caption, the real image, then the question -- in that order
    assert content[0]["type"] == "image"
    assert content[1] == {"type": "text", "text": "worked example"}
    assert content[2]["type"] == "image"
    assert content[-1] == {"type": "text", "text": "what is it?"}
    assert any(k.lower() == "x-api-key" for k in captured["headers"])


def test_openai_api_respects_base_url_override(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://openrouter.ai/api/v1")
    img = tmp_path / "a.png"
    img.write_bytes(b"fake-png")
    be = OpenAIAPI("some-vision-model")
    captured = {}

    def fake_urlopen(req, timeout=None):
        captured["url"] = req.full_url
        captured["body"] = json.loads(req.data)
        return _fake_urlopen({"choices": [{"message": {"content": "ANSWER: 7 | CONFIDENCE: 90"}}]})(req, timeout)

    with patch("urllib.request.urlopen", fake_urlopen):
        resp = be.ask("what is it?", img, use_cache=False)

    assert resp.error == ""
    assert captured["url"] == "https://openrouter.ai/api/v1/chat/completions"
    assert captured["body"]["model"] == "some-vision-model"


def test_api_backends_use_max_tokens_attribute(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    img = tmp_path / "a.png"
    img.write_bytes(b"fake-png")
    for cls, reply in ((ClaudeAPI, {"content": [{"type": "text", "text": "ok"}]}),
                       (OpenAIAPI, {"choices": [{"message": {"content": "ok"}}]})):
        be = cls("m")
        seen = []

        def fake(req, timeout=None, _reply=reply):
            seen.append(json.loads(req.data)["max_tokens"])
            return _fake_urlopen(_reply)(req, timeout)

        with patch("urllib.request.urlopen", fake):
            be.ask("q", img, use_cache=False)
            be.max_tokens = 3500
            be.ask("q", img, use_cache=False)
        assert seen == [1024, 3500], cls
