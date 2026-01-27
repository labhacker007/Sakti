from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from ..auth.jwt_tokens import hash_token
from ..models import RefreshToken


def store_refresh_token(db: Session, *, user_id: int, raw_token: str, expires_at: datetime) -> RefreshToken:
    token_hash = hash_token(raw_token)
    model = RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
    db.add(model)
    db.commit()
    db.refresh(model)
    return model


def get_refresh_token(db: Session, *, raw_token: str) -> RefreshToken | None:
    token_hash = hash_token(raw_token)
    return db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()


def revoke_refresh_token(db: Session, token: RefreshToken) -> None:
    token.revoked_at = datetime.utcnow()
    db.commit()


def rotate_refresh_token(db: Session, *, old: RefreshToken, new: RefreshToken) -> None:
    old.revoked_at = datetime.utcnow()
    old.replaced_by_id = new.id
    old.last_used_at = datetime.utcnow()
    db.commit()


def revoke_all_refresh_tokens_for_user(db: Session, *, user_id: int) -> int:
    """Revoke all active refresh tokens for a user (e.g., suspected token theft/reuse)."""
    now = datetime.utcnow()
    q = db.query(RefreshToken).filter(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
    count = q.count()
    q.update({RefreshToken.revoked_at: now}, synchronize_session=False)
    db.commit()
    return count
