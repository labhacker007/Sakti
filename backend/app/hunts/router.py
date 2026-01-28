from __future__ import annotations

import hashlib
import time
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..audit.service import log_event
from ..auth.permissions import require_permission
from ..auth.unified_permissions import has_api_permission
from ..core.database import get_db
from ..models import (
    Article,
    ArticleStatus,
    ConnectorConfig,
    ExtractedIntelligence,
    Hunt,
    HuntExecution,
    HuntStatus,
    User,
    UserRole,
)
from .query_builder import build_query
from .schemas import (
    HuntBatchGenerateRequest,
    HuntExecutionList,
    HuntExecutionOut,
    HuntGenerateRequest,
    HuntList,
    HuntOut,
    HuntPreviewRequest,
    HuntStats,
    HuntUpdateRequest,
)

router = APIRouter(prefix="/hunts", tags=["hunts"])


def _role(user: User) -> str:
    return str(getattr(user, "effective_role", user.role))


def _is_admin(user: User) -> bool:
    return _role(user) == UserRole.ADMIN.value


def _hash_response(platform: str, query_logic: str) -> str:
    h = hashlib.sha256()
    h.update((platform or "").encode("utf-8"))
    h.update(b"\n")
    h.update((query_logic or "").encode("utf-8"))
    return h.hexdigest()


