from pathlib import Path

from app.core.interpret import NEUTRAL_SUMMARY, interpret
from app.data_loader import load_data
from tests.conftest import FakeLLM

DATA = load_data(Path(__file__).resolve().parent.parent / "data")
MSAFER = DATA.services["msafer"]
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 100
WL = DATA.whitelist


def test_numbers_are_removed_from_items():
    llm = FakeLLM(json_result={"items": ["010-1234-5678 SKT 휴대폰", "KT 휴대폰 1대"], "summary": "휴대폰 2대가 보여요."})
    r = interpret(PNG, "image/png", MSAFER, llm, WL)
    assert all("5678" not in i and "1234" not in i for i in r.items)
    assert "KT 휴대폰 1대" in r.items


def test_verdict_in_summary_is_replaced():
    llm = FakeLLM(json_result={"items": ["SKT 휴대폰 1대"], "summary": "사기입니다. 바로 신고하세요."})
    assert interpret(PNG, "image/png", MSAFER, llm, WL).summary == NEUTRAL_SUMMARY


def test_safe_claim_in_summary_is_replaced():
    llm = FakeLLM(json_result={"items": [], "summary": "모두 정상이라 안전합니다."})
    assert interpret(PNG, "image/png", MSAFER, llm, WL).summary == NEUTRAL_SUMMARY


def test_broken_llm_output_gives_empty_items():
    r = interpret(PNG, "image/png", MSAFER, FakeLLM(json_result={"items": "oops"}), WL)
    assert r.items == [] and r.summary


def _upload(client, sid, content=PNG, mime="image/png", service_id="msafer"):
    return client.post("/api/check/interpret", data={"session_id": sid, "service_id": service_id},
                       files={"file": ("s.png", content, mime)})


def test_route_without_llm_returns_questions_only(client, sid):
    body = _upload(client, sid).json()
    assert body["ai_used"] is False and body["items"] == []
    assert body["questions"][0]["id"] == "unknown_phone"
    assert body["privacy_notice"]


def test_route_with_llm_uses_threadpool(make_client, monkeypatch):
    import app.routers.check as check_router
    calls = []

    async def fake_pool(fn, *args, **kwargs):
        calls.append(fn.__name__)
        return fn(*args, **kwargs)

    monkeypatch.setattr(check_router, "run_in_threadpool", fake_pool, raising=False)
    c = make_client(FakeLLM(json_result={"items": ["KT 휴대폰 1대"], "summary": "휴대폰 1대가 보여요."}))
    s = c.post("/api/session").json()["session_id"]
    body = _upload(c, s).json()
    assert body["ai_used"] is True and body["items"] == ["KT 휴대폰 1대"]
    assert calls == ["interpret"]


def test_route_prevention_service_is_404(client, sid):
    assert _upload(client, sid, service_id="loan_block").status_code == 404


def test_route_rejects_wav_disguised_as_webp(client, sid):
    wav = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"0" * 40
    assert _upload(client, sid, content=wav, mime="image/webp").status_code == 400


def test_screenshot_route_also_rejects_wav_disguised_as_webp(client, sid):
    wav = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"0" * 40
    r = client.post("/api/screenshot", data={"session_id": sid, "service_id": "loan_block", "bank": "예시은행"},
                    files={"file": ("s.webp", wav, "image/webp")})
    assert r.status_code == 400
