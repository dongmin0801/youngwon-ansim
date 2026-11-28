from fastapi import APIRouter, Depends

from app.core.safety import sanitize
from app.deps import Context, ctx, require_service, require_session
from app.schemas import ProgressIn, SessionOut

router = APIRouter(prefix="/api")


@router.post("/session", response_model=SessionOut)
def create_session(c: Context = Depends(ctx)):
    return {"session_id": c.store.create_session()}


@router.get("/concerns")
def concerns(c: Context = Depends(ctx)):
    return c.data.concerns


@router.patch("/progress")
def set_progress(body: ProgressIn, c: Context = Depends(ctx)):
    require_session(c, body.session_id)
    require_service(c, body.service_id)
    c.store.set_progress(body.session_id, body.service_id, body.status)
    return {"ok": True, "progress": c.store.get_progress(body.session_id)}


@router.get("/summary")
def summary(session_id: str, c: Context = Depends(ctx)):
    require_session(c, session_id)
    progress = c.store.get_progress(session_id)
    def with_status(status: str) -> list[dict]:
        return [c.data.services[sid] for sid, st in sorted(progress.items())
                if st == status and sid in c.data.services]

    protected = [{"id": s["id"], "name": s["name"], "blocks": s["blocks"]}
                 for s in with_status("done") if s["kind"] in ("prevent", "both")]
    checked = [{"id": sid, "name": c.data.services[sid]["name"]}
               for sid in c.store.get_checked(session_id) if sid in c.data.services]
    preventable = [s for s in c.data.services.values() if s["kind"] in ("prevent", "both")]
    remaining = len(preventable) - len(protected)
    if protected:
        message = f"지금 {len(protected)}가지 보호 장치로 대표적인 피해 유형에 대비하고 있어요. 지금은 충분히 하셨어요."
    else:
        message = "아직 켠 보호 장치가 없어요. 추천 항목 하나부터 시작해 보세요."
    return {"protected": protected, "checked": checked, "remaining": remaining,
            "message": sanitize(message, c.data.whitelist)}
