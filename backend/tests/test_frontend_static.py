"""배포 시 백엔드가 프론트 화면 파일도 함께 내보낸다."""
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.ai_gateway import LLMClient
from app.main import create_app


def _client(tmp_path, frontend_dir):
    settings = Settings(db_path=str(tmp_path / "s.db"), frontend_dir=frontend_dir)
    return TestClient(create_app(settings, LLMClient("none", "", None)))


def test_serves_frontend_index_and_assets(tmp_path):
    front = tmp_path / "front"
    (front / "assets").mkdir(parents=True)
    (front / "index.html").write_text("<p>안심길잡이</p>", encoding="utf-8")
    (front / "assets" / "a.txt").write_text("ok", encoding="utf-8")
    client = _client(tmp_path, front)

    r = client.get("/")
    assert r.status_code == 200 and "안심길잡이" in r.text
    assert client.get("/assets/a.txt").text == "ok"
    # API 경로는 그대로 동작한다
    assert client.get("/health").json() == {"status": "ok"}
    assert client.post("/api/session").status_code == 200


def test_missing_frontend_dir_is_ignored(tmp_path):
    client = _client(tmp_path, tmp_path / "nope")
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/").status_code == 404
