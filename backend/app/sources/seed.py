from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import FeedSource
from .default_sources import RECOMMENDED_SOURCES


def seed_recommended_sources(db: Session) -> dict[str, int]:
    created = 0
    skipped = 0

    for src in RECOMMENDED_SOURCES:
        exists = (
            db.query(FeedSource)
            .filter((FeedSource.url == src.url) | (FeedSource.name == src.name))
            .first()
        )
        if exists:
            skipped += 1
            continue

        db.add(
            FeedSource(
                name=src.name,
                description=src.description,
                url=src.url,
                feed_type=src.feed_type,
                is_active=src.is_active,
                high_fidelity=src.high_fidelity,
                headers=None,
                refresh_interval_minutes=None,
                auto_fetch_enabled=src.auto_fetch_enabled,
            )
        )
        created += 1

    db.commit()
    return {"created": created, "skipped": skipped}
