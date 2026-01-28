from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from ..audit.service import log_event
from ..auth.permissions import require_permission
from ..core.database import get_db
from ..extraction.ioc_extract import extract_iocs_and_ttps
from ..extraction.summarize import generate_exec_summary, generate_tech_summary
from ..models import (
    Article,
    ArticleComment,
    ArticleStatus,
    ExtractedIntelligence,
    ExtractedIntelligenceType,
    User,
    UserRole,
)
from .schemas import (
    ArticleAnalysisUpdate,
    ArticleBatchDelete,
    ArticleBatchStatusUpdate,
    ArticleCommentCreate,
    ArticleCommentOut,
    ArticleCommentUpdate,
    ArticleList,
    ArticleOut,
    ArticleReadUpdate,
    ArticleStats,
    ArticleStatusUpdate,
    IntelligenceList,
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
    time_range: str | None = None,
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

    if time_range and time_range != "all":
        now = datetime.utcnow()
        deltas = {
            "24h": timedelta(hours=24),
            "7d": timedelta(days=7),
            "30d": timedelta(days=30),
            "90d": timedelta(days=90),
        }
        delta = deltas.get(time_range)
        if delta:
            start = now - delta
            query = query.filter(
                or_(
                    and_(Article.published_at.is_not(None), Article.published_at >= start),
                    and_(Article.published_at.is_(None), Article.created_at >= start),
                )
            )

    total = query.count()
    items = (
        query.order_by(Article.published_at.desc().nullslast(), Article.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return ArticleList(items=items, total=total)


@router.post("/batch/status")
def batch_update_status(
    payload: ArticleBatchStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("triage:articles")),
):
    if not payload.article_ids:
        raise HTTPException(status_code=400, detail="No article ids provided")

    updated = (
        db.query(Article)
        .filter(Article.id.in_(payload.article_ids))
        .update({Article.status: payload.status}, synchronize_session=False)
    )
    db.commit()
    log_event(
        db,
        user_id=user.id,
        event_type="ARTICLE_LIFECYCLE",
        action="batch_update_status",
        action_type="BATCH_UPDATE_STATUS",
        action_category="Articles",
        resource_type="article",
        severity="warning" if payload.status == ArticleStatus.ARCHIVED else "info",
        success=True,
        request=request,
        details={"article_ids": payload.article_ids[:50], "status": payload.status, "updated": updated},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"updated": updated}


@router.post("/batch/delete")
def batch_delete(
    payload: ArticleBatchDelete,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("delete:articles")),
):
    if not payload.article_ids:
        raise HTTPException(status_code=400, detail="No article ids provided")
    deleted = db.query(Article).filter(Article.id.in_(payload.article_ids)).delete(synchronize_session=False)
    db.commit()
    log_event(
        db,
        user_id=user.id,
        event_type="ARTICLE_LIFECYCLE",
        action="batch_delete",
        action_type="BATCH_DELETE",
        action_category="Articles",
        resource_type="article",
        severity="warning",
        success=True,
        request=request,
        details={"article_ids": payload.article_ids[:50], "deleted": deleted},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"deleted": deleted}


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
def extract_intelligence(
    article_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("extract:intelligence")),
):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    text = article.normalized_content or article.raw_content or ""
    extracted = extract_iocs_and_ttps(f"{article.title}\n\n{text}")

    created = 0
    for item in extracted:
        if item.kind == "IOC":
            intel_type = ExtractedIntelligenceType.IOC
        elif item.kind == "ATLAS":
            intel_type = ExtractedIntelligenceType.ATLAS
        else:
            intel_type = ExtractedIntelligenceType.TTP

        existing = (
            db.query(ExtractedIntelligence)
            .filter(
                ExtractedIntelligence.article_id == article_id,
                ExtractedIntelligence.intelligence_type == intel_type,
                ExtractedIntelligence.value == item.value,
            )
            .first()
        )
        if existing:
            continue

        db.add(
            ExtractedIntelligence(
                article_id=article_id,
                intelligence_type=intel_type,
                value=item.value,
                confidence=item.confidence,
                evidence=item.evidence or "",
                mitre_id=item.mitre_id,
                meta={"ioc_type": item.ioc_type} if item.ioc_type else None,
                is_reviewed=False,
                is_false_positive=False,
            )
        )
        created += 1

    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="EXTRACTION",
        action="extract_intelligence",
        action_type="EXTRACT_INTEL",
        action_category="Articles",
        resource_type="article",
        resource_id=str(article_id),
        severity="info",
        success=True,
        request=request,
        details={"article_id": article_id, "created": created, "total_found": len(extracted)},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return {"created": created, "total_found": len(extracted)}


