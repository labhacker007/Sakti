from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..audit.service import log_event
from ..auth.permissions import require_admin
from ..auth.unified_permissions import PAGES, ROLE_API_PERMISSIONS, ROLE_PAGES
from ..core.config import settings
from ..core.database import get_db
from ..models import Article, ConnectorConfig, FeedSource, Hunt, Report, User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/settings")
def settings_view(user: User = Depends(require_admin)):
    # Keep this best-effort and safe-by-default; secrets are never returned.
    smtp_host = getattr(settings, "smtp_host", None)
    debug_mode = getattr(settings, "debug", None)
    if debug_mode is None:
        debug_mode = settings.environment != "production"
    return {
        "product": {"name": "Sakti", "version": "0.1.0"},
        "authentication": {
            "saml_sso": "ENABLED" if bool(settings.enable_saml) else "DISABLED",
            "mfa_otp": "ENABLED" if bool(settings.enable_totp) else "DISABLED",
            "jwt_expiry_minutes": settings.access_token_expire_minutes,
        },
        "notifications": {
            "email_smtp": "ON" if bool(smtp_host) else "OFF",
            "slack": "OFF",
            "servicenow": "OFF",
        },
        "feature_flags": {
            "watchlists": True,
            "debug_mode": bool(debug_mode),
        },
        "retention_days": {
            "articles": 90,
            "iocs": 180,
            "ttps": 365,
            "hunts": 180,
            "reports": 730,
            "audit_logs": 365,
        },
    }


@router.get("/stats")
def stats(
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    return {
        "users": db.query(User).count(),
        "feed_sources": db.query(FeedSource).count(),
        "articles": db.query(Article).count(),
        "hunts": db.query(Hunt).count(),
        "active_connectors": db.query(ConnectorConfig).filter(ConnectorConfig.is_active.is_(True)).count(),
        "reports": db.query(Report).count(),
    }


@router.get("/genai/status")
def genai_status(user: User = Depends(require_admin)):
    provider = settings.genai_provider
    return {
        "provider": provider,
        "ollama": {
            "base_url": str(settings.ollama_base_url) if settings.ollama_base_url else None,
            "model": settings.ollama_model,
            "configured": bool(settings.ollama_base_url),
        },
        "openai": {"configured": bool(settings.openai_api_key)},
        "anthropic": {"configured": bool(settings.anthropic_api_key)},
        "gemini": {"configured": bool(settings.gemini_api_key)},
    }


@router.get("/genai/models")
def genai_models(user: User = Depends(require_admin)):
    # No live provider calls yet; provide a stable list for UI wiring.
    return {
        "available": [
            {"provider": "ollama", "model": settings.ollama_model or "llama3:latest"},
            {"provider": "openai", "model": "gpt-4o-mini"},
            {"provider": "anthropic", "model": "claude-3.5-sonnet"},
            {"provider": "gemini", "model": "gemini-1.5-pro"},
        ]
    }


@router.post("/genai/test")
def genai_test(payload: dict, user: User = Depends(require_admin)):
    # Placeholder: this is where a provider call would be made.
    prompt = (payload or {}).get("prompt") or (payload or {}).get("message") or ""
    return {
        "status": "ok",
        "provider": settings.genai_provider,
        "echo": prompt[:500],
        "note": "GenAI provider calls are not enabled yet; this is a stub response.",
    }


@router.get("/rbac/matrix")
def rbac_matrix(user: User = Depends(require_admin)):
    return {
        "pages": PAGES,
        "role_pages": ROLE_PAGES,
        "role_api_permissions": ROLE_API_PERMISSIONS,
    }


@router.put("/rbac/roles/{role}/permissions")
def update_role_permissions(role: str, payload: dict, request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    # Sakti currently uses static RBAC mappings. This endpoint exists for UI wiring and auditability.
    if role not in ROLE_API_PERMISSIONS:
        raise HTTPException(status_code=404, detail="Unknown role")
    log_event(
        db,
        user_id=user.id,
        event_type="RBAC_CHANGE",
        action="update_role_permissions",
        action_type="RBAC_UPDATE_ROLE",
        action_category="RBAC",
        resource_type="role",
        resource_id=role,
        severity="warning",
        success=True,
        request=request,
        details={"role": role, "requested_permissions_count": len((payload or {}).get("permissions", []))},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"status": "not_applied", "role": role, "message": "RBAC overrides not persisted yet."}


@router.get("/rbac/pages/role/{role}")
def page_access(role: str, user: User = Depends(require_admin)):
    if role not in ROLE_PAGES:
        raise HTTPException(status_code=404, detail="Unknown role")
    return {"role": role, "pages": ROLE_PAGES[role]}
