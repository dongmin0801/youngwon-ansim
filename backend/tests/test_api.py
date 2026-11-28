def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_concerns_list(client):
    ids = [c["id"] for c in client.get("/api/concerns").json()]
    assert "identity" in ids and "emergency" in ids


def test_full_flow_recommend_progress_summary(client, sid):
    rec = client.post("/api/recommend", json={"session_id": sid, "concern_ids": ["identity"]}).json()
    assert rec["mode"] == "normal"
    assert "loan_block" in [i["id"] for i in rec["now"]]

    r = client.patch("/api/progress", json={"session_id": sid, "service_id": "loan_block", "status": "done"})
    assert r.status_code == 200

    summary = client.get("/api/summary", params={"session_id": sid}).json()
    assert [p["id"] for p in summary["protected"]] == ["loan_block"]
    assert summary["remaining"] >= 1
    assert "100%" not in summary["message"]


def test_free_text_emergency_overrides_normal_concern(client, sid):
    rec = client.post("/api/recommend", json={
        "session_id": sid, "concern_ids": ["identity"], "free_text": "검찰이라고 해서 돈 보냈어요"}).json()
    assert rec["mode"] == "emergency"
    assert rec["emergency_steps"]
    assert rec["now"] == []


def test_emergency_concern_selected_returns_emergency(client, sid):
    rec = client.post("/api/recommend", json={"session_id": sid, "concern_ids": ["emergency"]}).json()
    assert rec["mode"] == "emergency"


def test_free_text_adds_concerns(client, sid):
    rec = client.post("/api/recommend", json={
        "session_id": sid, "concern_ids": [], "free_text": "대출이 몰래 생길까 무서워요"}).json()
    assert "loan_block" in [i["id"] for i in rec["now"]]


def test_unknown_concern_is_422(client, sid):
    r = client.post("/api/recommend", json={"session_id": sid, "concern_ids": ["nope"]})
    assert r.status_code == 422


def test_unknown_session_is_404(client):
    r = client.post("/api/recommend", json={"session_id": "nope", "concern_ids": ["identity"]})
    assert r.status_code == 404


def test_services_grouped_by_concern(client):
    groups = client.get("/api/services").json()
    identity = next(g for g in groups if g["concern_id"] == "identity")
    assert "loan_block" in [s["id"] for s in identity["services"]]


def test_service_detail_and_404(client):
    detail = client.get("/api/services/loan_block").json()
    assert detail["downsides"] and detail["sources"] and detail["verified_at"]
    assert client.get("/api/services/nope").status_code == 404


def test_guide_and_unknown_bank(client):
    g = client.get("/api/services/loan_block/guide", params={"bank": "KB국민은행"}).json()
    assert g["steps"][0]["no"] == 1
    assert client.get("/api/services/loan_block/guide", params={"bank": "없는은행"}).status_code == 404


def test_guide_banks_listed(client):
    assert "KB국민은행" in client.get("/api/services/loan_block/guide/banks").json()


def test_progress_unknown_service_is_404(client, sid):
    r = client.patch("/api/progress", json={"session_id": sid, "service_id": "nope", "status": "done"})
    assert r.status_code == 404


def test_progress_bad_status_is_422(client, sid):
    r = client.patch("/api/progress", json={"session_id": sid, "service_id": "loan_block", "status": "x"})
    assert r.status_code == 422


def test_emergency_endpoint(client):
    body = client.get("/api/emergency").json()
    assert body["steps"][0]["text"].startswith("112")


def test_rerecommend_does_not_revert_done(client, sid):
    body = {"session_id": sid, "concern_ids": ["identity"]}
    client.post("/api/recommend", json=body)
    client.patch("/api/progress", json={"session_id": sid, "service_id": "loan_block", "status": "done"})
    client.post("/api/recommend", json=body)
    summary = client.get("/api/summary", params={"session_id": sid}).json()
    assert "loan_block" in [p["id"] for p in summary["protected"]]


def test_emergency_endpoint_hides_trigger_list(client):
    assert "triggers" not in client.get("/api/emergency").json()


def test_services_catalog_items_carry_kind(client):
    groups = client.get("/api/services").json()
    items = [s for g in groups for s in g["services"]]
    assert all(s["kind"] in {"prevent", "check", "both", "emergency"} for s in items)
    stop = [s for s in items if s["id"] == "account_stop_all"]
    assert stop and stop[0]["kind"] == "emergency"
