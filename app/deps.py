from dataclasses import dataclass

from fastapi import HTTPException, Request

from app.core.ai_gateway import LLMClient
from app.data_loader import AppData
from app.db import Store


@dataclass
class Context:
    data: AppData
    store: Store
    llm: LLMClient
    demo: bool = False


def ctx(request: Request) -> Context:
    return request.app.state.ctx


def require_session(c: Context, session_id: str) -> None:
    if not c.store.session_exists(session_id):
        raise HTTPException(404, "세션을 찾을 수 없어요. 처음부터 다시 시작해 주세요.")


def require_service(c: Context, service_id: str) -> dict:
    service = c.data.services.get(service_id)
    if service is None:
        raise HTTPException(404, "해당 보호 서비스를 찾을 수 없어요.")
    return service
