from __future__ import annotations

import csv
import io
from datetime import date, datetime, time, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import String, cast, desc, func, or_
from sqlalchemy.orm import Session

from ..auth.permissions import require_permission
from ..core.database import get_db
from ..models import AuditLog, User

router = APIRouter(prefix="/audit", tags=["audit"])

_KNOWN_ACTIONS: list[str] = [
    "LOGIN",
    "LOGIN_FAILED",
    "LOGOUT",
    "TOKEN_REFRESH",
    "REFRESH_REUSE",
    "SWITCH_ROLE",
    "RESTORE_ROLE",
    "REGISTER",
    "CREATE_USER",
    "UPDATE_USER",
    "DELETE_USER",
    "LIST_USERS",
    "GET_USER",
    "VIEW_ARTICLE",
    "UPDATE_STATUS",
    "UPDATE_ANALYSIS",
    "MARK_READ",
    "MARK_UNREAD",
    "CREATE_SOURCE",
    "UPDATE_SOURCE",
    "DELETE_SOURCE",
    "INGEST_SOURCE",
    "INGEST_ALL_SOURCES",
    "SEED_SOURCES",
    "ADD_WATCHLIST_KEYWORD",
    "TOGGLE_WATCHLIST_KEYWORD",
    "DELETE_WATCHLIST_KEYWORD",
    "REFRESH_WATCHLIST_SCAN",
]


def _range_to_datetimes(start: date | None, end: date | None) -> tuple[datetime | None, datetime | None]:
    if not start and not end:
        return None, None
    if start and not end:
        end = start
    if end and not start:
        start = end
    start_dt = datetime.combine(start, time.min)
    # end is inclusive in UI; use exclusive upper bound
    end_dt = datetime.combine(end, time.max)
    return start_dt, end_dt


def _normalize_action(log: AuditLog) -> str:
    # Prefer normalized action_type; fallback for older rows.
    if log.action_type:
        return log.action_type
    et = (log.event_type or "").upper()
    action = (log.action or "").lower()
    if et == "LOGIN" and not log.success and action in {"login", "register"}:
        return "LOGIN_FAILED"
    if et == "LOGIN" and action == "login":
        return "LOGIN"
    if et == "LOGOUT":
        return "LOGOUT"
    if et == "RBAC_CHANGE" and action == "impersonate":
        return "SWITCH_ROLE"
    if et == "RBAC_CHANGE" and action == "restore_role":
        return "RESTORE_ROLE"
    if et == "SYSTEM_CONFIG" and action == "create_user":
        return "CREATE_USER"
    if et == "SYSTEM_CONFIG" and action == "update_user":
        return "UPDATE_USER"
    if et == "SYSTEM_CONFIG" and action == "deactivate_user":
        return "DELETE_USER"
    if et == "ARTICLE_LIFECYCLE" and action == "view_article":
        return "VIEW_ARTICLE"
    if et == "ARTICLE_LIFECYCLE" and action == "update_status":
        return "UPDATE_STATUS"
    return et or (log.action or "UNKNOWN").upper()


def _normalize_category(log: AuditLog) -> str:
    if log.action_category:
        return log.action_category
    action = _normalize_action(log)
    if action in {"LOGIN", "LOGIN_FAILED", "LOGOUT", "SWITCH_ROLE", "RESTORE_ROLE", "TOKEN_REFRESH", "REFRESH_REUSE", "REGISTER"}:
        return "Authentication"
    if action in {"CREATE_USER", "UPDATE_USER", "DELETE_USER", "LIST_USERS", "GET_USER"}:
        return "User Management"
    if action in {"VIEW_ARTICLE", "UPDATE_STATUS", "UPDATE_ANALYSIS", "MARK_READ", "MARK_UNREAD"}:
        return "Articles"
    return "System"


def _normalize_severity(log: AuditLog) -> str:
    if log.severity:
        return log.severity
    action = _normalize_action(log)
    if action in {"LOGIN_FAILED", "DELETE_USER", "DELETE_SOURCE", "DELETE_WATCHLIST_KEYWORD", "REFRESH_REUSE"}:
        return "warning"
    if not log.success:
        return "warning"
    return "info"


