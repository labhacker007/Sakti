from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ConnectorCreate(BaseModel):
    name: str
    connector_type: str
    config: dict[str, Any] | None = None
    is_active: bool = True


class ConnectorUpdate(BaseModel):
    name: str | None = None
    config: dict[str, Any] | None = None
    is_active: bool | None = None


class ConnectorOut(BaseModel):
    id: int
    name: str
    connector_type: str
    config: dict[str, Any] | None = None
    is_active: bool
    last_test_at: datetime | None = None
    last_test_status: str | None = None
    last_error: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConnectorList(BaseModel):
    items: list[ConnectorOut]
    total: int


class ConnectorTestResult(BaseModel):
    status: str
    message: str
    last_test_at: datetime


_MASK_KEYS = {"client_secret", "api_key", "password", "token", "secret"}


def mask_config(config: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(config, dict):
        return config
    masked: dict[str, Any] = {}
    for k, v in config.items():
        if str(k).lower() in _MASK_KEYS:
            masked[k] = "***"
        else:
            masked[k] = v
    return masked

