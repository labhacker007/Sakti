from __future__ import annotations

from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.logging import logger
from ..models import User, UserRole
from .passwords import hash_password


def bootstrap_admin(db: Session) -> User | None:
    """Create or update a bootstrap admin from env vars.

    If BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD are set, ensure an admin exists.
    """

    # If explicitly configured, use those values.
    email = (settings.bootstrap_admin_email or "").strip().lower()
    username = (settings.bootstrap_admin_username or "admin").strip()
    full_name = (settings.bootstrap_admin_full_name or "Administrator").strip()
    password = settings.bootstrap_admin_password

    # If nothing is configured and no users exist, create a one-time dev bootstrap admin.
    if not email:
        if db.query(User).count() > 0:
            return None
        email = "admin@sakti.local"

    user = db.query(User).filter(User.email == email).first()

    if not user and not password:
        if settings.environment.lower() != "development":
            logger.warning("bootstrap_admin_missing_password", email=email)
            return None
        # Generate a one-time password for local/dev bootstrapping (create only).
        import secrets

        password = secrets.token_urlsafe(18)
        logger.warning("bootstrap_admin_generated_password", email=email, password=password)

    if password and len(password) < 12:
        if settings.environment.lower() != "development":
            logger.warning("bootstrap_admin_password_too_short", email=email)
            return None
        logger.warning("bootstrap_admin_password_too_short_dev", email=email)
    if not user:
        user = User(
            email=email,
            username=username,
            full_name=full_name,
            role=UserRole.ADMIN,
            is_active=True,
            is_saml_user=False,
            hashed_password=hash_password(password),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    # If user exists, keep email stable, but ensure role/password are correct.
    user.username = username
    user.full_name = full_name
    user.role = UserRole.ADMIN
    user.is_active = True
    if password:
        user.hashed_password = hash_password(password)
    db.commit()
    db.refresh(user)
    return user