@router.post("/{article_id}/summarize")
def summarize(
    article_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("analyze:articles")),
):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    base = article.normalized_content or article.raw_content or ""
    article.executive_summary = generate_exec_summary(base)
    article.technical_summary = generate_tech_summary(base)
    article.updated_at = datetime.utcnow()
    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="GENAI_SUMMARIZATION",
        action="summarize",
        action_type="GENERATE_SUMMARY",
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

    return {"status": "ok"}


@router.get("/{article_id}/comments", response_model=list[ArticleCommentOut])
def list_comments(
    article_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("read:articles")),
):
    # Viewers can read articles but should not see internal analyst comments.
    role = getattr(user, "effective_role", user.role)
    include_internal = role != UserRole.VIEWER.value

    q = (
        db.query(ArticleComment, User.username, User.email)
        .join(User, User.id == ArticleComment.author_id)
        .filter(ArticleComment.article_id == article_id)
    )
    if not include_internal:
        q = q.filter(ArticleComment.is_internal.is_(False))

    rows = q.order_by(ArticleComment.created_at.asc()).all()
    out = []
    for comment, username, email in rows:
        out.append(
            {
                "id": comment.id,
                "article_id": comment.article_id,
                "author_id": comment.author_id,
                "author_username": username,
                "author_email": email,
                "parent_id": comment.parent_id,
                "comment_text": comment.comment_text,
                "is_internal": comment.is_internal,
                "created_at": comment.created_at,
                "updated_at": comment.updated_at,
            }
        )
    return out


