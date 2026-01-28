from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth.permissions import require_permission
from ..core.database import get_db
from ..models import Article, ArticleStatus, ExtractedIntelligence, ExtractedIntelligenceType, Hunt, HuntExecution, HuntStatus

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard")
def dashboard_metrics(
    db: Session = Depends(get_db),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    _=Depends(require_permission("read:dashboard")),
):
    q_articles = db.query(Article)
    if start_date:
        q_articles = q_articles.filter(Article.created_at >= start_date)
    if end_date:
        q_articles = q_articles.filter(Article.created_at <= end_date)

    total_articles = q_articles.count()
    processed = q_articles.filter(Article.status.in_([ArticleStatus.REVIEWED, ArticleStatus.ARCHIVED])).count()
    pending = total_articles - processed
    high_priority = q_articles.filter(Article.is_high_priority.is_(True)).count()

    q_intel = db.query(ExtractedIntelligence)
    if start_date:
        q_intel = q_intel.filter(ExtractedIntelligence.created_at >= start_date)
    if end_date:
        q_intel = q_intel.filter(ExtractedIntelligence.created_at <= end_date)
    iocs_extracted = q_intel.filter(ExtractedIntelligence.intelligence_type == ExtractedIntelligenceType.IOC).count()
    ttps_mapped = q_intel.filter(ExtractedIntelligence.intelligence_type != ExtractedIntelligenceType.IOC).count()

    q_hunts = db.query(Hunt)
    if start_date:
        q_hunts = q_hunts.filter(Hunt.created_at >= start_date)
    if end_date:
        q_hunts = q_hunts.filter(Hunt.created_at <= end_date)
    hunts_total = q_hunts.count()

    q_exec = db.query(HuntExecution).join(Hunt, HuntExecution.hunt_id == Hunt.id)
    if start_date:
        q_exec = q_exec.filter(HuntExecution.created_at >= start_date)
    if end_date:
        q_exec = q_exec.filter(HuntExecution.created_at <= end_date)
    hunts_completed = q_exec.filter(HuntExecution.status == HuntStatus.COMPLETED).count()
    hunts_failed = q_exec.filter(HuntExecution.status == HuntStatus.FAILED).count()

    # SLA breach count (same thresholds as Articles stats).
    now = datetime.utcnow()
    sla_breaches_count = 0
    for a in q_articles.all():
        age_s = (now - a.created_at).total_seconds() if a.created_at else 0
        if a.status == ArticleStatus.NEW and age_s > 4 * 3600:
            sla_breaches_count += 1
        elif a.status == ArticleStatus.IN_ANALYSIS and age_s > 24 * 3600:
            sla_breaches_count += 1
        elif a.status == ArticleStatus.NEED_TO_HUNT and age_s > 8 * 3600:
            sla_breaches_count += 1

    sla_rate = 100.0
    if total_articles > 0:
        sla_rate = max(0.0, 100.0 * (1.0 - (sla_breaches_count / float(total_articles))))

    # Intel trends by IOC type. Use python aggregation to stay portable across SQLite/Postgres.
    iocs_by_type: dict[str, int] = {}
    for item in q_intel.filter(ExtractedIntelligence.intelligence_type == ExtractedIntelligenceType.IOC).all():
        ioc_type = "unknown"
        if isinstance(item.meta, dict) and item.meta.get("ioc_type"):
            ioc_type = str(item.meta["ioc_type"])
        iocs_by_type[ioc_type] = iocs_by_type.get(ioc_type, 0) + 1

    hunts_by_platform: dict[str, int] = {
        str(platform): int(count)
        for platform, count in db.query(Hunt.platform, func.count(Hunt.id)).group_by(Hunt.platform).all()
    }

    return {
        "summary": {
            "total_articles": total_articles,
            "articles_processed": processed,
            "articles_pending": pending,
            "high_priority": high_priority,
            "iocs_extracted": iocs_extracted,
            "ttps_mapped": ttps_mapped,
            "hunts_total": hunts_total,
            "hunts_completed": hunts_completed,
            "hunts_failed": hunts_failed,
        },
        "sla": {
            "sla_compliance_rate": round(sla_rate, 1),
            "sla_breaches": sla_breaches_count,
        },
        "efficiency": {
            "genai_extractions": 0,
            "automation_hours_saved": 0,
            "efficiency_score": None,
        },
        "trends": {
            "hunts_by_platform": hunts_by_platform,
            "iocs_by_type": iocs_by_type,
        },
    }


@router.post("/report")
def generate_report():
    return {"status": "not_implemented"}


@router.get("/mitre-csv")
def export_mitre_csv():
    return {"status": "not_implemented"}
