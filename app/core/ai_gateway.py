"""모든 LLM 호출이 지나가는 단일 창구. 실패하면 예외 대신 None을 돌려준다."""
import base64
import json
import re

import httpx

from app.config import Settings

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
OPENAI_URL = "https://api.openai.com/v1/chat/completions"
TIMEOUT = 20.0
_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


class LLMClient:
    def __init__(self, provider: str, model: str, api_key: str | None,
                 transport: httpx.BaseTransport | None = None):
        self.provider = provider
        self.model = model
        self.api_key = api_key
        self._transport = transport

    @property
    def enabled(self) -> bool:
        return self.provider in ("anthropic", "openai") and bool(self.api_key)

    def _anthropic(self, system: str, user: str, image) -> tuple[str, dict, dict]:
        content = []
        if image:
            data, mime = image
            content.append({"type": "image", "source": {
                "type": "base64", "media_type": mime, "data": base64.b64encode(data).decode()}})
        content.append({"type": "text", "text": user})
        body = {"model": self.model, "max_tokens": 800, "system": system,
                "messages": [{"role": "user", "content": content}]}
        headers = {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"}
        return ANTHROPIC_URL, headers, body

    def _openai(self, system: str, user: str, image) -> tuple[str, dict, dict]:
        content = [{"type": "text", "text": user}]
        if image:
            data, mime = image
            url = f"data:{mime};base64,{base64.b64encode(data).decode()}"
            content.append({"type": "image_url", "image_url": {"url": url}})
        body = {"model": self.model, "max_tokens": 800,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": content}]}
        return OPENAI_URL, {"Authorization": f"Bearer {self.api_key}"}, body

    def complete(self, system: str, user: str, image: tuple[bytes, str] | None = None) -> str | None:
        if not self.enabled:
            return None
        build = self._anthropic if self.provider == "anthropic" else self._openai
        url, headers, body = build(system, user, image)
        try:
            with httpx.Client(transport=self._transport, timeout=TIMEOUT) as client:
                resp = client.post(url, headers=headers, json=body)
            if resp.status_code != 200:
                return None
            payload = resp.json()
            if self.provider == "anthropic":
                return "".join(b.get("text", "") for b in payload["content"] if b.get("type") == "text")
            return payload["choices"][0]["message"]["content"]
        except Exception:  # 네트워크·형식 오류는 모두 대체 모드로
            return None

    def complete_json(self, system: str, user: str, image: tuple[bytes, str] | None = None) -> dict | None:
        text = self.complete(system, user, image)
        if not text:
            return None
        match = _FENCE.search(text)
        raw = match.group(1) if match else text.strip()
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            return None
        return value if isinstance(value, dict) else None


def get_llm(settings: Settings) -> LLMClient:
    return LLMClient(settings.llm_provider, settings.llm_model, settings.api_key)
