from __future__ import annotations

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User
from .jwt_tokens import decode_token

security = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    token: HTTPAuthorizationCredentials | None = Depends(security),
) -> User:
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        payload = decode_token(token.credentials)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=401, detail="Invalid token") from exc
    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token subject")

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    # Attach impersonation info to runtime object (not persisted)
    user.is_impersonating = bool(payload.get("is_impersonating", False))
    user.assumed_role = payload.get("assumed_role")
    user.original_role = payload.get("original_role")
    base_role = user.role.value if hasattr(user.role, "value") else str(user.role)
    user.effective_role = user.assumed_role if user.is_impersonating and user.assumed_role else base_role

    return user


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
    token: HTTPAuthorizationCredentials | None = Depends(security),
) -> User | None:
    if not token:
        return None

    try:
        payload = decode_token(token.credentials)
    except Exception:  # noqa: BLE001
        return None

    if payload.get("type") != "access":
        return None

    user_id = payload.get("sub")
    if not user_id:
        return None

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user or not user.is_active:
        return None

    user.is_impersonating = bool(payload.get("is_impersonating", False))
    user.assumed_role = payload.get("assumed_role")
    user.original_role = payload.get("original_role")
    base_role = user.role.value if hasattr(user.role, "value") else str(user.role)
    user.effective_role = user.assumed_role if user.is_impersonating and user.assumed_role else base_role

    return user
