"""Model backends: logged-in CLIs, or a plain API key -- no CLI login needed.

Each call runs in a fresh empty temp directory. The image is sent inline (base64)
for claude, so the model has no tools and no file access at all; codex and gemini
get a temp dir holding only the image. Every response is cached by a hash of
(backend, model, prompt, image bytes), so re-runs cost nothing.

If you don't want to set up the `claude`/`codex`/`gemini`/`agy` CLIs, the `claude-api`,
`openai-api` and `gemini-api` backends need only an API key in `.env` or the environment
(`ANTHROPIC_API_KEY`, `OPENAI_API_KEY` or `OPENAI_BASE_URL` for an OpenAI-compatible endpoint
like OpenRouter or a local server, `GEMINI_API_KEY`). For example:

    echo 'ANTHROPIC_API_KEY=sk-ant-...' >> .env
    thirdangle eval --data data/v4 --models claude-api:claude-opus-4-5 --families boltcircle
"""
from __future__ import annotations

import base64
import hashlib
import json
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

CACHE_DIR = Path(__file__).resolve().parents[2] / "runs" / "cache"


@dataclass
class Response:
    text: str
    cost_usd: float = 0.0
    seconds: float = 0.0
    error: str = ""
    cached: bool = False
    raw: dict = field(default_factory=dict)


NO_TOOLS = ("Answer by looking at the image yourself. Do not run any commands, scripts or code, and do not use "
            "any tool other than opening the image.\n\n")


class Backend:
    name = "base"
    key_salt = ""   # bump when the call changes in a way that invalidates cached answers

    def __init__(self, model: str, timeout: int = 240):
        self.model = model
        self.timeout = timeout

    @property
    def label(self) -> str:
        return f"{self.name}:{self.model}"

    def _key(self, prompt: str, image: Path | None, extra_images: tuple) -> str:
        h = hashlib.sha256()
        h.update(self.label.encode())
        h.update(self.key_salt.encode())
        h.update(prompt.encode())
        for eimg, cap in extra_images:
            h.update(Path(eimg).read_bytes())
            h.update(cap.encode())
        if image is not None:
            h.update(Path(image).read_bytes())
        return h.hexdigest()

    def ask(self, prompt: str, image: Path | None = None, use_cache: bool = True,
            extra_images: tuple = ()) -> Response:
        """extra_images: ((path, caption), ...) worked examples shown before (image, prompt)."""
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        key = self._key(prompt, image, extra_images)
        cpath = CACHE_DIR / f"{key}.json"
        if use_cache and cpath.exists():
            d = json.loads(cpath.read_text())
            if not d.get("error"):
                return Response(**{**d, "cached": True})
        t0 = time.time()
        try:
            resp = self._call(prompt, image, extra_images)
        except subprocess.TimeoutExpired:
            resp = Response(text="", error="timeout")
        except Exception as e:  # noqa: BLE001 - record any backend failure as data
            resp = Response(text="", error=f"{type(e).__name__}: {e}")
        resp.seconds = round(time.time() - t0, 2)
        cpath.write_text(json.dumps({"text": resp.text, "cost_usd": resp.cost_usd, "seconds": resp.seconds,
                                     "error": resp.error, "raw": resp.raw}))
        return resp

    def _call(self, prompt: str, image: Path | None, extra_images: tuple = ()) -> Response:  # pragma: no cover
        raise NotImplementedError