@router.post("/preview-query")
def preview_query(
    payload: HuntPreviewRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("create:hunts")),
):
    article = db.query(Article).filter(Article.id == payload.article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    intel = db.query(ExtractedIntelligence).filter(ExtractedIntelligence.article_id == payload.article_id).all()
    query_logic = build_query(payload.platform, intel)
    title = f"{payload.platform.upper()} hunt - {article.title[:60]}".strip()
    return {"query_logic": query_logic, "title": title}


@router.post("/generate", response_model=HuntOut)
def generate_hunt(
    payload: HuntGenerateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("create:hunts")),
):
    article = db.query(Article).filter(Article.id == payload.article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    intel = db.query(ExtractedIntelligence).filter(ExtractedIntelligence.article_id == payload.article_id).all()
    query_logic = build_query(payload.platform, intel)
    response_hash = _hash_response(payload.platform, query_logic)
    title = f"{payload.platform.upper()} hunt - {article.title[:80]}".strip()

    existing = (
        db.query(Hunt)
        .filter(Hunt.article_id == payload.article_id, func.lower(Hunt.platform) == payload.platform.lower())
        .order_by(Hunt.created_at.desc())
        .first()
    )
    if existing and existing.response_hash == response_hash:
        return existing

    hunt = Hunt(
        article_id=payload.article_id,
        platform=payload.platform.lower(),
        query_logic=query_logic,
        title=title,
        initiated_by_id=user.id,
        initiated_by_type=payload.initiated_by_type,
        status="NOT_RUN",
        generated_by_model="deterministic-v1",
        prompt_template_version="v0",
        response_hash=response_hash,
        parent_hunt_id=existing.id if existing else None,
    )
    db.add(hunt)

    # Mark article as having a generated hunt to unblock the workflow UI.
    if article.status == ArticleStatus.NEED_TO_HUNT:
        article.status = ArticleStatus.HUNT_GENERATED

    db.commit()
    db.refresh(hunt)

    log_event(
        db,
        user_id=user.id,
        event_type="HUNT_TRIGGER",
        action="generate_hunt",
        action_type="GENERATE_HUNT",
        action_category="Hunts",
        resource_type="hunt",
        resource_id=str(hunt.id),
        severity="info",
        success=True,
        request=request,
        details={"article_id": payload.article_id, "platform": payload.platform},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return hunt


@router.get("/", response_model=HuntList)
def list_hunts(
    db: Session = Depends(get_db),
    platform: str | None = None,
    status: str | None = None,
    article_id: int | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _=Depends(require_permission("read:hunts")),
):
    q = db.query(Hunt)
    if platform:
        q = q.filter(func.lower(Hunt.platform) == platform.lower())
    if status:
        q = q.filter(Hunt.status == status)
    if article_id:
        q = q.filter(Hunt.article_id == article_id)
    total = q.count()
    items = q.order_by(Hunt.created_at.desc()).offset(offset).limit(limit).all()
    return HuntList(items=items, total=total)

@router.get("/stats", response_model=HuntStats)
def hunt_stats(
    db: Session = Depends(get_db),
    _=Depends(require_permission("read:hunts")),
):
    total_hunts = db.query(Hunt).count()
    hunts_by_status = {
        (status or "UNKNOWN"): count
        for status, count in db.query(Hunt.status, func.count(Hunt.id)).group_by(Hunt.status).all()
    }
    total_executions = db.query(HuntExecution).count()
    executions_by_status = {
        (status.value if hasattr(status, "value") else str(status)): count
        for status, count in db.query(HuntExecution.status, func.count(HuntExecution.id)).group_by(HuntExecution.status).all()
    }
    executions_by_platform = {
        (platform or "unknown"): count
        for platform, count in (
            db.query(Hunt.platform, func.count(HuntExecution.id))
            .join(HuntExecution, HuntExecution.hunt_id == Hunt.id)
            .group_by(Hunt.platform)
            .all()
        )
    }
    return HuntStats(
        total_hunts=total_hunts,
        hunts_by_status=hunts_by_status,
        total_executions=total_executions,
        executions_by_status=executions_by_status,
        executions_by_platform=executions_by_platform,
    )


@router.get("/articles/reviewed")
def reviewed_articles(
    db: Session = Depends(get_db),
    high_priority_only: bool = False,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _=Depends(require_permission("read:articles")),
):
    # "Reviewed" in Sakti means ready to hunt (NEED_TO_HUNT). This is used by the Hunt Workbench.
    q = db.query(Article).filter(Article.status == ArticleStatus.NEED_TO_HUNT)
    if high_priority_only:
        q = q.filter(Article.is_high_priority.is_(True))
    total = q.count()
    items = q.order_by(Article.created_at.desc()).offset(offset).limit(limit).all()
    return {"items": items, "total": total}


@router.post("/batch")
def batch_generate(
    payload: HuntBatchGenerateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("create:hunts")),
):
    if not payload.article_ids or not payload.platforms:
        raise HTTPException(status_code=400, detail="article_ids and platforms are required")

    created = 0
    for article_id in payload.article_ids:
        article = db.query(Article).filter(Article.id == article_id).first()
        if not article:
            continue
        intel = db.query(ExtractedIntelligence).filter(ExtractedIntelligence.article_id == article_id).all()
        for platform in payload.platforms:
            query_logic = build_query(platform, intel)
            response_hash = _hash_response(platform, query_logic)
            existing = (
                db.query(Hunt)
                .filter(Hunt.article_id == article_id, func.lower(Hunt.platform) == platform.lower())
                .order_by(Hunt.created_at.desc())
                .first()
            )
            if existing and existing.response_hash == response_hash:
                continue
            hunt = Hunt(
                article_id=article_id,
                platform=platform.lower(),
                query_logic=query_logic,
                title=f"{platform.upper()} hunt - {article.title[:80]}",
                initiated_by_id=user.id,
                initiated_by_type="BATCH",
                status="NOT_RUN",
                generated_by_model="deterministic-v1",
                prompt_template_version="v0",
                response_hash=response_hash,
                parent_hunt_id=existing.id if existing else None,
            )
            db.add(hunt)
            created += 1

        if article.status == ArticleStatus.NEED_TO_HUNT:
            article.status = ArticleStatus.HUNT_GENERATED

    db.commit()
    log_event(
        db,
        user_id=user.id,
        event_type="HUNT_TRIGGER",
        action="batch_generate_hunts",
        action_type="BATCH_GENERATE_HUNTS",
        action_category="Hunts",
        resource_type="hunt",
        severity="info",
        success=True,
        request=request,
        details={"article_count": len(payload.article_ids), "platforms": payload.platforms, "created": created},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"created": created}


@router.get("/{hunt_id}", response_model=HuntOut)
def get_hunt(
    hunt_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_permission("read:hunts")),
):
    hunt = db.query(Hunt).filter(Hunt.id == hunt_id).first()
    if not hunt:
        raise HTTPException(status_code=404, detail="Hunt not found")
    return hunt


