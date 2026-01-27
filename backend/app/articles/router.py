from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import Article
from .schemas import (
    ArticleAnalysisUpdate,
    ArticleList,
    ArticleOut,
    ArticleReadUpdate,
    ArticleStatusUpdate,
)

router = APIRouter(prefix="/articles", tags=["articles"])


@router.get("/triage", response_model=ArticleList)
def triage_queue(
    db: Session = Depends(get_db),
    source_id: int | None = None,
    status: str | None = None,
    unread_only: bool = False,
    high_priority_only: bool = False,
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    query = db.query(Article)

    if source_id:
        query = query.filter(Article.source_id == source_id)
    if status:
        query = query.filter(Article.status == status)
    if unread_only:
        query = query.filter(Article.is_read.is_(False))
    if high_priority_only:
        query = query.filter(Article.is_high_priority.is_(True))
    if search:
        like = f"%{search}%"
        query = query.filter(or_(Article.title.ilike(like), Article.normalized_content.ilike(like)))

    total = query.count()
    items = (
        query.order_by(Article.published_at.desc().nullslast(), Article.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return ArticleList(items=items, total=total)


@router.get("/{article_id}", response_model=ArticleOut)
def get_article(article_id: int, db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return article


@router.patch("/{article_id}/status")
def update_status(article_id: int, payload: ArticleStatusUpdate, db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    article.status = payload.status
    db.commit()
    return {"status": "updated"}


@router.patch("/{article_id}/analysis")
def update_analysis(article_id: int, payload: ArticleAnalysisUpdate, db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(article, field, value)
    db.commit()
    return {"status": "updated"}


@router.patch("/{article_id}/read")
def update_read(article_id: int, payload: ArticleReadUpdate, db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    article.is_read = payload.is_read
    db.commit()
    return {"status": "updated"}


@router.post("/{article_id}/extract-intelligence")
def extract_intelligence(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.post("/{article_id}/summarize")
def summarize(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.get("/{article_id}/comments")
def list_comments(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.post("/{article_id}/comments")
def add_comment(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.post("/{article_id}/assign")
def assign_article(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.post("/{article_id}/claim")
def claim_article(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.get("/{article_id}/export/pdf")
def export_pdf(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.get("/{article_id}/export/csv")
def export_csv(article_id: int):
    return {"status": "not_implemented", "article_id": article_id}


@router.get("/intelligence/list")
def list_intelligence():
    return {"status": "not_implemented"}


@router.get("/intelligence/summary")
def intelligence_summary():
    return {"status": "not_implemented"}


@router.post("/intelligence/{intelligence_id}/review")
def review_intelligence(intelligence_id: int):
    return {"status": "not_implemented", "intelligence_id": intelligence_id}


@router.delete("/intelligence/{intelligence_id}")
def delete_intelligence(intelligence_id: int):
    return {"status": "not_implemented", "intelligence_id": intelligence_id}
