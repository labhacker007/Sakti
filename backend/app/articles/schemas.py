from pydantic import BaseModel
from datetime import datetime
from typing import Any


class ArticleOut(BaseModel):
    id: int
    source_id: int
    external_id: str
    title: str
    raw_content: str
    normalized_content: str | None
    summary: str | None
    url: str
    image_url: str | None
    published_at: datetime | None
    status: str
    is_high_priority: bool
    is_read: bool
    watchlist_match_keywords: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ArticleList(BaseModel):
    items: list[ArticleOut]
    total: int


class ArticleStatusUpdate(BaseModel):
    status: str


class ArticleReadUpdate(BaseModel):
    is_read: bool


class ArticleAnalysisUpdate(BaseModel):
    summary: str | None = None
    executive_summary: str | None = None
    technical_summary: str | None = None
    genai_analysis_remarks: str | None = None


class ArticleStats(BaseModel):
    total: int
    status_counts: dict[str, int]
    high_priority: int
    sla_breaches: int
    sources: int
