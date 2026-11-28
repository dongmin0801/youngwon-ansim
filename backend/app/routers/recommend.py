from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException

from app.core.classifier import classify
from app.core.recommender import recommend
from app.deps import Context, ctx, require_session
from app.schemas import RecommendIn

router = APIRouter(prefix="/api")


def emergency_payload(c: Context) -> dict:
    return {"mode": "emergency", "now": [], "later": [], "not_needed": [],
            "message": c.data.emergency["message"], "emergency_steps": c.data.emergency["steps"]}


@router.post("/recommend")
def recommend_route(body: RecommendIn, c: Context = Depends(ctx)):
    require_session(c, body.session_id)
    known = {x["id"] for x in c.data.concerns}
    unknown = [x for x in body.concern_ids if x not in known]
    if unknown:
        raise HTTPException(422, f"알 수 없는 걱정 유형: {unknown}")

    concern_ids = list(dict.fromkeys(body.concern_ids))
    emergency = "emergency" in concern_ids
    if body.free_text and body.free_text.strip():
        result = classify(body.free_text, c.data, c.llm)
        emergency = emergency or result.is_emergency
        concern_ids += [x for x in result.concern_ids if x not in concern_ids]

    c.store.save_choice(body.session_id, concern_ids, body.bank)
    if emergency:
        return emergency_payload(c)

    rec = recommend(c.data, concern_ids)
    existing = c.store.get_progress(body.session_id)
    for item in rec.now:
        if item["id"] not in existing:  # 이미 "했어요"인 항목을 되돌리지 않는다
            c.store.set_progress(body.session_id, item["id"], "recommended")
    return {"mode": "normal", "concern_ids": concern_ids, **asdict(rec)}
