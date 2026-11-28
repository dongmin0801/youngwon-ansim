from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, StrictBool

from app.core.checker import evaluate
from app.core.interpret import NO_AI_SUMMARY, PRIVACY_NOTICE, interpret
from app.deps import Context, ctx, require_service, require_session
from app.uploads import read_image

router = APIRouter(prefix="/api/check")


class CheckAnswerIn(BaseModel):
    session_id: str
    service_id: str
    answers: dict[str, StrictBool]


def require_check_service(c: Context, service_id: str) -> dict:
    service = require_service(c, service_id)
    if service["kind"] not in ("check", "both"):
        raise HTTPException(404, "점검 서비스가 아니에요.")
    return service


@router.get("/{service_id}")
def check_info(service_id: str, c: Context = Depends(ctx)):
    s = require_check_service(c, service_id)
    return {"id": s["id"], "name": s["name"], "easy_name": s["easy_name"], "check_how": s["check_how"],
            "questions": [{"id": q["id"], "text": q["text"]} for q in s["check_questions"]],
            "sources": s["sources"], "verify_status": s["verify_status"]}


@router.post("/answer")
def check_answer(body: CheckAnswerIn, c: Context = Depends(ctx)):
    require_session(c, body.session_id)
    s = require_check_service(c, body.service_id)
    expected = {q["id"] for q in s["check_questions"]}
    if set(body.answers) != expected:
        raise HTTPException(422, f"모든 질문에 답해 주세요: {sorted(expected)}")
    result = evaluate(s, body.answers, c.data)
    c.store.set_progress(body.session_id, s["id"], "checked")
    return {"found": result.found, "message": result.message,
            "actions": result.actions, "suggested": result.suggested}


@router.post("/interpret")
async def check_interpret(session_id: str = Form(...), service_id: str = Form(...),
                          file: UploadFile = File(...), c: Context = Depends(ctx)):
    require_session(c, session_id)
    s = require_check_service(c, service_id)
    content = await read_image(file)
    questions = [{"id": q["id"], "text": q["text"]} for q in s["check_questions"]]
    if not c.llm.enabled:
        return {"ai_used": False, "items": [], "summary": NO_AI_SUMMARY,
                "questions": questions, "privacy_notice": PRIVACY_NOTICE}
    # LLM 호출은 동기 방식이라 스레드풀에서 돌린다
    result = await run_in_threadpool(interpret, content, file.content_type, s, c.llm, c.data.whitelist)
    del content
    return {"ai_used": True, "items": result.items, "summary": result.summary,
            "questions": questions, "privacy_notice": PRIVACY_NOTICE}
