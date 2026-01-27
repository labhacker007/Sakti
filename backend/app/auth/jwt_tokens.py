from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timedelta, timezone

from jose import jwt

from ..core.config import settings


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _to_int_ts(dt: datetime) -> int:
    return int(dt.timestamp())


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def create_access_token(
    *,
    user_id: int,
    email: str,
    role: str,
    is_impersonating: bool = False,
    assumed_role: str | None = None,
    original_role: str | None = None,
) -> tuple[str, int]:
    now = _utcnow()
    exp = now + timedelta(minutes=settings.access_token_expire_minutes)

    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "is_impersonating": is_impersonating,
        "assumed_role": assumed_role,
        "original_role": original_role,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "jti": str(uuid.uuid4()),
        "iat": _to_int_ts(now),
        "exp": _to_int_ts(exp),
        "type": "access",
    }

    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm), _to_int_ts(exp)


def create_refresh_token(*, user_id: int) -> tuple[str, int]:
    now = _utcnow()
    exp = now + timedelta(days=settings.refresh_token_expire_days)

    payload = {
        "sub": str(user_id),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "jti": str(uuid.uuid4()),
        "iat": _to_int_ts(now),
        "exp": _to_int_ts(exp),
        "type": "refresh",
    }

    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm), _to_int_ts(exp)


def decode_token(raw: str) -> dict:
    # jose validates exp/iat; we also validate aud/iss
    return jwt.decode(
        raw,
        settings.secret_key,
        algorithms=[settings.jwt_algorithm],
        audience=settings.jwt_audience,
        issuer=settings.jwt_issuer,
        options={"verify_aud": True, "verify_iss": True},
    )
