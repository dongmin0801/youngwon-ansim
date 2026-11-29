"""환경변수 설정. 아무것도 설정하지 않으면 LLM 없이 동작하는 대체 모드다."""
import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MODELS = {"anthropic": "claude-sonnet-5-5", "openai": "gpt-4o-mini"}


@dataclass
class Settings:
    llm_provider: str = "none"
    llm_model: str = ""
    anthropic_api_key: str | None = None
    openai_api_key: str | None = None
    db_path: str = "anshim.db"
    demo_mode: bool = False
    data_dir: Path = Path(__file__).resolve().parent.parent / "data"
    # 배포 시 백엔드가 함께 내보내는 프론트 폴더. 없으면 API만 연다.
    frontend_dir: Path = Path(__file__).resolve().parents[2] / "frontend"

    @classmethod
    def from_env(cls) -> "Settings":
        provider = os.getenv("LLM_PROVIDER", "none").strip().lower()
        return cls(
            llm_provider=provider,
            llm_model=os.getenv("LLM_MODEL") or DEFAULT_MODELS.get(provider, ""),
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            db_path=os.getenv("DB_PATH", "anshim.db"),
            demo_mode=os.getenv("DEMO_MODE", "").strip().lower() in ("1", "true", "yes", "on"),
            data_dir=Path(os.getenv("DATA_DIR") or cls.data_dir),
            frontend_dir=Path(os.getenv("FRONTEND_DIR") or cls.frontend_dir),
        )

    @property
    def api_key(self) -> str | None:
        return {"anthropic": self.anthropic_api_key, "openai": self.openai_api_key}.get(self.llm_provider)
