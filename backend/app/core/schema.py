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

    if "audit_logs" in tables:
        cols = {col["name"] for col in insp.get_columns("audit_logs")}
        patches: list[str] = []
        if "action_type" not in cols:
            patches.append("ALTER TABLE audit_logs ADD COLUMN action_type VARCHAR(64)")
        if "action_category" not in cols:
            patches.append("ALTER TABLE audit_logs ADD COLUMN action_category VARCHAR(64)")
        if "resource_type" not in cols:
            patches.append("ALTER TABLE audit_logs ADD COLUMN resource_type VARCHAR(64)")
        if "resource_id" not in cols:
            patches.append("ALTER TABLE audit_logs ADD COLUMN resource_id VARCHAR(128)")
        if "severity" not in cols:
            patches.append("ALTER TABLE audit_logs ADD COLUMN severity VARCHAR(16)")
        if "endpoint" not in cols:
            patches.append("ALTER TABLE audit_logs ADD COLUMN endpoint VARCHAR(255)")
        if "response_summary" not in cols:
            patches.append("ALTER TABLE audit_logs ADD COLUMN response_summary TEXT")

        if patches:
            with engine.begin() as conn:
                for sql in patches:
                    conn.execute(text(sql))

    # Add other dev-time patches here as the schema evolves.
