"""Provider-independent LLM client. Providers: ollama (default, local), openai (or any OpenAI-compatible server), anthropic, none."""
import json
import logging
import re
import time
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from ..config import get_settings

log = logging.getLogger("signalstack.ai")
T = TypeVar("T", bound=BaseModel)


class LLM:
    def __init__(self):
        self.s = get_settings()
        self.provider = self.s.ai_provider.lower().strip()
        self._checked: tuple[float, bool] = (0, False)

    @property
    def model(self) -> str:
        return {"ollama": self.s.ollama_model, "openai": self.s.openai_model, "anthropic": self.s.anthropic_model}.get(self.provider, "")

    @property
    def label(self) -> str:
        return f"{self.provider}:{self.model}" if self.model else "heuristic"

    def available(self) -> bool:
        if self.provider in ("", "none"):
            return False
        if time.time() - self._checked[0] < 30:
            return self._checked[1]
        ok = False
        try:
            if self.provider == "ollama":
                r = httpx.get(self.s.ollama_host.rstrip("/") + "/api/tags", timeout=3)
                ok = r.status_code == 200 and any(m.get("name", "").startswith(self.s.ollama_model.split(":")[0]) for m in r.json().get("models", []))
            elif self.provider == "openai":
                ok = bool(self.s.openai_api_key) or "api.openai.com" not in self.s.openai_base_url
            elif self.provider == "anthropic":
                ok = bool(self.s.anthropic_api_key)
        except Exception:  # unreachable provider => degrade gracefully
            ok = False
        self._checked = (time.time(), ok)
        return ok

    def status(self) -> dict:
        return {"provider": self.provider, "model": self.model, "available": self.available(), "mode": "ai" if self.available() else "heuristic"}

    def _chat(self, system: str, prompt: str) -> str:
        s, t = self.s, self.s.ai_timeout
        if self.provider == "ollama":
            r = httpx.post(s.ollama_host.rstrip("/") + "/api/chat", timeout=t, json={
                "model": s.ollama_model, "stream": False, "format": "json", "options": {"temperature": 0.2},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]})
            r.raise_for_status()
            return r.json()["message"]["content"]
        if self.provider == "openai":
            r = httpx.post(s.openai_base_url.rstrip("/") + "/chat/completions", timeout=t, headers={"Authorization": f"Bearer {s.openai_api_key}"}, json={
                "model": s.openai_model, "temperature": 0.2, "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]})
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        if self.provider == "anthropic":
            r = httpx.post("https://api.anthropic.com/v1/messages", timeout=t, headers={"x-api-key": s.anthropic_api_key, "anthropic-version": "2023-06-01"}, json={
                "model": s.anthropic_model, "max_tokens": 4000, "temperature": 0.2, "system": system, "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            return "".join(b.get("text", "") for b in r.json()["content"])
        raise RuntimeError("no provider")

    def json(self, system: str, prompt: str, model: type[T], retries: int = 1) -> T | None:
        """Ask for JSON matching `model`; validate with Pydantic; return None on any failure (callers fall back)."""
        if not self.available():
            return None
        schema = json.dumps(model.model_json_schema())[:3500]
        full = f"{prompt}\n\nRespond with ONLY a JSON object matching this JSON Schema (no markdown, no prose):\n{schema}"
        for attempt in range(retries + 1):
            try:
                raw = self._chat(system, full)
                m = re.search(r"\{.*\}", raw, re.S)
                return model.model_validate_json(m.group(0) if m else raw)
            except (ValidationError, ValueError) as e:
                log.warning("invalid LLM JSON (attempt %s): %s", attempt + 1, str(e)[:200])
                full += "\n\nYour previous reply was invalid JSON for the schema. Return valid JSON only."
            except Exception as e:  # network/provider failure
                log.warning("LLM call failed: %s", e)
                self._checked = (time.time(), False)
                return None
        return None


_llm: LLM | None = None


def get_llm() -> LLM:
    global _llm
    if _llm is None:
        _llm = LLM()
    return _llm
