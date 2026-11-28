from pathlib import Path

from app.core.recommender import recommend
from app.data_loader import AppData, load_data

DATA = load_data(Path(__file__).resolve().parent.parent / "data")


def ids(items):
    return [i["id"] for i in items]


def test_identity_recommends_block_services():
    rec = recommend(DATA, ["identity"])
    assert "loan_block" in ids(rec.now)
    assert "account_block" in ids(rec.now)
    assert len(rec.now) <= 3


def test_recommend_is_deterministic():
    assert recommend(DATA, ["identity", "transfer"]) == recommend(DATA, ["identity", "transfer"])


def test_unrelated_service_goes_to_not_needed_with_reason():
    rec = recommend(DATA, ["identity"])
    nn = {i["id"]: i for i in rec.not_needed}
    assert "foreign_ip_block" in nn
    assert nn["foreign_ip_block"]["why"]


def test_empty_or_unsure_returns_basic_set():
    for choice in ([], ["unsure"]):
        rec = recommend(DATA, choice)
        assert ids(rec.now) == DATA.basic_set[:3]


def test_now_items_carry_reason_and_downside():
    item = recommend(DATA, ["identity"]).now[0]
    assert "걱정" in item["reason"]
    assert item["downside"]


def test_low_scoring_concern_still_gets_one_now_item():
    rec = recommend(DATA, ["call"])
    assert ids(rec.now) == ["malware_scan"]


def _svc(sid, cost):
    return {"id": sid, "name": sid, "easy_name": sid, "concerns": {"transfer": 3},
            "effect": 3, "difficulty": 1, "cost": cost, "downsides": [], "kind": "prevent"}


def test_paid_service_ranks_below_equal_free_one():
    data = AppData(concerns=DATA.concerns, emergency={}, whitelist=[], basic_set=[],
                   services={"a_paid": _svc("a_paid", 1650), "b_free": _svc("b_free", 0)})
    order = ids(recommend(data, ["transfer"]).now) + ids(recommend(data, ["transfer"]).later)
    assert order.index("b_free") < order.index("a_paid")
