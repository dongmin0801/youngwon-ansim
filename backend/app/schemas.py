from typing import Literal

from pydantic import BaseModel, Field


class SessionOut(BaseModel):
    session_id: str


class RecommendIn(BaseModel):
    session_id: str
    concern_ids: list[str] = Field(default_factory=list, max_length=8)
    free_text: str | None = Field(default=None, max_length=1000)
    bank: str | None = Field(default=None, max_length=50)


class ProgressIn(BaseModel):
    session_id: str
    service_id: str
    status: Literal["recommended", "started", "done", "skipped"]


class ChatIn(BaseModel):
    session_id: str
    message: str = Field(min_length=1, max_length=1000)
    service_id: str | None = None
