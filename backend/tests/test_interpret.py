from pathlib import Path

from app.core.interpret import interpret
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
    assert "사기" not in interpret(PNG, "image/png", MSAFER, llm, WL).summary


def test_safe_claim_in_summary_is_replaced():
    llm = FakeLLM(json_result={"items": [], "summary": "모두 정상이라 안전합니다."})
    assert "안전" not in interpret(PNG, "image/png", MSAFER, llm, WL).summary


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
    r = client.post("/api/screenshot", data={"session_id": sid, "service_id": "loan_block", "bank": "KB국민은행"},
                    files={"file": ("s.webp", wav, "image/webp")})
    assert r.status_code == 400


# --- 리뷰 수정: 이름 유출, 판정 문구, 고정 요약 ---
import pytest


@pytest.mark.parametrize("item", [
    "홍길동 명의 KT 휴대폰 1대",
    "김철수님 SKT 010-****-5678",
    "홍길동 휴대폰 1대",
    "명의도용이 확인된 KT 휴대폰 1대",
])
def test_items_with_names_or_free_text_are_dropped(item):
    llm = FakeLLM(json_result={"items": [item], "summary": "x"})
    assert interpret(PNG, "image/png", MSAFER, llm, WL).items == []


@pytest.mark.parametrize("item,expected", [
    ("KT 휴대폰 1대", "KT 휴대폰 1대"),
    ("SK텔레콤 휴대폰 2대", "SK텔레콤 휴대폰 2대"),
    ("국민은행 입출금 계좌 2개", "국민은행 입출금 계좌 2개"),
])
def test_well_formed_items_are_kept(item, expected):
    llm = FakeLLM(json_result={"items": [item], "summary": "x"})
    assert interpret(PNG, "image/png", MSAFER, llm, WL).items == [expected]


@pytest.mark.parametrize("summary", [
    "홍길동님 명의로 2대가 있어요",
    "이상 없어요. 걱정하지 않으셔도 괜찮아요.",
    "명의도용이 확인됐어요. 위험해요.",
])
def test_llm_summary_is_never_passed_through(summary):
    llm = FakeLLM(json_result={"items": ["KT 휴대폰 1대"], "summary": summary})
    out = interpret(PNG, "image/png", MSAFER, llm, WL).summary
    assert summary not in out and "홍길동" not in out
    assert "1개" in out


# --- KB 전체계좌조회 화면처럼 '예금·적금', '외화·골드'로 묶어 보여 주는 경우 ---
LOOKUP = DATA.services["account_lookup"]


@pytest.mark.parametrize("item,expected", [
    ("KB국민은행 예금·적금 계좌 1개", "KB국민은행 예금·적금 계좌 1개"),
    ("KB국민은행 예금·적금 1개", "KB국민은행 예금·적금 계좌 1개"),
    ("KB국민은행 예금/적금 계좌 1개", "KB국민은행 예금·적금 계좌 1개"),
    ("KB국민은행 외화 계좌 1개", "KB국민은행 외화 계좌 1개"),
    ("KB국민은행 외화·골드 1개", "KB국민은행 외화 계좌 1개"),
    ("KB증권 증권 계좌 1개", "KB증권 증권 계좌 1개"),
])
def test_grouped_account_kinds_are_normalized(item, expected):
    llm = FakeLLM(json_result={"is_lookup": True, "items": [item]})
    assert interpret(PNG, "image/png", LOOKUP, llm, WL).items == [expected]


@pytest.mark.parametrize("item", [
    "KB국민은행 KB나라사랑우대통장 1개",   # 상품명은 종류 목록에 없어 빠진다
    "KB국민은행 홍길동 통장 1개",
    "KB국민은행 939302-01-364821 1개",
])
def test_product_names_people_and_numbers_are_still_dropped(item):
    llm = FakeLLM(json_result={"is_lookup": True, "items": [item]})
    assert interpret(PNG, "image/png", LOOKUP, llm, WL).items == []


def test_not_a_lookup_screen_gets_its_own_message():
    r = interpret(PNG, "image/png", LOOKUP, FakeLLM(json_result={"is_lookup": False, "items": []}), WL)
    assert r.items == [] and "조회 결과 화면이 아닌 것 같아요" in r.summary


def test_lookup_screen_with_nothing_presentable_says_so():
    r = interpret(PNG, "image/png", LOOKUP, FakeLLM(json_result={"is_lookup": True, "items": ["알 수 없는 것"]}), WL)
    assert r.items == [] and "조회 화면은 맞지만" in r.summary