class ClaudeCLI(Backend):
    """`claude -p` with the image as an inline content block and every tool disabled."""
    name = "claude"

    def _call(self, prompt, image, extra_images=()):
        content = []
        for eimg, cap in extra_images:
            data = base64.b64encode(Path(eimg).read_bytes()).decode()
            content.append({"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}})
            content.append({"type": "text", "text": cap})
        if image is not None:
            data = base64.b64encode(Path(image).read_bytes()).decode()
            content.append({"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}})
        content.append({"type": "text", "text": prompt})
        msg = json.dumps({"type": "user", "message": {"role": "user", "content": content}}) + "\n"
        with tempfile.TemporaryDirectory(prefix="ta-claude-") as box:
            p = subprocess.run(
                ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                 "--model", self.model, "--setting-sources", "project", "--strict-mcp-config", "--tools", "",
                 "--no-session-persistence"],
                input=msg, capture_output=True, text=True, timeout=self.timeout, cwd=box)
        result = None
        for line in p.stdout.splitlines():
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("type") == "result":
                result = d
        if result is None:
            return Response(text="", error=f"no result (exit {p.returncode}): {p.stderr[-300:]}")
        if result.get("is_error"):
            return Response(text=result.get("result", ""), error="is_error", raw={"usage": result.get("usage")})
        return Response(text=result.get("result", ""), cost_usd=float(result.get("total_cost_usd") or 0),
                        raw={"usage": result.get("usage"), "model": self.model})


class CodexCLI(Backend):
    """`codex exec` in a read-only sandbox inside a temp dir holding only the image.

    The read-only sandbox still lets the model run commands (e.g. Python on the image), so the
    prompt forbids it and the JSON event stream is checked: any command execution marks the call
    as an error (tool_use), which excludes it from scoring.
    """
    name = "codex"
    key_salt = "notools-v1"

    def _call(self, prompt, image, extra_images=()):
        with tempfile.TemporaryDirectory(prefix="ta-codex-") as box:
            cmd = ["codex", "exec", "--json", "--skip-git-repo-check", "--ephemeral", "-s", "read-only", "-C", box]
            cmd += ["-m", self.model if self.model and self.model != "default" else "gpt-6-luna"]
            full = NO_TOOLS
            imgs = []
            for n, (eimg, cap) in enumerate(extra_images, 1):
                img = Path(box) / f"ex{n}.png"
                shutil.copy(eimg, img)
                imgs.append(str(img))
                full += f"Image {n} (worked example):\n{cap}\n\n"
            if image is not None:
                img = Path(box) / "image.png"
                shutil.copy(image, img)
                imgs.append(str(img))
                label = f"Image {len(extra_images) + 1} (the one to answer):\n" if extra_images else ""
                full += label + prompt
            else:
                full += prompt
            cmd.append(full)
            for img in imgs:
                cmd += ["-i", img]
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout, stdin=subprocess.DEVNULL)
        text, commands, turn_error = "", 0, ""
        for line in p.stdout.splitlines():
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if d.get("type") in ("error", "turn.failed") and not turn_error:
                # top-level events (usage limits, auth failures, ...) -- distinct from the per-item
                # events below, and previously silently dropped, which hid the real cause behind
                # whatever MCP-plugin noise happened to be at the tail of stderr.
                turn_error = d.get("message") or (d.get("error") or {}).get("message", "") or str(d)[:200]
            item = d.get("item") or {}
            if item.get("type") == "agent_message":
                text = item.get("text", "")
            elif item.get("type") == "command_execution":
                commands += 1
        if commands:
            return Response(text=text, error=f"tool_use: {commands} command(s) run", raw={"commands": commands})
        if turn_error:
            return Response(text=text, error=turn_error[:200])
        if not text:
            return Response(text="", error=f"no output (exit {p.returncode}): {p.stderr[-300:]}")
        return Response(text=text)


class GeminiCLI(Backend):
    """`gemini -p` with the image referenced via @file from a temp dir."""
    name = "gemini"

    def _call(self, prompt, image, extra_images=()):
        with tempfile.TemporaryDirectory(prefix="ta-gemini-") as box:
            full = ""
            for n, (eimg, cap) in enumerate(extra_images, 1):
                shutil.copy(eimg, Path(box) / f"ex{n}.png")
                full += f"@ex{n}.png Worked example {n}:\n{cap}\n\n"
            if image is not None:
                shutil.copy(image, Path(box) / "image.png")
                full += "@image.png " + prompt
            else:
                full += prompt
            cmd = ["gemini", "-p", full, "-o", "json"]
            if self.model and self.model != "default":
                cmd += ["-m", self.model]
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout, cwd=box,
                               stdin=subprocess.DEVNULL)
        try:
            d = json.loads(p.stdout)
            return Response(text=d.get("response", ""), raw={"stats": d.get("stats")})
        except json.JSONDecodeError:
            return Response(text="", error=f"bad output (exit {p.returncode}): {p.stderr[-300:]}")


class AgyCLI(Backend):
    """Antigravity CLI (`agy -p`), sandboxed, in a temp dir holding only the image.

    agy's default permission mode lets a reviewer model auto-approve "routine" commands, so the
    model can measure the image with Python. The prompt forbids it, and each call writes its own
    log: any command the safety monitor saw marks the call as an error (tool_use).
    """
    name = "agy"
    key_salt = "notools-v1"

    def __init__(self, model: str, timeout: int = 420):  # dense sheets take Gemini several minutes
        super().__init__(model, timeout)

    def _call(self, prompt, image, extra_images=()):
        with tempfile.TemporaryDirectory(prefix="ta-agy-") as box:
            names = []
            for n, (eimg, _cap) in enumerate(extra_images, 1):
                shutil.copy(eimg, Path(box) / f"ex{n}.png")
                names.append(f"ex{n}.png")
            if image is not None:
                shutil.copy(image, Path(box) / "image.png")
                names.append("image.png")
            full = (f"Open and look at the image file(s) {', '.join(names)} in the current directory.\n\n" +
                    NO_TOOLS) if names else NO_TOOLS
            for n, (_eimg, cap) in enumerate(extra_images, 1):
                full += f"Image ex{n}.png is a worked example:\n{cap}\n\n"
            if image is not None and extra_images:
                full += "Image image.png is the one to answer:\n" + prompt
            else:
                full += prompt
            log = Path(box) / "agy.log"
            cmd = ["agy", "--disable-slash-commands", "--sandbox", "--output-format", "json", "--log-file", str(log),
                   f"-p={full}"]
            if self.model and self.model != "default":
                cmd[1:1] = ["--model", self.model]
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout, cwd=box,
                               stdin=subprocess.DEVNULL)
            logtext = log.read_text(errors="ignore") if log.exists() else ""
        commands = logtext.count('reason="unknown_command"') + logtext.count("Monitor sir_flash_lite FINISHED")
        try:
            d = json.loads(p.stdout)
            r = d.get("result", d)
            if r.get("status") != "SUCCESS":
                return Response(text=r.get("response", ""), error=f"status {r.get('status')}: {r.get('error', '')}"[:200])
            if commands:
                return Response(text=r.get("response", ""), error=f"tool_use: {commands} command check(s) in log",
                                raw={"usage": r.get("usage"), "commands": commands})
            return Response(text=r.get("response", ""), raw={"usage": r.get("usage")})
        except json.JSONDecodeError:
            return Response(text="", error=f"bad output (exit {p.returncode}): {p.stderr[-300:]}")


