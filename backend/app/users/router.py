from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..audit.service import log_event
from ..auth.dependencies import get_current_user
from ..auth.passwords import hash_password
from ..auth.permissions import require_admin
from ..auth.refresh_store import revoke_all_refresh_tokens_for_user
from ..auth.unified_permissions import ROLE_API_PERMISSIONS, get_role_pages
from ..core.database import get_db
from ..models import User, UserRole

router = APIRouter(prefix="/users", tags=["users"])


class UserCreate(BaseModel):
    email: str
    username: str
    full_name: str
    role: str = UserRole.VIEWER.value
    password: str | None = None
    is_active: bool = True
    is_saml_user: bool = False


class UserUpdate(BaseModel):
    username: str | None = None
    full_name: str | None = None
    role: str | None = None
    is_active: bool | None = None
    password: str | None = None
    is_saml_user: bool | None = None


def _user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role.value if hasattr(user.role, "value") else str(user.role),
        "is_active": user.is_active,
        "is_saml_user": bool(getattr(user, "is_saml_user", False)),
        "last_login": user.last_login.isoformat() if user.last_login else None,
        "created_at": user.created_at.isoformat() if getattr(user, "created_at", None) else None,
        "updated_at": user.updated_at.isoformat() if getattr(user, "updated_at", None) else None,
    }


@router.get("/my-permissions")
def my_permissions(user: User = Depends(get_current_user)):
    effective_role = getattr(user, "effective_role", user.role)
    is_impersonating = bool(getattr(user, "is_impersonating", False))
    original_role = getattr(user, "original_role", None)

    return {
        "effective_role": effective_role,
        "is_impersonating": is_impersonating,
        "original_role": original_role,
        "accessible_pages": get_role_pages(effective_role),
        "api_permissions": ROLE_API_PERMISSIONS.get(effective_role, []),
    }


@router.get("/available-roles")
def available_roles(user: User = Depends(get_current_user)):
    # Only admins can impersonate in Sakti.
    base_role = user.role.value if hasattr(user.role, "value") else str(user.role)
    if base_role != UserRole.ADMIN.value:
        return {"roles": []}
    return {"roles": [role.value for role in UserRole]}


@router.get("/")
def list_users(request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    users = db.query(User).order_by(User.id.asc()).all()
    log_event(
        db,
        user_id=admin.id,
        event_type="SYSTEM_CONFIG",
        action="list_users",
        action_type="LIST_USERS",
        action_category="User Management",
        resource_type="users",
        severity="info",
        success=True,
        request=request,
        is_impersonating=bool(getattr(admin, "is_impersonating", False)),
        effective_role=getattr(admin, "effective_role", None),
    )
    return {"users": [_user_payload(u) for u in users]}


@router.get("/{user_id}")
def get_user(user_id: int, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    log_event(
        db,
        user_id=admin.id,
        event_type="SYSTEM_CONFIG",
        action="get_user",
        action_type="GET_USER",
        action_category="User Management",
        resource_type="users",
        resource_id=str(user_id),
        severity="info",
        success=True,
        request=request,
        details={"user_id": user_id},
        is_impersonating=bool(getattr(admin, "is_impersonating", False)),
        effective_role=getattr(admin, "effective_role", None),
    )
    return {"user": _user_payload(user)}


@router.post("/")
def create_user(payload: UserCreate, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    email = payload.email.strip().lower()
    username = payload.username.strip()
    role = payload.role.strip().upper()

    if role not in {r.value for r in UserRole}:
        raise HTTPException(status_code=400, detail="Invalid role")

    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already exists")
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=409, detail="Username already exists")

    if payload.is_saml_user:
        hashed = None
    else:
        if not payload.password:
            raise HTTPException(status_code=400, detail="Password required for non-SAML users")
        if len(payload.password) < 12:
            raise HTTPException(status_code=400, detail="Password must be at least 12 characters")
        hashed = hash_password(payload.password)

    user = User(
        email=email,
        username=username,
        full_name=payload.full_name.strip(),
        role=UserRole(role),
        is_active=payload.is_active,
        is_saml_user=bool(payload.is_saml_user),
        hashed_password=hashed,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    log_event(
        db,
        user_id=admin.id,
        event_type="SYSTEM_CONFIG",
        action="create_user",
        action_type="CREATE_USER",
        action_category="User Management",
        resource_type="users",
        resource_id=str(user.id),
        severity="info",
        success=True,
        request=request,
        details={"created_user_id": user.id, "role": role},
        is_impersonating=bool(getattr(admin, "is_impersonating", False)),
        effective_role=getattr(admin, "effective_role", None),
    )

    return {"user": _user_payload(user)}


@router.patch("/{user_id}")
def update_user(user_id: int, payload: UserUpdate, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if payload.username is not None:
        username = payload.username.strip()
        if username != user.username and db.query(User).filter(User.username == username).first():
            raise HTTPException(status_code=409, detail="Username already exists")
        user.username = username

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()

    if payload.role is not None:
        role = payload.role.strip().upper()
        if role not in {r.value for r in UserRole}:
            raise HTTPException(status_code=400, detail="Invalid role")
        user.role = UserRole(role)

    if payload.is_active is not None:
        user.is_active = bool(payload.is_active)

    if payload.is_saml_user is not None:
        user.is_saml_user = bool(payload.is_saml_user)
        if user.is_saml_user:
            user.hashed_password = None

    if payload.password is not None:
        if len(payload.password) < 12:
            raise HTTPException(status_code=400, detail="Password must be at least 12 characters")
        user.hashed_password = hash_password(payload.password)

        # If password changes, revoke existing refresh tokens for the user.
        revoke_all_refresh_tokens_for_user(db, user_id=user.id)

    db.commit()
    db.refresh(user)

    log_event(
        db,
        user_id=admin.id,
        event_type="SYSTEM_CONFIG",
        action="update_user",
        action_type="UPDATE_USER",
        action_category="User Management",
        resource_type="users",
        resource_id=str(user_id),
        severity="info",
        success=True,
        request=request,
        details={"user_id": user_id},
        is_impersonating=bool(getattr(admin, "is_impersonating", False)),
        effective_role=getattr(admin, "effective_role", None),
    )

    return {"user": _user_payload(user)}


@router.delete("/{user_id}")
def delete_user(user_id: int, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot delete self")

    user.is_active = False
    revoke_all_refresh_tokens_for_user(db, user_id=user.id)
    db.commit()

    log_event(
        db,
        user_id=admin.id,
        event_type="SYSTEM_CONFIG",
        action="deactivate_user",
        action_type="DELETE_USER",
        action_category="User Management",
        resource_type="users",
        resource_id=str(user_id),
        severity="warning",
        success=True,
        request=request,
        details={"user_id": user_id},
        is_impersonating=bool(getattr(admin, "is_impersonating", False)),
        effective_role=getattr(admin, "effective_role", None),
    )

    return {"status": "ok"}
