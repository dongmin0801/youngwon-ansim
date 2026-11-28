"""LLM 키 없이 시연할 때 쓰는 데모 모드. 응답에 demo: true를 붙여 실제 AI 결과와 구분한다."""
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.ai_gateway import LLMClient
from app.main import create_app

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 100


@pytest.fixture
def demo(tmp_path):
    c = TestClient(create_app(Settings(db_path=str(tmp_path / "d.db"), demo_mode=True), LLMClient("none", "", None)))
    sid = c.post("/api/session").json()["session_id"]
    return c, sid


def test_demo_interpret_returns_prepared_items(demo):
    c, sid = demo
    body = c.post("/api/check/interpret", data={"session_id": sid, "service_id": "account_lookup"},
                  files={"file": ("s.png", PNG, "image/png")}).json()
    assert body["demo"] is True and body["ai_used"] is False
    assert body["items"] and all("계좌" in i for i in body["items"])
    assert "개 항목을 읽었어요" in body["summary"]


def test_demo_screenshot_uses_step_number_in_filename(demo):
    c, sid = demo
    body = c.post("/api/screenshot", data={"session_id": sid, "service_id": "loan_block", "bank": "KB국민은행"},
                  files={"file": ("kb_step3.png", PNG, "image/png")}).json()
    assert body["demo"] is True and body["step_no"] == 3
    assert "금융거래 안심차단 설정" in body["instruction"]


def test_demo_screenshot_without_number_falls_back_to_first_step(demo):
    c, sid = demo
    body = c.post("/api/screenshot", data={"session_id": sid, "service_id": "loan_block", "bank": "KB국민은행"},
                  files={"file": ("photo.png", PNG, "image/png")}).json()
    assert body["step_no"] is None and body["demo"] is True


def test_demo_screenshot_out_of_range_number(demo):
    c, sid = demo
    body = c.post("/api/screenshot", data={"session_id": sid, "service_id": "loan_block", "bank": "KB국민은행"},
                  files={"file": ("step99.png", PNG, "image/png")}).json()
    assert body["step_no"] is None


def test_normal_mode_has_no_demo_flag(client, sid):
    body = client.post("/api/check/interpret", data={"session_id": sid, "service_id": "msafer"},
                       files={"file": ("s.png", PNG, "image/png")}).json()
    assert body["demo"] is False and body["items"] == []


def test_demo_mode_from_env(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    assert Settings.from_env().demo_mode is True
    monkeypatch.setenv("DEMO_MODE", "0")
    assert Settings.from_env().demo_mode is False


def test_every_prepared_demo_item_passes_the_real_format_check():
    from pathlib import Path
    from app.core.interpret import demo_interpretation
    from app.data_loader import load_data
    data = load_data(Path(__file__).resolve().parent.parent / "data")
    for sid, items in data.demo["interpret"].items():
        assert sid in data.services
        assert demo_interpretation(items).items == items, sid