def _category_for_action_name(action: str) -> str:
    a = (action or "").upper()
    if a in {"LOGIN", "LOGIN_FAILED", "LOGOUT", "SWITCH_ROLE", "RESTORE_ROLE", "TOKEN_REFRESH", "REFRESH_REUSE", "REGISTER"}:
        return "Authentication"
    if a in {"CREATE_USER", "UPDATE_USER", "DELETE_USER", "LIST_USERS", "GET_USER"}:
        return "User Management"
    if a in {"VIEW_ARTICLE", "UPDATE_STATUS", "UPDATE_ANALYSIS", "MARK_READ", "MARK_UNREAD"}:
        return "Articles"
    if a in {"CREATE_SOURCE", "UPDATE_SOURCE", "DELETE_SOURCE", "INGEST_SOURCE", "INGEST_ALL_SOURCES", "SEED_SOURCES"}:
        return "System"
    if "WATCHLIST" in a:
        return "System"
    return "System"


def _severity_for_action_name(action: str) -> str:
    a = (action or "").upper()
    if a in {"LOGIN_FAILED", "DELETE_USER", "DELETE_SOURCE", "DELETE_WATCHLIST_KEYWORD", "REFRESH_REUSE"}:
        return "warning"
    return "info"


def _resource_for_action_name(action: str) -> str:
    a = (action or "").upper()
    if a in {"LOGIN", "LOGIN_FAILED", "LOGOUT", "SWITCH_ROLE", "RESTORE_ROLE", "TOKEN_REFRESH", "REFRESH_REUSE", "REGISTER"}:
        return "auth"
    if a in {"CREATE_USER", "UPDATE_USER", "DELETE_USER", "LIST_USERS", "GET_USER"}:
        return "users"
    if "WATCHLIST" in a:
        return "watchlist"
    if a in {"CREATE_SOURCE", "UPDATE_SOURCE", "DELETE_SOURCE", "INGEST_SOURCE", "INGEST_ALL_SOURCES", "SEED_SOURCES"}:
        return "sources"
    if a in {"VIEW_ARTICLE", "UPDATE_STATUS", "UPDATE_ANALYSIS", "MARK_READ", "MARK_UNREAD"}:
        return "article"
    return "system"


def _normalize_resource_type(log: AuditLog) -> str:
    if log.resource_type:
        return log.resource_type
    action = _normalize_action(log)
    if action in {"LOGIN", "LOGIN_FAILED", "LOGOUT", "SWITCH_ROLE", "RESTORE_ROLE", "TOKEN_REFRESH", "REFRESH_REUSE", "REGISTER"}:
        return "auth"
    if action in {"CREATE_USER", "UPDATE_USER", "DELETE_USER", "LIST_USERS", "GET_USER"}:
        return "users"
    if action.startswith("WATCHLIST") or "WATCHLIST" in action:
        return "watchlist"
    if action in {"CREATE_SOURCE", "UPDATE_SOURCE", "DELETE_SOURCE", "INGEST_SOURCE", "INGEST_ALL_SOURCES", "SEED_SOURCES"}:
        return "sources"
    if action in {"VIEW_ARTICLE", "UPDATE_STATUS", "UPDATE_ANALYSIS", "MARK_READ", "MARK_UNREAD"}:
        return "article"
    return "system"


def _serialize_row(log: AuditLog, user: User | None) -> dict[str, Any]:
    username = user.username if user else "system"
    email = user.email if user else None
    role = user.role.value if user and hasattr(user.role, "value") else (str(user.role) if user else None)

    action = _normalize_action(log)
    category = _normalize_category(log)
    severity = _normalize_severity(log)
    resource_type = _normalize_resource_type(log)

    endpoint = log.endpoint
    if not endpoint and isinstance(log.details, dict) and log.details.get("endpoint"):
        endpoint = str(log.details.get("endpoint"))

    return {
        "id": log.id,
        "timestamp": log.created_at.isoformat() + "Z",
        "user_id": log.user_id,
        "username": username,
        "email": email,
        "role": role,
        "effective_role": log.effective_role or role,
        "is_impersonating": bool(log.is_impersonating),
        "action": action,
        "action_category": category.lower().replace(" ", "_"),
        "resource_type": resource_type,
        "resource_id": log.resource_id,
        "severity": severity,
        "result": "success" if log.success else "failure",
        "ip_address": log.ip_address,
        "user_agent": log.user_agent,
        "endpoint": endpoint,
        "request_data": log.details or {},
        "response_summary": log.response_summary,
    }