@router.post("/{article_id}/comments", response_model=ArticleCommentOut)
def add_comment(
    article_id: int,
    payload: ArticleCommentCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("comment:articles")),
):
    if not payload.comment_text.strip():
        raise HTTPException(status_code=400, detail="Comment text required")

    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    if payload.parent_id is not None:
        parent = (
            db.query(ArticleComment)
            .filter(ArticleComment.id == payload.parent_id, ArticleComment.article_id == article_id)
            .first()
        )
        if not parent:
            raise HTTPException(status_code=404, detail="Parent comment not found")

    comment = ArticleComment(
        article_id=article_id,
        author_id=user.id,
        parent_id=payload.parent_id,
        comment_text=payload.comment_text.strip(),
        is_internal=bool(payload.is_internal),
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)

    log_event(
        db,
        user_id=user.id,
        event_type="ARTICLE_LIFECYCLE",
        action="add_comment",
        action_type="ADD_COMMENT",
        action_category="Articles",
        resource_type="article_comment",
        resource_id=str(comment.id),
        severity="info",
        success=True,
        request=request,
        details={"article_id": article_id, "parent_id": payload.parent_id, "is_internal": payload.is_internal},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return {
        "id": comment.id,
        "article_id": comment.article_id,
        "author_id": comment.author_id,
        "author_username": user.username,
        "author_email": user.email,
        "parent_id": comment.parent_id,
        "comment_text": comment.comment_text,
        "is_internal": comment.is_internal,
        "created_at": comment.created_at,
        "updated_at": comment.updated_at,
    }


@router.patch("/{article_id}/comments/{comment_id}", response_model=ArticleCommentOut)
def update_comment(
    article_id: int,
    comment_id: int,
    payload: ArticleCommentUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("comment:articles")),
):
    comment = (
        db.query(ArticleComment)
        .filter(ArticleComment.id == comment_id, ArticleComment.article_id == article_id)
        .first()
    )
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")

    is_admin = (user.role.value if hasattr(user.role, "value") else str(user.role)) == UserRole.ADMIN.value
    if not is_admin and comment.author_id != user.id:
        raise HTTPException(status_code=403, detail="Cannot edit other users' comments")

    text = payload.comment_text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Comment text required")

    comment.comment_text = text
    db.commit()
    db.refresh(comment)

    log_event(
        db,
        user_id=user.id,
        event_type="ARTICLE_LIFECYCLE",
        action="update_comment",
        action_type="UPDATE_COMMENT",
        action_category="Articles",
        resource_type="article_comment",
        resource_id=str(comment_id),
        severity="info",
        success=True,
        request=request,
        details={"article_id": article_id, "comment_id": comment_id},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    author = db.query(User).filter(User.id == comment.author_id).first()
    return {
        "id": comment.id,
        "article_id": comment.article_id,
        "author_id": comment.author_id,
        "author_username": author.username if author else None,
        "author_email": author.email if author else None,
        "parent_id": comment.parent_id,
        "comment_text": comment.comment_text,
        "is_internal": comment.is_internal,
        "created_at": comment.created_at,
        "updated_at": comment.updated_at,
    }


@router.delete("/{article_id}/comments/{comment_id}")
def delete_comment(
    article_id: int,
    comment_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("comment:articles")),
):
    comment = (
        db.query(ArticleComment)
        .filter(ArticleComment.id == comment_id, ArticleComment.article_id == article_id)
        .first()
    )
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")

    is_admin = (user.role.value if hasattr(user.role, "value") else str(user.role)) == UserRole.ADMIN.value
    if not is_admin and comment.author_id != user.id:
        raise HTTPException(status_code=403, detail="Cannot delete other users' comments")

    db.delete(comment)
    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="ARTICLE_LIFECYCLE",
        action="delete_comment",
        action_type="DELETE_COMMENT",
        action_category="Articles",
        resource_type="article_comment",
        resource_id=str(comment_id),
        severity="warning",
        success=True,
        request=request,
        details={"article_id": article_id, "comment_id": comment_id},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return {"status": "deleted"}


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


@router.get("/intelligence/list", response_model=IntelligenceList)
def list_intelligence(
    db: Session = Depends(get_db),
    article_id: int | None = None,
    intel_type: str | None = None,
    status: str | None = None,
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _=Depends(require_permission("read:intelligence")),
):
    q = db.query(ExtractedIntelligence, Article).join(Article, Article.id == ExtractedIntelligence.article_id)
    if article_id:
        q = q.filter(ExtractedIntelligence.article_id == article_id)
    if intel_type:
        q = q.filter(ExtractedIntelligence.intelligence_type == intel_type)
    if status == "reviewed":
        q = q.filter(ExtractedIntelligence.is_reviewed.is_(True), ExtractedIntelligence.is_false_positive.is_(False))
    elif status == "pending":
        q = q.filter(ExtractedIntelligence.is_reviewed.is_(False), ExtractedIntelligence.is_false_positive.is_(False))
    elif status == "false_positive":
        q = q.filter(ExtractedIntelligence.is_false_positive.is_(True))
    if search:
        like = f"%{search}%"
        q = q.filter(ExtractedIntelligence.value.ilike(like))

    total = q.count()
    rows = q.order_by(ExtractedIntelligence.created_at.desc()).offset(offset).limit(limit).all()
    out = []
    for intel, article in rows:
        out.append(
            {
                "id": intel.id,
                "article_id": intel.article_id,
                "article_title": article.title,
                "article_status": article.status.value if hasattr(article.status, "value") else str(article.status),
                "article_source_id": article.source_id,
                "intelligence_type": intel.intelligence_type.value if hasattr(intel.intelligence_type, "value") else str(intel.intelligence_type),
                "value": intel.value,
                "confidence": intel.confidence,
                "evidence": intel.evidence,
                "mitre_id": intel.mitre_id,
                "meta": intel.meta,
                "is_reviewed": intel.is_reviewed,
                "reviewed_by": intel.reviewed_by,
                "reviewed_at": intel.reviewed_at,
                "is_false_positive": intel.is_false_positive,
                "notes": intel.notes,
                "created_at": intel.created_at,
            }
        )
    return {"items": out, "total": total}