class OmnirushCLI(Backend):
    """`omnirush -p`, image(s) via repeatable -i, tools off via --permissions careful (declined
    automatically with no terminal to ask) and --no-web-search. A free-tier OpenAI-compatible
    proxy CLI (not an official OpenAI client); see `omnirush --help` for its model names
    (gpt-6-astra, gpt-6.1-sol, gpt-6-sol, ...). Auth is whatever `omnirush login` already set up.
    """
    name = "omnirush"
    key_salt = "notools-v1"

    def _call(self, prompt, image, extra_images=()):
        full = NO_TOOLS
        imgs = []
        for n, (eimg, cap) in enumerate(extra_images, 1):
            imgs.append(str(eimg))
            full += f"Image {n} (worked example):\n{cap}\n\n"
        if image is not None:
            imgs.append(str(image))
            label = f"Image {len(extra_images) + 1} (the one to answer):\n" if extra_images else ""
            full += label + prompt
        else:
            full += prompt
        cmd = ["omnirush", "-p", full, "--permissions", "careful", "--no-web-search"]
        if self.model and self.model != "default":
            cmd += ["-m", self.model]
        for img in imgs:
            cmd += ["-i", img]
        with tempfile.TemporaryDirectory(prefix="ta-omnirush-") as box:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout, cwd=box,
                               stdin=subprocess.DEVNULL)
        if p.returncode != 0:
            return Response(text=p.stdout or "", error=f"exit {p.returncode}: {p.stderr[-300:]}")
        return Response(text=p.stdout.strip())


def _env_key(name: str) -> str:
    import os
    if os.environ.get(name):
        return os.environ[name]
    env = Path(__file__).resolve().parents[2] / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() == name:
                return v.strip().strip('"').strip("'")
    raise RuntimeError(f"{name} not set (add it to .env)")


def _env_key_optional(name: str, default: str = "") -> str:
    try:
        return _env_key(name)
    except RuntimeError:
        return default


