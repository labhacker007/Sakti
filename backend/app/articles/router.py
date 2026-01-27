from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from ..audit.service import log_event
from ..auth.permissions import require_permission
from ..core.database import get_db
from ..models import Article, ArticleStatus, User
from .schemas import (
    ArticleAnalysisUpdate,
    ArticleList,
    ArticleOut,
    ArticleReadUpdate,
    ArticleStats,
    ArticleStatusUpdate,
)

router = APIRouter(prefix="/articles", tags=["articles"])


@router.get("/stats/summary", response_model=ArticleStats)
def stats_summary(db: Session = Depends(get_db), _=Depends(require_permission("read:articles"))):
    statuses = [status.value for status in ArticleStatus]
    status_counts = {
        status: db.query(Article).filter(Article.status == status).count()
        for status in statuses
    }
    total = db.query(Article).count()
    high_priority = db.query(Article).filter(Article.is_high_priority.is_(True)).count()
    sources = db.query(Article.source_id).distinct().count()

    now = datetime.utcnow()
    sla_breaches = (
        db.query(Article)
        .filter(
            or_(
                and_(
                    Article.status == ArticleStatus.NEW,
                    Article.created_at < now - timedelta(hours=4),
                ),
                and_(
                    Article.status == ArticleStatus.IN_ANALYSIS,
                    Article.created_at < now - timedelta(hours=24),
                ),
                and_(
                    Article.status == ArticleStatus.NEED_TO_HUNT,
                    Article.created_at < now - timedelta(hours=8),
                ),
            )
        )
        .count()
    )

    return ArticleStats(
        total=total,
        status_counts=status_counts,
        high_priority=high_priority,
        sla_breaches=sla_breaches,
        sources=sources,
    )


@router.get("/triage", response_model=ArticleList)
def triage_queue(
    db: Session = Depends(get_db),
    source_id: int | None = None,
    status: str | None = None,
    unread_only: bool = False,
    high_priority_only: bool = False,
    sla_breached: bool = False,
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _=Depends(require_permission("read:articles")),
):
    query = db.query(Article)

    if source_id:
        query = query.filter(Article.source_id == source_id)
    if status:
        query = query.filter(Article.status == status)
    if unread_only:
        query = query.filter(Article.is_read.is_(False))
    if high_priority_only:
        query = query.filter(Article.is_high_priority.is_(True))
    if sla_breached:
        now = datetime.utcnow()
        query = query.filter(
            or_(
                and_(
                    Article.status == ArticleStatus.NEW,
                    Article.created_at < now - timedelta(hours=4),
                ),
                and_(
                    Article.status == ArticleStatus.IN_ANALYSIS,
                    Article.created_at < now - timedelta(hours=24),
                ),
                and_(
                    Article.status == ArticleStatus.NEED_TO_HUNT,
                    Article.created_at < now - timedelta(hours=8),
                ),
            )
        )
    if search:
        like = f"%{search}%"
        query = query.filter(or_(Article.title.ilike(like), Article.normalized_content.ilike(like)))

    total = query.count()
    items = (
        query.order_by(Article.published_at.desc().nullslast(), Article.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return ArticleList(items=items, total=total)


@router.get("/{article_id}", response_model=ArticleOut)
def get_article(
    article_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("read:articles")),
):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    log_event(
        db,
        user_id=user.id,
        event_type="ARTICLE_LIFECYCLE",
        action="view_article",
        action_type="VIEW_ARTICLE",
        action_category="Articles",
        resource_type="article",
        resource_id=str(article_id),
        severity="info",
        success=True,
        request=request,
        details={"article_id": article_id},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return article


@router.patch("/{article_id}/status")
def update_status(
    article_id: int,
    payload: ArticleStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("triage:articles")),
):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    old = article.status
    article.status = payload.status
    db.commit()
    log_event(
        db,
        user_id=user.id,
        event_type="ARTICLE_LIFECYCLE",
        action="update_status",
        action_type="UPDATE_STATUS",
        action_category="Articles",
        resource_type="article",
        resource_id=str(article_id),
        severity="info",
        success=True,
        request=request,
        details={"article_id": article_id, "from": old, "to": payload.status},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"status": "updated"}


@router.patch("/{article_id}/analysis")
def update_analysis(
    article_id: int,
    payload: ArticleAnalysisUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("analyze:articles")),
):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(article, field, value)
    db.commit()
    log_event(
        db,
        user_id=user.id,
        event_type="ARTICLE_LIFECYCLE",
        action="update_analysis",
        action_type="UPDATE_ANALYSIS",
        action_category="Articles",
        resource_type="article",
        resource_id=str(article_id),
        severity="info",
        success=True,
        request=request,
        details={"article_id": article_id, "fields": list(payload.model_dump(exclude_unset=True).keys())},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"status": "updated"}


@router.patch("/{article_id}/read")
def update_read(
    article_id: int,
    payload: ArticleReadUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("read:articles")),
):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    article.is_read = payload.is_read
    db.commit()
    log_event(
        db,
        user_id=user.id,
        event_type="ARTICLE_LIFECYCLE",
        action="update_read",
        action_type="MARK_READ" if payload.is_read else "MARK_UNREAD",
        action_category="Articles",
        resource_type="article",
        resource_id=str(article_id),
        severity="info",
        success=True,
        request=request,
        details={"article_id": article_id, "is_read": payload.is_read},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"status": "updated"}


@router.post("/{article_id}/extract-intelligence")
def extract_intelligence(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.post("/{article_id}/summarize")
def summarize(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.get("/{article_id}/comments")
def list_comments(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.post("/{article_id}/comments")
def add_comment(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.post("/{article_id}/assign")
def assign_article(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.post("/{article_id}/claim")
def claim_article(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.get("/{article_id}/export/pdf")
def export_pdf(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.get("/{article_id}/export/csv")
def export_csv(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.get("/intelligence/list")
def list_intelligence():
    return {"status": "not_implemented"}


@router.get("/intelligence/summary")
def intelligence_summary():
    return {"status": "not_implemented"}


@router.post("/intelligence/{intelligence_id}/review")
def review_intelligence(intelligence_id: int):
    return {"status": "not_implemented", "intelligence_id": intelligence_id}


@router.delete("/intelligence/{intelligence_id}")
def delete_intelligence(intelligence_id: int):
    return {"status": "not_implemented", "intelligence_id": intelligence_id}
