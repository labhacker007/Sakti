from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from ..models import User


@dataclass
class TokenUser:
    id: int
    email: str
    username: str
    full_name: str
    role: str
    is_active: bool

    # token context
    is_impersonating: bool = False
    assumed_role: str | None = None
    original_role: str | None = None

    @property
    def effective_role(self) -> str:
        if self.is_impersonating and self.assumed_role:
            return self.assumed_role
        return self.role


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()