class ClaudeAPI(Backend):
    """Anthropic Messages API, image sent inline. Key from ANTHROPIC_API_KEY / .env.

    No CLI login needed -- the same request shape the hosted BYOK site sends (webstudy/api/evaluate.js).
    """
    name = "claude-api"
    max_tokens = 3500  # 1024 was too tight once a model's reasoning eats the output budget

    def _call(self, prompt, image, extra_images=()):
        import urllib.request
        content = []
        for eimg, cap in extra_images:
            data = base64.b64encode(Path(eimg).read_bytes()).decode()
            content.append({"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}})
            content.append({"type": "text", "text": cap})
        if image is not None:
            data = base64.b64encode(Path(image).read_bytes()).decode()
            content.append({"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}})
        content.append({"type": "text", "text": prompt})
        body = json.dumps({"model": self.model, "max_tokens": self.max_tokens,
                           # claude-sonnet-5 defaults into an extended-thinking mode on complex
                           # image reasoning that burns the entire max_tokens budget with an empty,
                           # unexposed "thinking" block and no visible answer (stop_reason:
                           # max_tokens, thinking_tokens == max_tokens, content == ''). Disabling it
                           # gets a complete, correctly-reasoned answer using far fewer tokens.
                           "thinking": {"type": "disabled"},
                           "messages": [{"role": "user", "content": content}]}).encode()
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages", data=body,
            headers={"x-api-key": _env_key("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01",
                     "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                d = json.loads(r.read())
        except urllib.error.HTTPError as e:
            return Response(text="", error=f"HTTP {e.code}: {e.read()[:200]!r}")
        text = "\n".join(c.get("text", "") for c in d.get("content", []) if c.get("type") == "text")
        if not text:
            return Response(text="", error=f"empty response: {str(d)[:200]}")
        # cost_usd stays 0: pricing varies by model and changes over time, so it isn't guessed here --
        # raw.usage has the token counts if you want to price it against your plan.
        return Response(text=text, raw={"usage": d.get("usage")})


class OpenAIAPI(Backend):
    """OpenAI-compatible chat completions API, image as a data URI.

    No CLI login needed. Key from OPENAI_API_KEY / .env; OPENAI_BASE_URL (optional) points this at
    another OpenAI-compatible endpoint (OpenRouter, a local vLLM/Ollama server, ...).
    """
    name = "openai-api"
    max_tokens = 3500  # 1024 was too tight once a model's reasoning eats the output budget

    def _call(self, prompt, image, extra_images=()):
        import urllib.request
        content = []
        for eimg, cap in extra_images:
            content.append({"type": "text", "text": cap})
            data = base64.b64encode(Path(eimg).read_bytes()).decode()
            content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{data}"}})
        content.append({"type": "text", "text": prompt})
        if image is not None:
            data = base64.b64encode(Path(image).read_bytes()).decode()
            content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{data}"}})
        base_url = _env_key_optional("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        body = json.dumps({"model": self.model, "max_tokens": self.max_tokens,  # see claude-api note: 1024 was
                           # too tight once a model's reasoning eats the whole output budget.
                           "messages": [{"role": "user", "content": content}]}).encode()
        req = urllib.request.Request(
            f"{base_url}/chat/completions", data=body,
            headers={"Authorization": f"Bearer {_env_key('OPENAI_API_KEY')}", "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                d = json.loads(r.read())
        except urllib.error.HTTPError as e:
            return Response(text="", error=f"HTTP {e.code}: {e.read()[:200]!r}")
        text = (d.get("choices") or [{}])[0].get("message", {}).get("content", "")
        if not text:
            return Response(text="", error=f"empty response: {str(d)[:200]}")
        return Response(text=text, raw={"usage": d.get("usage")})


class NvidiaAPI(Backend):
    """NVIDIA's NIM catalogue (integrate.api.nvidia.com), OpenAI-compatible chat completions.
    Key from NVIDIA_API_KEY / .env.

    Nemotron's reasoning models default to an internal "thinking" pass that can consume the whole
    max_tokens budget with nothing in `content` (finish_reason "length", reasoning_tokens ==
    max_tokens, content None) -- the same failure shape as claude-api's extended thinking. NVIDIA's
    fix is `chat_template_kwargs: {"thinking": False}`, which is NIM-specific, so this gets its own
    backend rather than being bolted onto the generic openai-api one.
    """
    name = "nvidia-api"

    def __init__(self, model: str, timeout: int = 420):  # hard families run long even without
        super().__init__(model, timeout)                 # hidden thinking -- 240s/3500tok wasn't enough

    def _call(self, prompt, image, extra_images=()):
        import urllib.request
        content = []
        for eimg, cap in extra_images:
            content.append({"type": "text", "text": cap})
            data = base64.b64encode(Path(eimg).read_bytes()).decode()
            content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{data}"}})
        content.append({"type": "text", "text": prompt})
        if image is not None:
            data = base64.b64encode(Path(image).read_bytes()).decode()
            content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{data}"}})
        body = json.dumps({"model": self.model, "max_tokens": 6000, "chat_template_kwargs": {"thinking": False},
                           "messages": [{"role": "user", "content": content}]}).encode()
        req = urllib.request.Request(
            "https://integrate.api.nvidia.com/v1/chat/completions", data=body,
            headers={"Authorization": f"Bearer {_env_key('NVIDIA_API_KEY')}", "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                d = json.loads(r.read())
        except urllib.error.HTTPError as e:
            return Response(text="", error=f"HTTP {e.code}: {e.read()[:200]!r}")
        text = (d.get("choices") or [{}])[0].get("message", {}).get("content", "")
        if not text:
            return Response(text="", error=f"empty response: {str(d)[:200]}")
        return Response(text=text, raw={"usage": d.get("usage")})


class GeminiAPI(Backend):
    """Google AI Studio REST API (free tier), image sent inline. Key from GEMINI_API_KEY / .env."""
    name = "gemini-api"

    def _call(self, prompt, image, extra_images=()):
        import urllib.request
        parts = []
        for eimg, cap in extra_images:
            parts.append({"inline_data": {"mime_type": "image/png",
                                          "data": base64.b64encode(Path(eimg).read_bytes()).decode()}})
            parts.append({"text": cap})
        if image is not None:
            parts.append({"inline_data": {"mime_type": "image/png",
                                          "data": base64.b64encode(Path(image).read_bytes()).decode()}})
        parts.append({"text": prompt})
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
               f"?key={_env_key('GEMINI_API_KEY')}")
        body = json.dumps({"contents": [{"parts": parts}]}).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    d = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                if e.code in (429, 503) and attempt < 3:
                    time.sleep(20 * (attempt + 1))  # free-tier rate limit: back off
                    continue
                return Response(text="", error=f"HTTP {e.code}: {e.read()[:200]!r}")
        cands = d.get("candidates") or []
        text = "".join(p.get("text", "") for p in (cands[0].get("content", {}).get("parts", []) if cands else []))
        if not text:
            return Response(text="", error=f"empty response: {str(d)[:200]}")
        return Response(text=text, raw={"usage": d.get("usageMetadata")})


class OllamaLocal(Backend):
    """A local Ollama server (default 127.0.0.1:11435; override with OLLAMA_URL). Native /api/chat so
    thinking can be switched off (Qwen3.5 otherwise spends the whole budget on hidden reasoning) and
    sampling is greedy. Set OLLAMA_THINK=1 to let the model reason."""
    name = "ollama"
    max_tokens = 400
    key_salt = "v1"

    def _call(self, prompt, image, extra_images=()):
        import os
        import urllib.request
        think = os.environ.get("OLLAMA_THINK") == "1"
        images = [base64.b64encode(Path(e).read_bytes()).decode() for e, _ in extra_images]
        if image is not None:
            images.append(base64.b64encode(Path(image).read_bytes()).decode())
        msg = {"role": "user", "content": prompt}
        if images:
            msg["images"] = images
        body = json.dumps({"model": self.model, "stream": False, "think": think, "messages": [msg],
                           "options": {"temperature": 0, "num_predict": 4000 if think else self.max_tokens,
                                       "num_ctx": 8192}}).encode()
        url = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11435").rstrip("/")
        req = urllib.request.Request(f"{url}/api/chat", data=body, headers={"content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                d = json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            return Response(text="", error=f"ollama: {e!r}"[:300])
        text = (d.get("message") or {}).get("content", "")
        if not text:
            return Response(text="", error=f"empty response: {str(d)[:200]}")
        return Response(text=text, raw={"eval_count": d.get("eval_count"), "total_duration": d.get("total_duration")})


def _hf_local(model: str) -> Backend:
    from thirdangle.interp.hf_backend import HFLocal
    return HFLocal(model)


def make_backend(spec: str) -> Backend:
    """'claude:sonnet', 'codex:default', 'gemini:gemini-2.5-pro', or a CLI-free
    'claude-api:claude-opus-4-5' / 'openai-api:gpt-5' / 'gemini-api:gemini-2.5-pro' ..."""
    name, _, model = spec.partition(":")
    if name == "hf":
        return _hf_local(model)
    cls = {"claude": ClaudeCLI, "codex": CodexCLI, "gemini": GeminiCLI, "agy": AgyCLI, "omnirush": OmnirushCLI,
           "claude-api": ClaudeAPI, "openai-api": OpenAIAPI, "gemini-api": GeminiAPI, "nvidia-api": NvidiaAPI, "ollama": OllamaLocal}[name]
    return cls(model or "default")
