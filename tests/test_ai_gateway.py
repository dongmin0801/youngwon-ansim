import json

import httpx

from app.core.ai_gateway import LLMClient, get_llm
from app.config import Settings


def transport(status, payload, seen=None):
    def handler(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json=payload)
    return httpx.MockTransport(handler)


def test_anthropic_text_response():
    seen = []
    llm = LLMClient("anthropic", "m", "key", transport(200, {"content": [{"type": "text", "text": "안녕"}]}, seen))
    assert llm.complete("sys", "hi") == "안녕"
    assert seen[0].url.host == "api.anthropic.com"
    assert seen[0].headers["x-api-key"] == "key"


def test_openai_text_response():
    llm = LLMClient("openai", "m", "key", transport(200, {"choices": [{"message": {"content": "hi"}}]}))
    assert llm.complete("sys", "hi") == "hi"


def test_image_is_sent_as_base64_block():
    seen = []
    llm = LLMClient("anthropic", "m", "key", transport(200, {"content": [{"type": "text", "text": "ok"}]}, seen))
    llm.complete("sys", "look", image=(b"\x89PNG", "image/png"))
    body = json.loads(seen[0].content)
    blocks = body["messages"][0]["content"]
    assert any(b.get("type") == "image" for b in blocks)


def test_provider_none_makes_no_request():
    seen = []
    llm = LLMClient("none", "m", None, transport(200, {}, seen))
    assert llm.enabled is False
    assert llm.complete("sys", "hi") is None
    assert seen == []


def test_missing_key_disables_client():
    assert LLMClient("anthropic", "m", None).enabled is False


def test_server_error_returns_none():
    llm = LLMClient("anthropic", "m", "key", transport(500, {"error": "x"}))
    assert llm.complete("sys", "hi") is None


def test_timeout_returns_none():
    def handler(request):
        raise httpx.ReadTimeout("slow", request=request)
    llm = LLMClient("openai", "m", "key", httpx.MockTransport(handler))
    assert llm.complete("sys", "hi") is None


def test_complete_json_parses_fenced_json():
    text = '```json\n{"a": 1}\n```'
    llm = LLMClient("anthropic", "m", "key", transport(200, {"content": [{"type": "text", "text": text}]}))
    assert llm.complete_json("sys", "hi") == {"a": 1}


def test_complete_json_returns_none_on_garbage():
    llm = LLMClient("anthropic", "m", "key", transport(200, {"content": [{"type": "text", "text": "not json"}]}))
    assert llm.complete_json("sys", "hi") is None


def test_get_llm_defaults_to_disabled(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert get_llm(Settings.from_env()).enabled is False
