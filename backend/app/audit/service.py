from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from ..models import AuditLog

_SENSITIVE_KEYS = {
    "password",
    "otp",
    "access_token",
    "refresh_token",
    "token",
    "client_secret",
    "api_key",
    "secret",
    "authorization",
}


def get_client_ip(request: Request) -> str | None:
    # If behind a reverse proxy, ensure proxy sets X-Forwarded-For and that
    # Uvicorn proxy headers are configured in production.
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


def _sanitize(obj: Any) -> Any:
    if isinstance(obj, dict):
        cleaned: dict[str, Any] = {}
        for k, v in obj.items():
            if k is None:
                continue
            key_lower = str(k).lower()
            if key_lower in _SENSITIVE_KEYS:
                cleaned[str(k)] = "***"
            else:
                cleaned[str(k)] = _sanitize(v)
        return cleaned
    if isinstance(obj, list):
        return [_sanitize(v) for v in obj]
    return obj


def log_event(
    db: Session,
    *,
    user_id: int | None,
    event_type: str,
    action: str,
    success: bool,
    request: Request | None = None,
    details: dict[str, Any] | None = None,
    is_impersonating: bool = False,
    effective_role: str | None = None,
    # Normalized fields
    action_type: str | None = None,
    action_category: str | None = None,
    resource_type: str | None = None,
    resource_id: str | None = None,
    severity: str | None = None,
    endpoint: str | None = None,
    response_summary: str | None = None,
) -> None:
    ip_address = get_client_ip(request) if request else None
    user_agent = request.headers.get("user-agent") if request else None
    if request and not endpoint:
        endpoint = f"{request.method} {request.url.path}"

    safe_details = _sanitize(details or {})
    if endpoint and "endpoint" not in safe_details:
        safe_details["endpoint"] = endpoint

    db.add(
        AuditLog(
            user_id=user_id,
            event_type=event_type,
            action=action,
            action_type=action_type,
            action_category=action_category,
            resource_type=resource_type,
            resource_id=resource_id,
            severity=severity,
            endpoint=endpoint,
            response_summary=response_summary,
            success=success,
            ip_address=ip_address,
            user_agent=user_agent,
            details=safe_details or None,
            is_impersonating=is_impersonating,
            effective_role=effective_role,
            created_at=datetime.utcnow(),
        )
    )
    db.commit()

