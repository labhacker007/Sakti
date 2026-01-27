from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi_limiter.depends import RateLimiter
from sqlalchemy.orm import Session

from ..audit.service import log_event
from ..core.config import settings
from ..core.database import get_db
from ..models import User, UserRole
from .dependencies import get_current_user, get_optional_user
from .jwt_tokens import create_access_token, create_refresh_token, decode_token
from .passwords import hash_password, verify_password
from .refresh_store import (
    get_refresh_token,
    revoke_all_refresh_tokens_for_user,
    rotate_refresh_token,
    store_refresh_token,
)
from .schemas import LoginRequest, RefreshRequest, RegisterRequest, SwitchRoleRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


def _user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role.value if hasattr(user.role, "value") else str(user.role),
        "is_active": user.is_active,
    }


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(RateLimiter(times=10, seconds=60))])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()

    if not user or not user.is_active or not user.hashed_password:
        log_event(
            db,
            user_id=user.id if user else None,
            event_type="LOGIN",
            action="login",
            action_type="LOGIN_FAILED",
            action_category="Authentication",
            resource_type="auth",
            severity="warning",
            success=False,
            request=request,
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(payload.password, user.hashed_password):
        log_event(
            db,
            user_id=user.id,
            event_type="LOGIN",
            action="login",
            action_type="LOGIN_FAILED",
            action_category="Authentication",
            resource_type="auth",
            severity="warning",
            success=False,
            request=request,
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Optional TOTP
    if getattr(user, "otp_enabled", False):
        if not payload.otp:
            raise HTTPException(status_code=400, detail="OTP required")
        if not settings.enable_totp:
            raise HTTPException(status_code=400, detail="OTP not enabled on server")
        try:
            import pyotp

            totp = pyotp.TOTP(user.otp_secret)
            if not totp.verify(payload.otp, valid_window=1):
                log_event(
                    db,
                    user_id=user.id,
                    event_type="LOGIN",
                    action="login",
                    action_type="LOGIN_FAILED",
                    action_category="Authentication",
                    resource_type="auth",
                    severity="warning",
                    success=False,
                    request=request,
                )
                raise HTTPException(status_code=401, detail="Invalid OTP")
        except HTTPException:
            raise
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=500, detail="OTP validation failed") from exc

    access_token, access_exp = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role.value if hasattr(user.role, "value") else str(user.role),
    )
    refresh_token, refresh_exp = create_refresh_token(user_id=user.id)

    store_refresh_token(db, user_id=user.id, raw_token=refresh_token, expires_at=datetime.utcfromtimestamp(refresh_exp))

    user.last_login = datetime.utcnow()
    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="LOGIN",
        action="login",
        action_type="LOGIN",
        action_category="Authentication",
        resource_type="auth",
        severity="info",
        success=True,
        request=request,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=max(0, access_exp - int(datetime.utcnow().timestamp())),
        user=_user_payload(user),
    )


@router.post("/register", response_model=TokenResponse, dependencies=[Depends(RateLimiter(times=3, seconds=60))])
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if not settings.enable_registration or settings.environment.lower() != "development":
        raise HTTPException(status_code=404, detail="Registration not enabled")

    email = payload.email.strip().lower()
    username = payload.username.strip()

    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already exists")
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=409, detail="Username already exists")
    if len(payload.password) < 12:
        raise HTTPException(status_code=400, detail="Password must be at least 12 characters")

    user = User(
        email=email,
        username=username,
        full_name=payload.full_name.strip(),
        role=UserRole.VIEWER,
        is_active=True,
        is_saml_user=False,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    access_token, access_exp = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role.value if hasattr(user.role, "value") else str(user.role),
    )
    refresh_token, refresh_exp = create_refresh_token(user_id=user.id)
    store_refresh_token(db, user_id=user.id, raw_token=refresh_token, expires_at=datetime.utcfromtimestamp(refresh_exp))

    log_event(
        db,
        user_id=user.id,
        event_type="LOGIN",
        action="register",
        action_type="REGISTER",
        action_category="Authentication",
        resource_type="auth",
        severity="info",
        success=True,
        request=request,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=max(0, access_exp - int(datetime.utcnow().timestamp())),
        user=_user_payload(user),
    )


@router.post("/refresh", response_model=TokenResponse, dependencies=[Depends(RateLimiter(times=20, seconds=60))])
def refresh(payload: RefreshRequest, request: Request, db: Session = Depends(get_db)):
    raw = payload.refresh_token
    try:
        decoded = decode_token(raw)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc

    if decoded.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")

    token_row = get_refresh_token(db, raw_token=raw)
    if not token_row:
        raise HTTPException(status_code=401, detail="Refresh token revoked")

    user_id = int(decoded.get("sub"))
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    if token_row.user_id != user.id:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    now = datetime.utcnow()
    if token_row.expires_at <= now:
        token_row.revoked_at = now
        db.commit()
        raise HTTPException(status_code=401, detail="Refresh token expired")

    # If a rotated token is presented again, treat it as suspected reuse/theft and revoke all sessions.
    if token_row.revoked_at is not None:
        if token_row.replaced_by_id is not None:
            revoked = revoke_all_refresh_tokens_for_user(db, user_id=user.id)
            log_event(
                db,
                user_id=user.id,
                event_type="LOGIN",
                action="refresh_reuse",
                action_type="REFRESH_REUSE",
                action_category="Authentication",
                resource_type="auth",
                severity="warning",
                success=False,
                request=request,
                details={"revoked_sessions": revoked},
            )
        raise HTTPException(status_code=401, detail="Refresh token revoked")

    # Rotate refresh token
    new_refresh, new_refresh_exp = create_refresh_token(user_id=user.id)
    new_row = store_refresh_token(
        db,
        user_id=user.id,
        raw_token=new_refresh,
        expires_at=datetime.utcfromtimestamp(new_refresh_exp),
    )
    rotate_refresh_token(db, old=token_row, new=new_row)

    access_token, access_exp = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role.value if hasattr(user.role, "value") else str(user.role),
    )

    log_event(
        db,
        user_id=user.id,
        event_type="LOGIN",
        action="refresh",
        action_type="TOKEN_REFRESH",
        action_category="Authentication",
        resource_type="auth",
        severity="info",
        success=True,
        request=request,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        expires_in=max(0, access_exp - int(datetime.utcnow().timestamp())),
        user=_user_payload(user),
    )


