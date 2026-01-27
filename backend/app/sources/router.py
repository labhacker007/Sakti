from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..ingestion.service import ingest_feed_source
from ..models import Article, FeedSource
from ..auth.permissions import require_permission
from .schemas import FeedSourceCreate, FeedSourceOut, FeedSourceUpdate, SourceStats
from .seed import seed_recommended_sources

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("/", response_model=list[FeedSourceOut])
def list_sources(db: Session = Depends(get_db), _=Depends(require_permission("read:sources"))):
    return db.query(FeedSource).order_by(FeedSource.name.asc()).all()


@router.post("/", response_model=FeedSourceOut)
def create_source(payload: FeedSourceCreate, db: Session = Depends(get_db), _=Depends(require_permission("manage:sources"))):
    existing = db.query(FeedSource).filter(FeedSource.url == str(payload.url)).first()
    if existing:
        raise HTTPException(status_code=409, detail="Source with this URL already exists")

    source = FeedSource(
        name=payload.name,
        description=payload.description,
        url=str(payload.url),
        feed_type=payload.feed_type,
        is_active=payload.is_active,
        high_fidelity=payload.high_fidelity,
        headers=payload.headers,
        refresh_interval_minutes=payload.refresh_interval_minutes,
        auto_fetch_enabled=payload.auto_fetch_enabled,
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


@router.patch("/{source_id}", response_model=FeedSourceOut)
def update_source(source_id: int, payload: FeedSourceUpdate, db: Session = Depends(get_db), _=Depends(require_permission("manage:sources"))):
    source = db.query(FeedSource).filter(FeedSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "url" and value is not None:
            value = str(value)
        setattr(source, field, value)

    source.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(source)
    return source


@router.delete("/{source_id}")
def delete_source(source_id: int, db: Session = Depends(get_db), _=Depends(require_permission("manage:sources"))):
    source = db.query(FeedSource).filter(FeedSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    db.delete(source)
    db.commit()
    return {"status": "deleted"}


@router.post("/{source_id}/ingest")
def ingest_source(source_id: int, db: Session = Depends(get_db), _=Depends(require_permission("manage:sources"))):
    source = db.query(FeedSource).filter(FeedSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    try:
        return ingest_feed_source(db, source)
    except Exception as exc:  # noqa: BLE001
        source.fetch_error = str(exc)
        db.commit()
        raise HTTPException(status_code=500, detail="Failed to ingest source") from exc


@router.post("/ingest-all")
def ingest_all(db: Session = Depends(get_db), _=Depends(require_permission("manage:sources"))):
    sources = db.query(FeedSource).filter(FeedSource.is_active.is_(True)).all()
    results = []
    for source in sources:
        try:
            stats = ingest_feed_source(db, source)
            results.append({"source_id": source.id, **stats})
        except Exception as exc:  # noqa: BLE001
            source.fetch_error = str(exc)
            db.commit()
            results.append({"source_id": source.id, "error": str(exc)})
    return {"results": results}


@router.get("/stats/summary", response_model=list[SourceStats])
def stats_summary(db: Session = Depends(get_db), _=Depends(require_permission("read:sources"))):
    rows = (
        db.query(
            FeedSource.id,
            FeedSource.name,
            FeedSource.last_fetched,
            FeedSource.fetch_error,
            func.count(Article.id).label("article_count"),
        )
        .outerjoin(Article, Article.source_id == FeedSource.id)
        .group_by(FeedSource.id)
        .order_by(FeedSource.name.asc())
        .all()
    )

    return [
        SourceStats(
            source_id=row.id,
            name=row.name,
            article_count=row.article_count,
            last_fetched=row.last_fetched,
            fetch_error=row.fetch_error,
        )
        for row in rows
    ]


@router.get("/refresh/system")
def get_refresh_system(_=Depends(require_permission("manage:sources"))):
    return {"status": "not_implemented"}


@router.put("/refresh/system")
def update_refresh_system(_=Depends(require_permission("manage:sources"))):
    return {"status": "not_implemented"}


@router.post("/seed/recommended")
def seed_recommended(db: Session = Depends(get_db), _=Depends(require_permission("manage:sources"))):
    return seed_recommended_sources(db)
