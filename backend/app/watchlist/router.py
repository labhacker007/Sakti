from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..audit.service import log_event
from ..auth.permissions import require_permission
from ..core.database import get_db
from ..models import Article, User, WatchlistKeyword
from .schemas import WatchlistKeywordCreate, WatchlistKeywordOut, WatchlistKeywordToggle

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


def _match_keywords(text: str, keywords: list[str]) -> list[str]:
    lowered = text.lower()
    return [keyword for keyword in keywords if keyword in lowered]


@router.get("/", response_model=list[WatchlistKeywordOut])
def list_keywords(db: Session = Depends(get_db), _=Depends(require_permission("read:watchlist"))):
    return db.query(WatchlistKeyword).order_by(WatchlistKeyword.keyword.asc()).all()


@router.post("/", response_model=WatchlistKeywordOut)
def add_keyword(
    payload: WatchlistKeywordCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("manage:watchlist")),
):
    keyword = payload.keyword.strip().lower()
    if not keyword:
        raise HTTPException(status_code=400, detail="Keyword is required")

    existing = db.query(WatchlistKeyword).filter(WatchlistKeyword.keyword == keyword).first()
    if existing:
        return existing

    entry = WatchlistKeyword(keyword=keyword, is_active=True)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    log_event(
        db,
        user_id=user.id,
        event_type="SYSTEM_CONFIG",
        action="add_watchlist_keyword",
        action_type="ADD_WATCHLIST_KEYWORD",
        action_category="System",
        resource_type="watchlist",
        resource_id=str(entry.id),
        severity="info",
        success=True,
        request=request,
        details={"keyword": keyword},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return entry


@router.delete("/{keyword_id}")
def delete_keyword(
    keyword_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("manage:watchlist")),
):
    keyword = db.query(WatchlistKeyword).filter(WatchlistKeyword.id == keyword_id).first()
    if not keyword:
        raise HTTPException(status_code=404, detail="Keyword not found")
    db.delete(keyword)
    db.commit()
    log_event(
        db,
        user_id=user.id,
        event_type="SYSTEM_CONFIG",
        action="delete_watchlist_keyword",
        action_type="DELETE_WATCHLIST_KEYWORD",
        action_category="System",
        resource_type="watchlist",
        resource_id=str(keyword_id),
        severity="warning",
        success=True,
        request=request,
        details={"keyword_id": keyword_id},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"status": "deleted"}


@router.patch("/{keyword_id}", response_model=WatchlistKeywordOut)
def toggle_keyword(
    keyword_id: int,
    payload: WatchlistKeywordToggle,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("manage:watchlist")),
):
    keyword = db.query(WatchlistKeyword).filter(WatchlistKeyword.id == keyword_id).first()
    if not keyword:
        raise HTTPException(status_code=404, detail="Keyword not found")
    keyword.is_active = payload.is_active
    db.commit()
    db.refresh(keyword)
    log_event(
        db,
        user_id=user.id,
        event_type="SYSTEM_CONFIG",
        action="toggle_watchlist_keyword",
        action_type="TOGGLE_WATCHLIST_KEYWORD",
        action_category="System",
        resource_type="watchlist",
        resource_id=str(keyword_id),
        severity="info",
        success=True,
        request=request,
        details={"keyword_id": keyword_id, "is_active": payload.is_active},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return keyword


@router.post("/refresh")
def refresh_scan(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("manage:watchlist")),
):
    keywords = (
        db.query(WatchlistKeyword)
        .filter(WatchlistKeyword.is_active.is_(True))
        .all()
    )
    keyword_list = [keyword.keyword.lower() for keyword in keywords]

    updated = 0
    if not keyword_list:
        return {"updated": updated}

    articles = db.query(Article).all()
    for article in articles:
        haystack = f"{article.title} {article.normalized_content or ''}".lower()
        matches = _match_keywords(haystack, keyword_list)
        if matches:
            article.is_high_priority = True
            article.watchlist_match_keywords = matches
        else:
            article.watchlist_match_keywords = None
        updated += 1

    db.commit()
    log_event(
        db,
        user_id=user.id,
        event_type="SYSTEM_CONFIG",
        action="refresh_watchlist_scan",
        action_type="REFRESH_WATCHLIST_SCAN",
        action_category="System",
        resource_type="watchlist",
        severity="info",
        success=True,
        request=request,
        details={"updated": updated, "active_keywords": len(keyword_list)},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"updated": updated}