@router.get("/logs")
def list_logs(
    db: Session = Depends(get_db),
    _=Depends(require_permission("read:audit")),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=10, le=200),
    start_date: date | None = None,
    end_date: date | None = None,
    user_id: int | None = None,
    action: str | None = None,
    resource_type: str | None = None,
    severity: str | None = None,
    search: str | None = None,
):
    start_dt, end_dt = _range_to_datetimes(start_date, end_date)

    q = db.query(AuditLog, User).outerjoin(User, User.id == AuditLog.user_id)

    if start_dt and end_dt:
        q = q.filter(AuditLog.created_at >= start_dt, AuditLog.created_at <= end_dt)
    if user_id is not None:
        q = q.filter(AuditLog.user_id == user_id)
    if action:
        action_up = action.strip().upper()
        q = q.filter(or_(AuditLog.action_type == action_up, AuditLog.event_type == action_up))
    if resource_type:
        q = q.filter(AuditLog.resource_type == resource_type.strip().lower())
    if severity:
        q = q.filter(AuditLog.severity == severity.strip().lower())
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            or_(
                User.username.ilike(like),
                User.email.ilike(like),
                AuditLog.ip_address.ilike(like),
                AuditLog.user_agent.ilike(like),
                AuditLog.endpoint.ilike(like),
                AuditLog.response_summary.ilike(like),
                cast(AuditLog.details, String).ilike(like),
                AuditLog.action.ilike(like),
                AuditLog.event_type.ilike(like),
                AuditLog.action_type.ilike(like),
            )
        )

    total = q.count()
    rows = (
        q.order_by(desc(AuditLog.created_at), desc(AuditLog.id))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    logs = [_serialize_row(log, user) for (log, user) in rows]
    return {"logs": logs, "total": total, "page": page, "page_size": page_size}


@router.get("/logs/{log_id}")
def get_log_detail(log_id: int, db: Session = Depends(get_db), _=Depends(require_permission("read:audit"))):
    row = db.query(AuditLog, User).outerjoin(User, User.id == AuditLog.user_id).filter(AuditLog.id == log_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Log not found")
    log, user = row
    return {"log": _serialize_row(log, user)}


@router.get("/logs/export")
def export_logs_csv(
    db: Session = Depends(get_db),
    _=Depends(require_permission("read:audit")),
    start_date: date | None = None,
    end_date: date | None = None,
    user_id: int | None = None,
    action: str | None = None,
    resource_type: str | None = None,
    severity: str | None = None,
    search: str | None = None,
):
    start_dt, end_dt = _range_to_datetimes(start_date, end_date)
    q = db.query(AuditLog, User).outerjoin(User, User.id == AuditLog.user_id)

    if start_dt and end_dt:
        q = q.filter(AuditLog.created_at >= start_dt, AuditLog.created_at <= end_dt)
    if user_id is not None:
        q = q.filter(AuditLog.user_id == user_id)
    if action:
        action_up = action.strip().upper()
        q = q.filter(or_(AuditLog.action_type == action_up, AuditLog.event_type == action_up))
    if resource_type:
        q = q.filter(AuditLog.resource_type == resource_type.strip().lower())
    if severity:
        q = q.filter(AuditLog.severity == severity.strip().lower())
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            or_(
                User.username.ilike(like),
                User.email.ilike(like),
                AuditLog.ip_address.ilike(like),
                AuditLog.user_agent.ilike(like),
                AuditLog.endpoint.ilike(like),
                AuditLog.response_summary.ilike(like),
                cast(AuditLog.details, String).ilike(like),
                AuditLog.action.ilike(like),
                AuditLog.event_type.ilike(like),
                AuditLog.action_type.ilike(like),
            )
        )

    rows = q.order_by(desc(AuditLog.created_at), desc(AuditLog.id)).limit(50000).all()

    def _iter():
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "id",
                "timestamp",
                "user_id",
                "username",
                "email",
                "role",
                "effective_role",
                "is_impersonating",
                "action",
                "category",
                "resource_type",
                "resource_id",
                "severity",
                "result",
                "ip_address",
                "endpoint",
                "user_agent",
                "details_json",
                "response_summary",
            ]
        )
        yield buf.getvalue()
        buf.seek(0)
        buf.truncate(0)

        for log, user in rows:
            s = _serialize_row(log, user)
            writer.writerow(
                [
                    s["id"],
                    s["timestamp"],
                    s["user_id"],
                    s["username"],
                    s["email"],
                    s["role"],
                    s["effective_role"],
                    s["is_impersonating"],
                    s["action"],
                    s["action_category"],
                    s["resource_type"],
                    s["resource_id"],
                    s["severity"],
                    s["result"],
                    s["ip_address"],
                    s["endpoint"],
                    s["user_agent"],
                    s["request_data"],
                    s["response_summary"],
                ]
            )
            yield buf.getvalue()
            buf.seek(0)
            buf.truncate(0)

    filename = "audit_logs.csv"
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return StreamingResponse(_iter(), media_type="text/csv", headers=headers)


