from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..audit.service import log_event
from ..auth.permissions import require_permission
from ..core.database import get_db
from ..models import ConnectorConfig, User
from .schemas import ConnectorCreate, ConnectorList, ConnectorOut, ConnectorTestResult, ConnectorUpdate, mask_config

router = APIRouter(prefix="/connectors", tags=["connectors"])


@router.get("/", response_model=ConnectorList)
def list_connectors(
    db: Session = Depends(get_db),
    connector_type: str | None = None,
    include_inactive: bool = False,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _=Depends(require_permission("read:connectors")),
):
    q = db.query(ConnectorConfig)
    if connector_type:
        q = q.filter(func.lower(ConnectorConfig.connector_type) == connector_type.lower())
    if not include_inactive:
        q = q.filter(ConnectorConfig.is_active.is_(True))
    total = q.count()
    items = q.order_by(ConnectorConfig.created_at.desc()).offset(offset).limit(limit).all()
    out_items = []
    for item in items:
        data = ConnectorOut.model_validate(item).model_dump()
        data["config"] = mask_config(item.config)
        out_items.append(data)

    return {"items": out_items, "total": total}


@router.get("/{connector_id}", response_model=ConnectorOut)
def get_connector(
    connector_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_permission("read:connectors")),
):
    item = db.query(ConnectorConfig).filter(ConnectorConfig.id == connector_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Connector not found")
    data = ConnectorOut.model_validate(item).model_dump()
    data["config"] = mask_config(item.config)
    return data


@router.post("/", response_model=ConnectorOut)
def create_connector(
    payload: ConnectorCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("manage:connectors")),
):
    exists = db.query(ConnectorConfig).filter(func.lower(ConnectorConfig.name) == payload.name.lower()).first()
    if exists:
        raise HTTPException(status_code=409, detail="Connector name already exists")

    item = ConnectorConfig(
        name=payload.name.strip(),
        connector_type=payload.connector_type.strip().lower(),
        config=payload.config or {},
        is_active=bool(payload.is_active),
        last_test_status=None,
        last_test_at=None,
        last_error=None,
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    log_event(
        db,
        user_id=user.id,
        event_type="CONNECTOR_CONFIG",
        action="create_connector",
        action_type="CREATE_CONNECTOR",
        action_category="Connectors",
        resource_type="connector",
        resource_id=str(item.id),
        severity="warning",
        success=True,
        request=request,
        details={"name": payload.name, "connector_type": payload.connector_type},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    data = ConnectorOut.model_validate(item).model_dump()
    data["config"] = mask_config(item.config)
    return data


@router.patch("/{connector_id}", response_model=ConnectorOut)
def update_connector(
    connector_id: int,
    payload: ConnectorUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("manage:connectors")),
):
    item = db.query(ConnectorConfig).filter(ConnectorConfig.id == connector_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Connector not found")

    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates and updates["name"]:
        name = updates["name"].strip()
        other = (
            db.query(ConnectorConfig)
            .filter(func.lower(ConnectorConfig.name) == name.lower(), ConnectorConfig.id != connector_id)
            .first()
        )
        if other:
            raise HTTPException(status_code=409, detail="Connector name already exists")
        item.name = name
    if "config" in updates and updates["config"] is not None:
        item.config = updates["config"]
    if "is_active" in updates and updates["is_active"] is not None:
        item.is_active = bool(updates["is_active"])

    db.commit()
    db.refresh(item)

    log_event(
        db,
        user_id=user.id,
        event_type="CONNECTOR_CONFIG",
        action="update_connector",
        action_type="UPDATE_CONNECTOR",
        action_category="Connectors",
        resource_type="connector",
        resource_id=str(connector_id),
        severity="warning",
        success=True,
        request=request,
        details={"connector_id": connector_id, "fields": list(updates.keys())},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    data = ConnectorOut.model_validate(item).model_dump()
    data["config"] = mask_config(item.config)
    return data


@router.delete("/{connector_id}")
def delete_connector(
    connector_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("manage:connectors")),
):
    item = db.query(ConnectorConfig).filter(ConnectorConfig.id == connector_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Connector not found")

    db.delete(item)
    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="CONNECTOR_CONFIG",
        action="delete_connector",
        action_type="DELETE_CONNECTOR",
        action_category="Connectors",
        resource_type="connector",
        resource_id=str(connector_id),
        severity="warning",
        success=True,
        request=request,
        details={"connector_id": connector_id},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return {"deleted": True}


@router.post("/{connector_id}/test", response_model=ConnectorTestResult)
def test_connector(
    connector_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("manage:connectors")),
):
    item = db.query(ConnectorConfig).filter(ConnectorConfig.id == connector_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Connector not found")

    now = datetime.utcnow()
    item.last_test_at = now

    if not item.is_active:
        item.last_test_status = "DISABLED"
        item.last_error = "Connector is disabled"
        status = "disabled"
        message = "Connector disabled"
    elif not item.config:
        item.last_test_status = "ERROR"
        item.last_error = "Missing connector config"
        status = "error"
        message = "Missing connector config"
    else:
        # Placeholder - no external calls yet.
        item.last_test_status = "CONNECTED"
        item.last_error = None
        status = "ok"
        message = "Connector config present (no live test performed)"

    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="CONNECTOR_CONFIG",
        action="test_connector",
        action_type="TEST_CONNECTOR",
        action_category="Connectors",
        resource_type="connector",
        resource_id=str(connector_id),
        severity="info" if status == "ok" else "warning",
        success=True,
        request=request,
        details={"connector_id": connector_id, "status": status, "message": message},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return ConnectorTestResult(status=status, message=message, last_test_at=now)


@router.post("/platform/{platform}/test", response_model=ConnectorTestResult)
def test_platform_connector(
    platform: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("manage:connectors")),
):
    item = (
        db.query(ConnectorConfig)
        .filter(func.lower(ConnectorConfig.connector_type) == platform.lower())
        .order_by(ConnectorConfig.created_at.desc())
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Connector not found for platform")
    return test_connector(item.id, request=request, db=db, user=user)
