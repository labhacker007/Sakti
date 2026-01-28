from __future__ import annotations

from sqlalchemy.orm import Session

from ..models import FeedSource
from .default_sources import RECOMMENDED_SOURCES


def seed_recommended_sources(db: Session) -> dict[str, int]:
    created = 0
    skipped = 0
    updated = 0

    for src in RECOMMENDED_SOURCES:
        exists = db.query(FeedSource).filter(FeedSource.name == src.name).first()
        if exists:
            # Light "upsert" so fixes to recommended URLs or descriptions apply on re-seed.
            changed = False
            for key, value in {
                "description": src.description,
                "url": src.url,
                "feed_type": src.feed_type,
                "high_fidelity": src.high_fidelity,
                "is_active": src.is_active,
                "auto_fetch_enabled": src.auto_fetch_enabled,
            }.items():
                if key == "url" and getattr(exists, "url") != value:
                    # Avoid unique-constraint failures when a repo already has a duplicate
                    # record with the target URL (common in dev environments).
                    conflict = (
                        db.query(FeedSource)
                        .filter(FeedSource.url == value, FeedSource.id != exists.id)
                        .first()
                    )
                    if conflict:
                        continue
                if getattr(exists, key) != value:
                    setattr(exists, key, value)
                    changed = True
            if changed:
                updated += 1
            else:
                skipped += 1
            continue

        exists_by_url = db.query(FeedSource).filter(FeedSource.url == src.url).first()
        if exists_by_url:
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
    return {"created": created, "skipped": skipped, "updated": updated}
