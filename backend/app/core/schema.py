from __future__ import annotations

from time import sleep

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def ensure_schema(engine: Engine) -> None:
    """Best-effort dev schema reconciliation.

    We do not use Alembic yet, so this patches common drift in dev environments
    (e.g. persistent Postgres volume).
    """

    # Wait briefly for database readiness (docker-compose depends_on is not a health check).
    for _ in range(30):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            break
        except Exception:  # noqa: BLE001
            sleep(1)
    else:
        return

    insp = inspect(engine)
    tables = set(insp.get_table_names())

    if "articles" in tables:
        cols = {col["name"] for col in insp.get_columns("articles")}
        if "is_read" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE articles ADD COLUMN is_read BOOLEAN NOT NULL DEFAULT FALSE"))

        if "watchlist_match_keywords" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE articles ADD COLUMN watchlist_match_keywords JSON"))

    # Add other dev-time patches here as the schema evolves.
