from __future__ import annotations

from fastapi import Depends, HTTPException

from ..models import User
from .dependencies import get_current_user
from .unified_permissions import has_api_permission


def require_permission(permission: str):
    def _dep(user: User = Depends(get_current_user)) -> User:
        role = getattr(user, "effective_role", user.role)
        if not has_api_permission(role, permission):
            raise HTTPException(status_code=403, detail=f"Permission denied: {permission}")
        return user

    return _dep


def require_admin(user: User = Depends(get_current_user)) -> User:
    role = getattr(user, "effective_role", user.role)
    if role != "ADMIN":
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user
