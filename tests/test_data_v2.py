import json
from pathlib import Path

import pytest

from app.data_loader import load_data

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA = load_data(DATA_DIR)


def test_every_service_has_kind_and_verify_status():
    for sid, s in DATA.services.items():
        assert s["kind"] in {"prevent", "check", "both", "emergency"}, sid
        assert s["verify_status"] in {"확인됨", "확인 필요"}, sid


def test_check_services_have_unique_questions():
    for sid, s in DATA.services.items():
        if s["kind"] in ("check", "both"):
            ids = [q["id"] for q in s["check_questions"]]
            assert ids and len(ids) == len(set(ids)), sid
            assert s["check_how"], sid
            for q in s["check_questions"]:
                assert q["text"] and q["if_yes"], sid


def test_v2_check_services_exist():
    for sid in ("account_lookup", "msafer", "eprivacy"):
        assert DATA.services[sid]["kind"] in ("check", "both")


def test_account_stop_all_is_emergency_kind():
    assert DATA.services["account_stop_all"]["kind"] == "emergency"


def test_invalid_kind_raises(tmp_path):
    for name in ["concerns.json", "emergency.json", "whitelist.json", "basic_set.json"]:
        (tmp_path / name).write_text((DATA_DIR / name).read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "guides").mkdir()
    services = json.loads((DATA_DIR / "services.json").read_text(encoding="utf-8"))
    services[0]["kind"] = "weird"
    (tmp_path / "services.json").write_text(json.dumps(services, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError):
        load_data(tmp_path)
