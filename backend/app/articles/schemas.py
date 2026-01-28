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
    executive_summary: str | None = None
    technical_summary: str | None = None
    genai_analysis_remarks: str | None = None
    url: str
    image_url: str | None
    published_at: datetime | None
    status: str
    assigned_analyst_id: int | None = None
    reviewed_by_id: int | None = None
    reviewed_at: datetime | None = None
    analyzed_by_id: int | None = None
    analyzed_at: datetime | None = None
    is_high_priority: bool
    is_read: bool
    watchlist_match_keywords: list[str] | None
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


class ArticleBatchStatusUpdate(BaseModel):
    article_ids: list[int]
    status: str


class ArticleBatchDelete(BaseModel):
    article_ids: list[int]


class ArticleCommentCreate(BaseModel):
    comment_text: str
    is_internal: bool = True
    parent_id: int | None = None


class ArticleCommentUpdate(BaseModel):
    comment_text: str


class ArticleCommentOut(BaseModel):
    id: int
    article_id: int
    author_id: int
    author_username: str | None = None
    author_email: str | None = None
    parent_id: int | None
    comment_text: str
    is_internal: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ExtractedIntelligenceOut(BaseModel):
    id: int
    article_id: int
    article_title: str | None = None
    article_status: str | None = None
    article_source_id: int | None = None
    intelligence_type: str
    value: str
    confidence: int
    evidence: str
    mitre_id: str | None
    meta: dict[str, Any] | None = None
    is_reviewed: bool
    reviewed_by: int | None = None
    reviewed_at: datetime | None = None
    is_false_positive: bool
    notes: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class IntelligenceList(BaseModel):
    items: list[ExtractedIntelligenceOut]
    total: int
