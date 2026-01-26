from pydantic import BaseModel, Field, HttpUrl
from typing import Any
from datetime import datetime


class FeedSourceCreate(BaseModel):
    name: str
    description: str = ""
    url: HttpUrl
    feed_type: str = "rss"
    is_active: bool = True
    high_fidelity: bool = False
    headers: dict[str, Any] | None = None
    refresh_interval_minutes: int | None = None
    auto_fetch_enabled: bool = True


class FeedSourceUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    url: HttpUrl | None = None
    feed_type: str | None = None
    is_active: bool | None = None
    high_fidelity: bool | None = None
    headers: dict[str, Any] | None = None
    refresh_interval_minutes: int | None = None
    auto_fetch_enabled: bool | None = None


class FeedSourceOut(BaseModel):
    id: int
    name: str
    description: str
    url: str
    feed_type: str
    is_active: bool
    high_fidelity: bool
    headers: dict[str, Any] | None
    last_fetched: datetime | None
    next_fetch: datetime | None
    fetch_error: str | None
    refresh_interval_minutes: int | None
    auto_fetch_enabled: bool

    class Config:
        from_attributes = True


class SourceStats(BaseModel):
    source_id: int
    name: str
    article_count: int = Field(default=0)
    last_fetched: datetime | None
    fetch_error: str | None
