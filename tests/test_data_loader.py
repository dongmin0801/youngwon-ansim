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
