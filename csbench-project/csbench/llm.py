"""
LLM backends. A model is addressed as  "<provider>:<model>"  e.g.

    anthropic:claude-haiku-5-5          (env ANTHROPIC_API_KEY)
    openai:gpt-4o-mini                  (env OPENAI_API_KEY, optional OPENAI_BASE_URL)
    ollama:qwen2.5-coder:7b             (local server, default http://localhost:11434/v1)
    compat:<model>                      (any OpenAI-compatible server: vLLM, Together, Groq, ...
                                         env COMPAT_BASE_URL, COMPAT_API_KEY)
    mock:strong | mock:medium | mock:weak   (SIMULATED model for pipeline testing - NOT science)

Only the standard library is used (urllib) so that workers have no dependencies.
"""
from __future__ import annotations

import json
import os
import socket
import urllib.error
import urllib.request


class LLMError(Exception):
    """retryable=True -> transient (429/5xx/timeout/network); False -> permanent for this job.
    fatal=True -> the worker itself is misconfigured (bad key): stop the worker."""

    def __init__(self, msg, retryable=True, fatal=False):
        super().__init__(msg)
        self.retryable = retryable
        self.fatal = fatal


def _post(url: str, headers: dict, body: dict, timeout: float) -> dict:
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode()[:400]
        except Exception:
            pass
        if e.code in (401, 403):
            raise LLMError(f"HTTP {e.code} auth error: {detail}", retryable=False, fatal=True)
        if e.code in (408, 409, 425, 429) or e.code >= 500 or e.code == 529:
            raise LLMError(f"HTTP {e.code}: {detail}", retryable=True)
        err = LLMError(f"HTTP {e.code}: {detail}", retryable=False)
        err.http_code, err.detail = e.code, detail
        raise err
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
        raise LLMError(f"network: {e}", retryable=True)


class AnthropicBackend:
    url = "https://api.anthropic.com/v1/messages"

    def __init__(self):
        self.key = os.environ.get("ANTHROPIC_API_KEY")
        if not self.key:
            raise LLMError("ANTHROPIC_API_KEY is not set", retryable=False, fatal=True)
        self.version = os.environ.get("ANTHROPIC_VERSION", "2023-06-01")
        self.send_temperature = {}   # model -> bool ; some newer models/API versions reject `temperature`

    def complete(self, prompt, *, model, max_tokens=1024, timeout=60.0):
        headers = {"x-api-key": self.key, "anthropic-version": self.version}
        use_temp = self.send_temperature.get(model, True)
        for _ in range(2):
            body = {"model": model, "max_tokens": max_tokens,
                    "messages": [{"role": "user", "content": prompt}]}
            if use_temp:
                body["temperature"] = float(os.environ.get("CSB_TEMPERATURE", "0"))
            try:
                data = _post(self.url, headers, body, timeout)
                break
            except LLMError as e:
                if use_temp and getattr(e, "http_code", 0) == 400 and "temperature" in getattr(e, "detail", ""):
                    use_temp = False          # retry once without temperature
                    self.send_temperature[model] = False
                    continue
                raise
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        u = data.get("usage", {})
        return text, {"in": u.get("input_tokens", 0), "out": u.get("output_tokens", 0)}


class OpenAICompatBackend:
    def __init__(self, base_url: str, key: str | None):
        self.base = base_url.rstrip("/")
        self.key = key
        self.variant = {}     # model -> 0: classic params, 1: max_completion_tokens/no temperature

    def complete(self, prompt, *, model, max_tokens=1024, timeout=60.0):
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        v = self.variant.get(model, 0)
        while True:
            body = {"model": model, "messages": [{"role": "user", "content": prompt}]}
            if v == 0:
                body.update(max_tokens=max_tokens, temperature=float(os.environ.get("CSB_TEMPERATURE", "0")))
            else:
                body.update(max_completion_tokens=max(max_tokens, 2048))
            try:
                data = _post(f"{self.base}/chat/completions", headers, body, timeout)
                break
            except LLMError as e:
                if v == 0 and getattr(e, "http_code", 0) == 400:
                    v = 1
                    self.variant[model] = 1
                    continue
                raise
        choice = (data.get("choices") or [{}])[0]
        text = (choice.get("message") or {}).get("content") or ""
        u = data.get("usage", {})
        return text, {"in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0)}


_CACHE: dict = {}


def get_backend(spec: str):
    """Return (backend, model_name) for a "provider:model" spec."""
    provider, _, model = spec.partition(":")
    if not model:
        raise LLMError(f"bad model spec {spec!r} (expected provider:model)", retryable=False, fatal=True)
    if provider not in _CACHE:
        if provider == "anthropic":
            _CACHE[provider] = AnthropicBackend()
        elif provider == "openai":
            _CACHE[provider] = OpenAICompatBackend(os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                                                   os.environ.get("OPENAI_API_KEY"))
        elif provider == "ollama":
            _CACHE[provider] = OpenAICompatBackend(os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"), None)
        elif provider == "compat":
            _CACHE[provider] = OpenAICompatBackend(os.environ["COMPAT_BASE_URL"], os.environ.get("COMPAT_API_KEY"))
        elif provider == "mock":
            from .mock_llm import MockBackend
            _CACHE[provider] = MockBackend()
        else:
            raise LLMError(f"unknown provider {provider!r}", retryable=False, fatal=True)
    return _CACHE[provider], model
