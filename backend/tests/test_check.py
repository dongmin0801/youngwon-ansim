from pathlib import Path

from app.core.checker import evaluate
from app.data_loader import load_data

DATA = load_data(Path(__file__).resolve().parent.parent / "data")
LOOKUP = DATA.services["account_lookup"]


def test_all_no_means_nothing_found():
    r = evaluate(LOOKUP, {"unknown_account": False}, DATA)
    assert r.found is False
    assert "이상한 항목은 없어요" in r.message
    assert r.actions == []


def test_yes_returns_action_and_suggests_prevention():
    r = evaluate(LOOKUP, {"unknown_account": True}, DATA)
    assert r.found is True
    assert r.actions == [LOOKUP["check_questions"][0]["if_yes"]]
    assert "account_block" in r.suggested and "loan_block" in r.suggested


def test_result_never_claims_fraud_or_safety():
    for answers in ({"unknown_account": True}, {"unknown_account": False}):
        r = evaluate(LOOKUP, answers, DATA)
        assert "사기입니다" not in r.message and "안전합니다" not in r.message


def _answer(client, sid, service_id, answers):
    return client.post("/api/check/answer",
                       json={"session_id": sid, "service_id": service_id, "answers": answers})


def test_route_marks_check_done(client, sid):
    r = _answer(client, sid, "account_lookup", {"unknown_account": False})
    assert r.status_code == 200 and r.json()["found"] is False
    summary = client.get("/api/summary", params={"session_id": sid}).json()
    assert "account_lookup" in [p["id"] for p in summary["checked"]]
    assert "account_lookup" not in [p["id"] for p in summary["protected"]]


def test_route_unknown_question_is_422(client, sid):
    assert _answer(client, sid, "account_lookup", {"nope": True}).status_code == 422


def test_route_non_bool_answer_is_422(client, sid):
    assert _answer(client, sid, "account_lookup", {"unknown_account": "yes"}).status_code == 422


def test_route_missing_answer_is_422(client, sid):
    assert _answer(client, sid, "account_lookup", {}).status_code == 422


def test_route_prevention_service_is_404(client, sid):
    assert _answer(client, sid, "loan_block", {"x": True}).status_code == 404


def test_route_get_questions(client):
    body = client.get("/api/check/account_lookup").json()
    assert body["questions"][0]["id"] == "unknown_account"
    assert "if_yes" not in body["questions"][0]


def test_checking_a_both_service_does_not_count_as_protection(client, sid):
    _answer(client, sid, "msafer", {"unknown_phone": False})
    summary = client.get("/api/summary", params={"session_id": sid}).json()
    assert "msafer" in [p["id"] for p in summary["checked"]]
    assert "msafer" not in [p["id"] for p in summary["protected"]]


def test_check_after_turning_on_both_service_keeps_protection(client, sid):
    client.patch("/api/progress", json={"session_id": sid, "service_id": "msafer", "status": "done"})
    _answer(client, sid, "msafer", {"unknown_phone": False})
    summary = client.get("/api/summary", params={"session_id": sid}).json()
    assert "msafer" in [p["id"] for p in summary["protected"]]
    assert "msafer" in [p["id"] for p in summary["checked"]]


def test_turning_on_after_check_keeps_checked(client, sid):
    _answer(client, sid, "msafer", {"unknown_phone": False})
    client.patch("/api/progress", json={"session_id": sid, "service_id": "msafer", "status": "done"})
    summary = client.get("/api/summary", params={"session_id": sid}).json()
    assert "msafer" in [p["id"] for p in summary["checked"]]
