from pydantic import BaseModel
from datetime import datetime


class WatchlistKeywordCreate(BaseModel):
    keyword: str


class WatchlistKeywordToggle(BaseModel):
    is_active: bool


class WatchlistKeywordOut(BaseModel):
    id: int
    keyword: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
