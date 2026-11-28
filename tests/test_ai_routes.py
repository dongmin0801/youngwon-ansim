from pathlib import Path

from app.core.qa import NOT_FOUND_TEXT, WRAP_UP_TEXT, answer
from app.core.vision import LOW_CONFIDENCE_TEXT, match_step
from app.data_loader import load_data
from app.core.ai_gateway import LLMClient
from tests.conftest import FakeLLM

DATA = load_data(Path(__file__).resolve().parent.parent / "data")
LOAN = DATA.services["loan_block"]
GUIDE = DATA.guides[("KB국민은행", "loan_block")]
NONE = LLMClient("none", "", None)
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 100


# --- 질의응답 ---

def test_faq_match_without_llm():
    r = answer("이거 켜면 대출 못 받나요?", LOAN, NONE)
    assert r.found is True
    assert "해제" in r.text
    assert r.sources


def test_unknown_question_without_llm_is_not_found():
    r = answer("오늘 날씨 어때요?", LOAN, NONE)
    assert r.found is False
    assert r.text == NOT_FOUND_TEXT


def test_llm_not_found_marker_maps_to_fixed_text():
    r = answer("수수료 얼마예요?", LOAN, FakeLLM(text="NOT_FOUND"))
    assert r.text == NOT_FOUND_TEXT and r.found is False


def test_llm_answer_is_sanitized():
    r = answer("어떻게 해요?", LOAN, FakeLLM(text="인증번호를 알려주시면 대신 해 드릴게요"))
    assert "인증번호를 알려" not in r.text


def test_llm_failure_falls_back_to_faq():
    r = answer("이거 켜면 대출 못 받나요?", LOAN, FakeLLM(text=None))
    assert r.found is True


def test_chat_route_wraps_up_on_fourth_repeat(client, sid):
    body = {"session_id": sid, "message": "이거 켜면 대출 못 받나요?", "service_id": "loan_block"}
    for _ in range(3):
        assert client.post("/api/chat", json=body).json()["answer"] != WRAP_UP_TEXT
    assert client.post("/api/chat", json=body).json()["answer"] == WRAP_UP_TEXT


def test_chat_route_emergency(client, sid):
    r = client.post("/api/chat", json={"session_id": sid, "message": "방금 링크 눌렀어요"}).json()
    assert r["mode"] == "emergency"
    assert r["emergency_steps"]


def test_chat_route_unknown_service_404(client, sid):
    r = client.post("/api/chat", json={"session_id": sid, "message": "질문", "service_id": "nope"})
    assert r.status_code == 404


# --- 스크린샷 ---

def test_vision_match_uses_data_instruction():
    m = match_step(PNG, "image/png", GUIDE, FakeLLM(json_result={"step": 2, "confidence": 0.9}))
    assert m.step_no == 2
    assert m.instruction == GUIDE["steps"][1]["instruction"]


def test_vision_out_of_range_step_is_low_confidence():
    m = match_step(PNG, "image/png", GUIDE, FakeLLM(json_result={"step": 99, "confidence": 0.95}))
    assert m.step_no is None and m.instruction == LOW_CONFIDENCE_TEXT


def test_vision_low_confidence():
    m = match_step(PNG, "image/png", GUIDE, FakeLLM(json_result={"step": 2, "confidence": 0.3}))
    assert m.step_no is None


def test_vision_garbage_confidence_is_low_confidence():
    m = match_step(PNG, "image/png", GUIDE, FakeLLM(json_result={"step": "2", "confidence": "high"}))
    assert m.step_no is None


def _upload(client, sid, content=PNG, mime="image/png"):
    return client.post("/api/screenshot",
                       data={"session_id": sid, "service_id": "loan_block", "bank": "KB국민은행"},
                       files={"file": ("s.png", content, mime)})


def test_screenshot_route_without_llm_returns_first_step(client, sid):
    r = _upload(client, sid)
    assert r.status_code == 200
    assert r.json()["instruction"] == GUIDE["steps"][0]["instruction"]
    assert r.json()["ai_used"] is False


def test_screenshot_route_with_llm(make_client):
    c = make_client(FakeLLM(json_result={"step": 3, "confidence": 0.8}))
    s = c.post("/api/session").json()["session_id"]
    assert _upload(c, s).json()["step_no"] == 3


def test_screenshot_too_large_is_400(client, sid):
    assert _upload(client, sid, content=b"0" * (5 * 1024 * 1024 + 1)).status_code == 400


def test_screenshot_non_image_is_400(client, sid):
    assert _upload(client, sid, content=b"hello", mime="text/plain").status_code == 400


def test_screenshot_unknown_bank_is_404(client, sid):
    r = client.post("/api/screenshot",
                    data={"session_id": sid, "service_id": "loan_block", "bank": "없는은행"},
                    files={"file": ("s.png", PNG, "image/png")})
    assert r.status_code == 404


# --- 리뷰 수정: 채팅 LLM 긴급 판별, 스크린샷 스레드풀 ---

def test_chat_uses_llm_emergency_when_no_rule_matches(make_client):
    c = make_client(FakeLLM(text="일반 답변", json_result={"concern_ids": [], "is_emergency": True}))
    s = c.post("/api/session").json()["session_id"]
    r = c.post("/api/chat", json={"session_id": s, "message": "누가 시키는 대로 지금 하고 있어요"}).json()
    assert r["mode"] == "emergency"


def test_screenshot_vision_runs_in_threadpool(make_client, monkeypatch):
    import app.routers.ai as ai_router
    calls = []

    async def fake_pool(fn, *args, **kwargs):
        calls.append(fn.__name__)
        return fn(*args, **kwargs)

    monkeypatch.setattr(ai_router, "run_in_threadpool", fake_pool, raising=False)
    c = make_client(FakeLLM(json_result={"step": 1, "confidence": 0.9}))
    s = c.post("/api/session").json()["session_id"]
    assert _upload(c, s).status_code == 200
    assert calls == ["match_step"]