@router.get("/actions")
def list_action_types(db: Session = Depends(get_db), _=Depends(require_permission("read:audit"))):
    # Prefer normalized types where present; fallback to event_type.
    types = (
        db.query(func.coalesce(AuditLog.action_type, AuditLog.event_type).label("t"))
        .distinct()
        .order_by("t")
        .all()
    )
    observed = {str(row[0]) for row in types if row and row[0]}
    values = sorted(observed | set(_KNOWN_ACTIONS))
    return {
        "actions": [
            {
                "value": v,
                "category": _category_for_action_name(v),
                "severity": _severity_for_action_name(v),
                "resource_type": _resource_for_action_name(v),
            }
            for v in values
        ]
    }


@router.get("/users")
def list_audit_users(db: Session = Depends(get_db), _=Depends(require_permission("read:audit"))):
    users = (
        db.query(User.id, User.username, User.email)
        .join(AuditLog, AuditLog.user_id == User.id)
        .distinct()
        .order_by(User.username.asc())
        .all()
    )
    return {"users": [{"id": u.id, "username": u.username, "email": u.email} for u in users]}


@router.get("/stats")
def audit_stats(db: Session = Depends(get_db), _=Depends(require_permission("read:audit"))):
    now = datetime.utcnow()
    start_today = datetime.combine(now.date(), time.min)
    since_24h = now - timedelta(hours=24)

    total_events = db.query(func.count(AuditLog.id)).scalar() or 0
    events_today = db.query(func.count(AuditLog.id)).filter(AuditLog.created_at >= start_today).scalar() or 0

    failed_logins_24h = (
        db.query(func.count(AuditLog.id))
        .filter(
            AuditLog.created_at >= since_24h,
            or_(
                AuditLog.action_type == "LOGIN_FAILED",
                (AuditLog.event_type == "LOGIN") & (AuditLog.success.is_(False)),
            ),
        )
        .scalar()
        or 0
    )

    active_users_24h = (
        db.query(func.count(func.distinct(AuditLog.user_id)))
        .filter(AuditLog.created_at >= since_24h, AuditLog.user_id.is_not(None))
        .scalar()
        or 0
    )

    action_expr = func.coalesce(AuditLog.action_type, AuditLog.event_type)
    action_counts = (
        db.query(action_expr.label("action"), func.count(AuditLog.id).label("count"))
        .group_by(action_expr)
        .order_by(desc("count"))
        .limit(10)
        .all()
    )

    return {
        "total_events": total_events,
        "events_today": events_today,
        "failed_logins_24h": failed_logins_24h,
        "active_users_24h": active_users_24h,
        "top_actions": [{"action": row.action, "count": row.count} for row in action_counts],
    }


# Back-compat endpoints
@router.get("/")
def list_events_legacy(
    db: Session = Depends(get_db),
    _=Depends(require_permission("read:audit")),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=10, le=200),
):
    return list_logs(db=db, page=page, page_size=page_size)


@router.get("/{event_id}")
def get_event_legacy(event_id: int, db: Session = Depends(get_db), _=Depends(require_permission("read:audit"))):
    return get_log_detail(log_id=event_id, db=db)
