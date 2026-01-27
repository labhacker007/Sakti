from datetime import datetime
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from ..models import AuditLog


def get_client_ip(request: Request) -> str | None:
    # If behind a reverse proxy, ensure proxy sets X-Forwarded-For and that
    # FastAPI/Uvicorn proxy headers are configured.
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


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
) -> None:
    ip_address = get_client_ip(request) if request else None
    user_agent = request.headers.get("user-agent") if request else None

    db.add(
        AuditLog(
            user_id=user_id,
            event_type=event_type,
            action=action,
            success=success,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details,
            is_impersonating=is_impersonating,
            effective_role=effective_role,
        )
    )
    db.commit()
