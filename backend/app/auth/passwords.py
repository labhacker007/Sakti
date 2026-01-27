from __future__ import annotations

import bcrypt


def hash_password(password: str) -> str:
    # bcrypt includes the salt in the encoded hash.
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:  # noqa: BLE001
        return False