@router.get("/intelligence/summary")
def intelligence_summary(db: Session = Depends(get_db), _=Depends(require_permission("read:intelligence"))):
    total = db.query(ExtractedIntelligence).count()
    iocs = db.query(ExtractedIntelligence).filter(ExtractedIntelligence.intelligence_type == ExtractedIntelligenceType.IOC).count()
    ttps = db.query(ExtractedIntelligence).filter(ExtractedIntelligence.intelligence_type == ExtractedIntelligenceType.TTP).count()
    atlas = db.query(ExtractedIntelligence).filter(ExtractedIntelligence.intelligence_type == ExtractedIntelligenceType.ATLAS).count()
    reviewed = db.query(ExtractedIntelligence).filter(ExtractedIntelligence.is_reviewed.is_(True)).count()
    false_pos = db.query(ExtractedIntelligence).filter(ExtractedIntelligence.is_false_positive.is_(True)).count()
    pending = total - reviewed - false_pos
    return {
        "total": total,
        "iocs": iocs,
        "ttps": ttps,
        "atlas": atlas,
        "reviewed": reviewed,
        "pending": pending,
        "false_positives": false_pos,
    }


@router.post("/intelligence/{intelligence_id}/review")
def review_intelligence(
    intelligence_id: int,
    request: Request,
    payload: dict,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("extract:intelligence")),
):
    item = db.query(ExtractedIntelligence).filter(ExtractedIntelligence.id == intelligence_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Intelligence not found")
    item.is_reviewed = bool(payload.get("is_reviewed", True))
    item.is_false_positive = bool(payload.get("is_false_positive", False))
    item.notes = payload.get("notes")
    item.reviewed_by = user.id
    item.reviewed_at = datetime.utcnow()
    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="EXTRACTION",
        action="review_intelligence",
        action_type="REVIEW_INTEL",
        action_category="Articles",
        resource_type="extracted_intelligence",
        resource_id=str(intelligence_id),
        severity="info",
        success=True,
        request=request,
        details={"intelligence_id": intelligence_id, "false_positive": item.is_false_positive},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return {"status": "ok"}


@router.post("/intelligence/batch-review")
def batch_review_intelligence(
    request: Request,
    payload: dict,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("extract:intelligence")),
):
    ids = payload.get("intel_ids") or []
    if not ids:
        raise HTTPException(status_code=400, detail="No intelligence ids provided")
    is_reviewed = bool(payload.get("is_reviewed", True))
    is_false_positive = bool(payload.get("is_false_positive", False))
    notes = payload.get("notes")
    now = datetime.utcnow()
    updated = (
        db.query(ExtractedIntelligence)
        .filter(ExtractedIntelligence.id.in_(ids))
        .update(
            {
                ExtractedIntelligence.is_reviewed: is_reviewed,
                ExtractedIntelligence.is_false_positive: is_false_positive,
                ExtractedIntelligence.notes: notes,
                ExtractedIntelligence.reviewed_by: user.id,
                ExtractedIntelligence.reviewed_at: now,
            },
            synchronize_session=False,
        )
    )
    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="EXTRACTION",
        action="batch_review_intelligence",
        action_type="BATCH_REVIEW_INTEL",
        action_category="Articles",
        resource_type="extracted_intelligence",
        severity="info",
        success=True,
        request=request,
        details={"count": updated, "false_positive": is_false_positive},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return {"updated": updated}


@router.delete("/intelligence/{intelligence_id}")
def delete_intelligence(
    intelligence_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("extract:intelligence")),
):
    item = db.query(ExtractedIntelligence).filter(ExtractedIntelligence.id == intelligence_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Intelligence not found")
    db.delete(item)
    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="EXTRACTION",
        action="delete_intelligence",
        action_type="DELETE_INTEL",
        action_category="Articles",
        resource_type="extracted_intelligence",
        resource_id=str(intelligence_id),
        severity="warning",
        success=True,
        request=request,
        details={"intelligence_id": intelligence_id},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return {"status": "deleted"}
