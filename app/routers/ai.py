from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.core.classifier import classify, is_emergency_by_rule
from app.core.qa import WRAP_UP_TEXT, answer
from app.core.vision import match_step
from app.deps import Context, ctx, require_service, require_session
from app.schemas import ChatIn

router = APIRouter(prefix="/api")

MAX_BYTES = 5 * 1024 * 1024
MAGIC = {
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/webp": (b"RIFF",),
}


@router.post("/chat")
def chat(body: ChatIn, c: Context = Depends(ctx)):
    require_session(c, body.session_id)
    service = require_service(c, body.service_id) if body.service_id else None

    emergency = is_emergency_by_rule(body.message, c.data.emergency["triggers"])
    if not emergency and c.llm.enabled:  # 규칙이 못 잡은 경우 LLM이 보조 판별
        emergency = classify(body.message, c.data, c.llm).is_emergency
    if emergency:
        return {"mode": "emergency", "answer": c.data.emergency["message"],
                "emergency_steps": c.data.emergency["steps"], "sources": [], "found": True}

    if c.store.bump_question(body.session_id, body.message) > 3:
        return {"mode": "normal", "answer": WRAP_UP_TEXT, "sources": [], "found": True}

    result = answer(body.message, service, c.llm,
                    all_services=list(c.data.services.values()), whitelist=c.data.whitelist)
    return {"mode": "normal", "answer": result.text, "sources": result.sources, "found": result.found}


@router.post("/screenshot")
async def screenshot(session_id: str = Form(...), service_id: str = Form(...), bank: str = Form(...),
                     file: UploadFile = File(...), c: Context = Depends(ctx)):
    require_session(c, session_id)
    require_service(c, service_id)
    guide = c.data.guides.get((bank, service_id))
    if guide is None:
        raise HTTPException(404, "이 은행의 신청 안내는 아직 준비 중이에요.")

    content = await file.read(MAX_BYTES + 1)  # 메모리에서만 처리하고 저장하지 않는다
    if len(content) > MAX_BYTES:
        raise HTTPException(400, "사진이 너무 커요. 5MB 이하로 올려 주세요.")
    magic = MAGIC.get(file.content_type or "")
    if not magic or not content.startswith(magic):
        raise HTTPException(400, "PNG, JPG, WEBP 사진만 올릴 수 있어요.")

    if not c.llm.enabled:
        first = guide["steps"][0]
        return {"step_no": None, "confidence": 0.0, "instruction": first["instruction"],
                "ai_used": False, "steps": guide["steps"]}

    # LLM 호출은 동기 방식이라 스레드풀에서 돌려 다른 요청(긴급 안내 등)을 막지 않게 한다
    m = await run_in_threadpool(match_step, content, file.content_type, guide, c.llm)
    return {"step_no": m.step_no, "confidence": m.confidence, "instruction": m.instruction,
            "ai_used": True, "steps": guide["steps"]}