@router.post("/logout")
def logout(payload: RefreshRequest, request: Request, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    raw = payload.refresh_token
    token_row = get_refresh_token(db, raw_token=raw)
    if token_row and token_row.revoked_at is None:
        token_row.revoked_at = datetime.utcnow()
        db.commit()

    log_event(
        db,
        user_id=user.id if user else None,
        event_type="LOGOUT",
        action="logout",
        action_type="LOGOUT",
        action_category="Authentication",
        resource_type="auth",
        severity="info",
        success=True,
        request=request,
        is_impersonating=bool(getattr(user, "is_impersonating", False)) if user else False,
        effective_role=getattr(user, "effective_role", None) if user else None,
    )
    return {"status": "ok"}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {
        "user": _user_payload(user),
        "effective_role": getattr(user, "effective_role", user.role),
        "is_impersonating": bool(getattr(user, "is_impersonating", False)),
        "assumed_role": getattr(user, "assumed_role", None),
        "original_role": getattr(user, "original_role", None),
    }


@router.get("/saml/status")
def saml_status():
    return {"enabled": settings.enable_saml}


@router.get("/saml/login")
def saml_login():
    if not settings.enable_saml:
        raise HTTPException(status_code=404, detail="SAML not enabled")
    raise HTTPException(status_code=501, detail="SAML login not implemented")


@router.post("/saml/callback")
def saml_callback():
    if not settings.enable_saml:
        raise HTTPException(status_code=404, detail="SAML not enabled")
    raise HTTPException(status_code=501, detail="SAML callback not implemented")


@router.post("/switch-role")
def switch_role(payload: SwitchRoleRequest, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Check the real role, not the effective (impersonated) role.
    if (user.role.value if hasattr(user.role, "value") else str(user.role)) != "ADMIN":
        raise HTTPException(status_code=403, detail="Admin privileges required")

    target = payload.target_role.strip().upper()
    if target not in {role.value for role in UserRole}:
        raise HTTPException(status_code=400, detail="Invalid target role")

    access_token, access_exp = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role.value if hasattr(user.role, "value") else str(user.role),
        is_impersonating=True,
        assumed_role=target,
        original_role=user.role.value if hasattr(user.role, "value") else str(user.role),
    )

    log_event(
        db,
        user_id=user.id,
        event_type="RBAC_CHANGE",
        action="impersonate",
        action_type="SWITCH_ROLE",
        action_category="Authentication",
        resource_type="auth",
        severity="info",
        success=True,
        request=request,
        details={"assumed_role": target, "original_role": user.role.value if hasattr(user.role, "value") else str(user.role)},
        is_impersonating=True,
        effective_role=target,
    )

    return {
        "access_token": access_token,
        "refresh_token": payload.refresh_token,
        "token_type": "bearer",
        "expires_in": max(0, access_exp - int(datetime.utcnow().timestamp())),
        "message": f"Now viewing as {target} role",
        "impersonated_role": target,
        "original_role": user.role.value if hasattr(user.role, "value") else str(user.role),
    }


@router.post("/restore-role")
def restore_role(payload: SwitchRoleRequest, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Only the original ADMIN can restore.
    if (user.role.value if hasattr(user.role, "value") else str(user.role)) != "ADMIN":
        raise HTTPException(status_code=403, detail="Admin privileges required")

    access_token, access_exp = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role.value if hasattr(user.role, "value") else str(user.role),
        is_impersonating=False,
        assumed_role=None,
        original_role=None,
    )

    log_event(
        db,
        user_id=user.id,
        event_type="RBAC_CHANGE",
        action="restore_role",
        action_type="RESTORE_ROLE",
        action_category="Authentication",
        resource_type="auth",
        severity="info",
        success=True,
        request=request,
        details={"restored_role": user.role.value if hasattr(user.role, "value") else str(user.role)},
        is_impersonating=False,
        effective_role=user.role.value if hasattr(user.role, "value") else str(user.role),
    )

    return {
        "access_token": access_token,
        "refresh_token": payload.refresh_token,
        "token_type": "bearer",
        "expires_in": max(0, access_exp - int(datetime.utcnow().timestamp())),
        "message": "Role restored",
        "impersonated_role": None,
        "original_role": None,
    }
