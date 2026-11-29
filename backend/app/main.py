"""안심길잡이 API 서버. 실행: uvicorn app.main:app --reload"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import Settings
from app.core.ai_gateway import LLMClient, get_llm
from app.data_loader import load_data
from app.db import Store
from app.deps import Context
from app.routers import ai, check, recommend, services, session


def create_app(settings: Settings | None = None, llm: LLMClient | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    app = FastAPI(title="안심길잡이 API", version="0.1.0")
    app.state.ctx = Context(
        data=load_data(settings.data_dir),
        store=Store(settings.db_path),
        llm=llm or get_llm(settings),
        demo=settings.demo_mode,
    )
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    for module in (session, recommend, services, ai, check):
        app.include_router(module.router)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    # API 경로를 먼저 등록하고, 나머지 주소는 프론트 화면 파일로 응답한다(배포용).
    if settings.frontend_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")

    return app


app = create_app()
