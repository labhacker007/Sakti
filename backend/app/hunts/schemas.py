from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class HuntGenerateRequest(BaseModel):
    article_id: int
    platform: str
    initiated_by_type: str = "USER"


class HuntPreviewRequest(BaseModel):
    article_id: int
    platform: str


class HuntBatchGenerateRequest(BaseModel):
    article_ids: list[int] = Field(default_factory=list)
    platforms: list[str] = Field(default_factory=list)
    extract_intelligence: bool = True


class HuntUpdateRequest(BaseModel):
    title: str | None = None
    query_logic: str | None = None
    status: str | None = None


class HuntOut(BaseModel):
    id: int
    article_id: int
    platform: str
    query_logic: str
    title: str
    initiated_by_id: int
    initiated_by_type: str
    status: str
    generated_by_model: str
    prompt_template_version: str
    response_hash: str
    parent_hunt_id: int | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class HuntList(BaseModel):
    items: list[HuntOut]
    total: int


class HuntExecutionOut(BaseModel):
    id: int
    hunt_id: int
    trigger_type: str
    status: str
    executed_by_id: int | None
    executed_at: datetime | None
    results: dict[str, Any] | None = None
    findings_summary: str | None = None
    hits_count: int | None = None
    error_message: str | None = None
    execution_time_ms: int | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class HuntExecutionList(BaseModel):
    items: list[HuntExecutionOut]
    total: int


class HuntStats(BaseModel):
    total_hunts: int
    hunts_by_status: dict[str, int]
    total_executions: int
    executions_by_status: dict[str, int]
    executions_by_platform: dict[str, int]

