import json
from pathlib import Path

import pytest

from app.data_loader import load_data

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
REQUIRED = {
    "id", "name", "easy_name", "blocks", "concerns", "effect", "difficulty",
    "cost", "apply_where", "how_to_release", "downsides", "faq", "sources",
    "verified_at",
}


def test_load_real_data():
    data = load_data(DATA_DIR)
    concern_ids = {c["id"] for c in data.concerns}
    assert len(data.services) >= 8
    for sid, svc in data.services.items():
        assert REQUIRED <= set(svc), sid
        assert set(svc["concerns"]) <= concern_ids, sid
    for sid in data.basic_set:
        assert sid in data.services
    guide = data.guides[("KB국민은행", "loan_block")]
    assert len(guide["steps"]) >= 3
    for step in guide["steps"]:
        assert {"no", "instruction", "screen_hint", "key_texts"} <= set(step)
    assert data.emergency["triggers"]
    assert data.whitelist


def test_invalid_service_raises(tmp_path):
    for name in ["concerns.json", "emergency.json", "whitelist.json", "basic_set.json"]:
        (tmp_path / name).write_text((DATA_DIR / name).read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "guides").mkdir()
    (tmp_path / "services.json").write_text(json.dumps([{"id": "x"}]), encoding="utf-8")
    with pytest.raises(ValueError):
        load_data(tmp_path)


def test_kb_demo_guide_has_sources_and_tips():
    data = load_data(DATA_DIR)
    guide = data.guides[("KB국민은행", "loan_block")]
    assert guide["tips"] and guide["sources"]
    assert ("예시은행", "loan_block") not in data.guides


def test_kb_guide_follows_real_app_screens():
    guide = load_data(DATA_DIR).guides[("KB국민은행", "loan_block")]
    texts = " ".join(t for s in guide["steps"] for t in s["key_texts"])
    assert "보안서비스" in texts and "여신성 금융거래 안심차단 신청" in texts
    assert "대출+카드 발급 모두차단" in texts
    assert "금융사기 예방센터" not in " ".join(s["instruction"] for s in guide["steps"])


def test_kb_guide_has_only_verified_steps():
    guide = load_data(DATA_DIR).guides[("KB국민은행", "loan_block")]
    assert [s["no"] for s in guide["steps"]] == [1, 2, 3, 4, 5, 6, 7]
    assert all(s["key_texts"] for s in guide["steps"])
    assert any("인증번호" in t for t in guide["tips"])


def test_kb_guide_steps_have_existing_safe_images():
    import re
    guide = load_data(DATA_DIR).guides[("KB국민은행", "loan_block")]
    assets = DATA_DIR.parent.parent / "frontend" / "assets"
    for step in guide["steps"]:
        image = step["image"]
        assert re.fullmatch(r"[a-z0-9_/]+\.webp", image), image  # 경로 조작 방지
        assert (assets / image).is_file(), image


def test_guide_image_path_is_validated(tmp_path):
    import shutil
    shutil.copytree(DATA_DIR, tmp_path / "data")
    p = tmp_path / "data" / "guides" / "KB국민은행__loan_block.json"
    g = json.loads(p.read_text(encoding="utf-8"))
    g["steps"][0]["image"] = "../../etc/passwd"
    p.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError):
        load_data(tmp_path / "data")