@router.patch("/{hunt_id}", response_model=HuntOut)
def update_hunt(
    hunt_id: int,
    payload: HuntUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("read:hunts")),
):
    hunt = db.query(Hunt).filter(Hunt.id == hunt_id).first()
    if not hunt:
        raise HTTPException(status_code=404, detail="Hunt not found")

    role = _role(user)
    can_manage = _is_admin(user) or has_api_permission(role, "manage:hunts") or hunt.initiated_by_id == user.id
    if not can_manage:
        raise HTTPException(status_code=403, detail="Permission denied: manage hunt")

    updates = payload.model_dump(exclude_unset=True)
    if "query_logic" in updates and updates["query_logic"] is not None:
        # Keep hash/versioning consistent when query changes.
        hunt.query_logic = updates["query_logic"]
        hunt.response_hash = _hash_response(hunt.platform, hunt.query_logic)
        del updates["query_logic"]
    for k, v in updates.items():
        setattr(hunt, k, v)

    db.commit()
    db.refresh(hunt)

    log_event(
        db,
        user_id=user.id,
        event_type="HUNT_TRIGGER",
        action="update_hunt",
        action_type="UPDATE_HUNT",
        action_category="Hunts",
        resource_type="hunt",
        resource_id=str(hunt_id),
        severity="info",
        success=True,
        request=request,
        details={"hunt_id": hunt_id, "fields": list(payload.model_dump(exclude_unset=True).keys())},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return hunt


@router.delete("/{hunt_id}")
def delete_hunt(
    hunt_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("read:hunts")),
):
    hunt = db.query(Hunt).filter(Hunt.id == hunt_id).first()
    if not hunt:
        raise HTTPException(status_code=404, detail="Hunt not found")

    role = _role(user)
    can_manage = _is_admin(user) or has_api_permission(role, "manage:hunts") or hunt.initiated_by_id == user.id
    if not can_manage:
        raise HTTPException(status_code=403, detail="Permission denied: manage hunt")

    db.delete(hunt)
    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="HUNT_TRIGGER",
        action="delete_hunt",
        action_type="DELETE_HUNT",
        action_category="Hunts",
        resource_type="hunt",
        resource_id=str(hunt_id),
        severity="warning",
        success=True,
        request=request,
        details={"hunt_id": hunt_id},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"deleted": True}


@router.post("/{hunt_id}/execute", response_model=HuntExecutionOut)
def execute_hunt(
    hunt_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("execute:hunts")),
):
    hunt = db.query(Hunt).filter(Hunt.id == hunt_id).first()
    if not hunt:
        raise HTTPException(status_code=404, detail="Hunt not found")

    start = time.perf_counter()

    execution = HuntExecution(
        hunt_id=hunt_id,
        trigger_type="MANUAL",
        status=HuntStatus.RUNNING,
        executed_by_id=user.id,
        executed_at=datetime.utcnow(),
        results=None,
    )
    db.add(execution)
    hunt.status = HuntStatus.RUNNING.value
    db.commit()
    db.refresh(execution)

    connector = (
        db.query(ConnectorConfig)
        .filter(func.lower(ConnectorConfig.connector_type) == hunt.platform.lower(), ConnectorConfig.is_active.is_(True))
        .order_by(ConnectorConfig.created_at.desc())
        .first()
    )

    if not connector or not connector.config:
        execution.status = HuntStatus.FAILED
        execution.hits_count = 0
        execution.error_message = f"{hunt.platform.upper()} connector not configured"
        execution.findings_summary = "Connector not configured. Add connector config in Admin -> Connectors."
        execution.results = {"status": "error", "message": execution.error_message, "platform": hunt.platform}
        hunt.status = HuntStatus.FAILED.value
    else:
        # No external connector execution yet. Keep the flow functional by simulating a run.
        execution.status = HuntStatus.COMPLETED
        execution.hits_count = 0
        execution.findings_summary = "Simulated execution (connector configured). No external platform call was made."
        execution.results = {
            "status": "ok",
            "platform": hunt.platform,
            "query": hunt.query_logic,
            "message": "Simulated execution. Connector is configured but live execution is not enabled yet.",
        }
        hunt.status = HuntStatus.COMPLETED.value

    execution.execution_time_ms = int((time.perf_counter() - start) * 1000)

    db.commit()
    db.refresh(execution)

    log_event(
        db,
        user_id=user.id,
        event_type="HUNT_TRIGGER",
        action="execute_hunt",
        action_type="EXECUTE_HUNT",
        action_category="Hunts",
        resource_type="hunt_execution",
        resource_id=str(execution.id),
        severity="warning" if execution.status != HuntStatus.COMPLETED else "info",
        success=execution.status != HuntStatus.FAILED,
        request=request,
        details={"hunt_id": hunt_id, "status": execution.status.value, "hits": execution.hits_count},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return execution


@router.get("/{hunt_id}/executions", response_model=HuntExecutionList)
def list_executions(
    hunt_id: int,
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _=Depends(require_permission("read:hunts")),
):
    total = db.query(HuntExecution).filter(HuntExecution.hunt_id == hunt_id).count()
    items = (
        db.query(HuntExecution)
        .filter(HuntExecution.hunt_id == hunt_id)
        .order_by(HuntExecution.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return HuntExecutionList(items=items, total=total)
