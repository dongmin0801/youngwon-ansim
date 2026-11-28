import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.ai_gateway import LLMClient
from app.main import create_app


class FakeLLM(LLMClient):
    """정해진 응답을 돌려주는 테스트용 LLM."""

    def __init__(self, text=None, json_result=None):
        super().__init__("fake", "fake", "fake")
        self.text = text
        self.json_result = json_result

    @property
    def enabled(self):
        return True

    def complete(self, system, user, image=None):
        return self.text

    def complete_json(self, system, user, image=None):
        return self.json_result


@pytest.fixture
def make_client(tmp_path):
    def _make(llm=None):
        settings = Settings(db_path=str(tmp_path / "api.db"))
        return TestClient(create_app(settings, llm or LLMClient("none", "", None)))
    return _make


@pytest.fixture
def client(make_client):
    return make_client()


@pytest.fixture
def sid(client):
    return client.post("/api/session").json()["session_id"]
