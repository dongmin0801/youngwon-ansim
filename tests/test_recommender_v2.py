from pathlib import Path

from app.core.recommender import recommend
from app.data_loader import load_data

DATA = load_data(Path(__file__).resolve().parent.parent / "data")
ALL_CONCERN_SETS = [[c["id"]] for c in DATA.concerns if c["id"] != "emergency"] + [[]]


def ids(items):
    return [i["id"] for i in items]


def test_identity_offers_checks():
    checks = ids(recommend(DATA, ["identity"]).checks)
    assert "msafer" in checks and "account_lookup" in checks


def test_leaked_offers_eprivacy_check():
    assert "eprivacy" in ids(recommend(DATA, ["leaked"]).checks)


def test_check_items_carry_how_to():
    item = recommend(DATA, ["identity"]).checks[0]
    assert item["check_how"] and item["easy_name"]


def test_pure_check_services_are_not_prevention_recommendations():
    rec = recommend(DATA, ["identity"])
    assert "account_lookup" not in ids(rec.now) + ids(rec.later)


def test_emergency_kind_never_appears_in_normal_recommendations():
    for concerns in ALL_CONCERN_SETS:
        rec = recommend(DATA, concerns)
        every = ids(rec.now) + ids(rec.later) + ids(rec.not_needed) + ids(rec.checks)
        assert "account_stop_all" not in every, concerns


def test_api_response_includes_checks(client, sid):
    body = client.post("/api/recommend", json={"session_id": sid, "concern_ids": ["identity"]}).json()
    assert "msafer" in ids(body["checks"])
