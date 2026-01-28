from __future__ import annotations

import io
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse, StreamingResponse
from sqlalchemy.orm import Session

from ..audit.service import log_event
from ..auth.permissions import require_permission
from ..core.database import get_db
from ..models import Article, FeedSource, Report, User
from .schemas import (
    ReportAutoGenerateRequest,
    ReportCreate,
    ReportList,
    ReportOut,
    ReportPublishRequest,
    ReportShareRequest,
    ReportUpdate,
    build_report_content,
)

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/", response_model=ReportOut)
def create_report(
    payload: ReportCreate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("create:reports")),
):
    if not payload.title.strip():
        raise HTTPException(status_code=400, detail="Title required")
    if not payload.article_ids:
        raise HTTPException(status_code=400, detail="At least one article required")

    rows = (
        db.query(Article, FeedSource.name)
        .join(FeedSource, FeedSource.id == Article.source_id)
        .filter(Article.id.in_(payload.article_ids))
        .all()
    )
    article_payload = [{"id": a.id, "title": a.title, "source_name": name} for a, name in rows]
    built = build_report_content(payload.title.strip(), article_payload, payload.report_type)

    report = Report(
        title=payload.title.strip(),
        article_ids=payload.article_ids,
        content=built["content"],
        executive_summary=built.get("executive_summary"),
        technical_summary=built.get("technical_summary"),
        key_findings=built.get("key_findings"),
        recommendations=built.get("recommendations"),
        report_type=payload.report_type,
        status="DRAFT",
        generated_by_id=user.id,
        generated_at=datetime.utcnow(),
        edited_by_id=None,
        edited_at=None,
        published_by_id=None,
        published_at=None,
        version=1,
        shared_with_emails=[],
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    log_event(
        db,
        user_id=user.id,
        event_type="REPORT_GENERATION",
        action="create_report",
        action_type="CREATE_REPORT",
        action_category="Reports",
        resource_type="report",
        resource_id=str(report.id),
        severity="info",
        success=True,
        request=request,
        details={"report_id": report.id, "article_count": len(payload.article_ids), "report_type": payload.report_type},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return report


@router.get("/", response_model=ReportList)
def list_reports(
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _=Depends(require_permission("read:reports")),
):
    q = db.query(Report)
    total = q.count()
    items = q.order_by(Report.created_at.desc()).offset(offset).limit(limit).all()
    return ReportList(items=items, total=total)


@router.get("/{report_id}", response_model=ReportOut)
def get_report(
    report_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_permission("read:reports")),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.patch("/{report_id}", response_model=ReportOut)
def update_report(
    report_id: int,
    payload: ReportUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("create:reports")),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.status == "PUBLISHED" and getattr(user, "effective_role", user.role) != "ADMIN":
        raise HTTPException(status_code=403, detail="Published reports are locked")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(report, k, v)

    report.edited_by_id = user.id
    report.edited_at = datetime.utcnow()
    report.version = int(report.version or 1) + 1

    db.commit()
    db.refresh(report)

    log_event(
        db,
        user_id=user.id,
        event_type="REPORT_GENERATION",
        action="update_report",
        action_type="UPDATE_REPORT",
        action_category="Reports",
        resource_type="report",
        resource_id=str(report_id),
        severity="info",
        success=True,
        request=request,
        details={"report_id": report_id, "fields": list(updates.keys())},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )

    return report


@router.post("/{report_id}/publish")
def publish_report(
    report_id: int,
    payload: ReportPublishRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("create:reports")),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    report.status = "PUBLISHED"
    report.published_by_id = user.id
    report.published_at = datetime.utcnow()
    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="REPORT_GENERATION",
        action="publish_report",
        action_type="PUBLISH_REPORT",
        action_category="Reports",
        resource_type="report",
        resource_id=str(report_id),
        severity="warning",
        success=True,
        request=request,
        details={"report_id": report_id, "notes": payload.notes},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"status": "published"}


@router.post("/{report_id}/share")
def share_report(
    report_id: int,
    payload: ReportShareRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("share:reports")),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    emails = [e.strip() for e in payload.emails if e and e.strip()]
    report.shared_with_emails = sorted(set((report.shared_with_emails or []) + emails))
    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="NOTIFICATION",
        action="share_report",
        action_type="SHARE_REPORT",
        action_category="Reports",
        resource_type="report",
        resource_id=str(report_id),
        severity="info",
        success=True,
        request=request,
        details={"report_id": report_id, "emails": emails[:25]},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"status": "queued", "shared_with": emails}


@router.get("/{report_id}/export/pdf")
def export_pdf(
    report_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_permission("read:reports")),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=501, detail="PDF export dependency missing") from exc

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    width, height = letter

    y = height - 72
    c.setFont("Helvetica-Bold", 14)
    c.drawString(72, y, report.title[:120])
    y -= 24
    c.setFont("Helvetica", 10)
    c.drawString(72, y, f"Report ID: {report.id}   Type: {report.report_type}   Status: {report.status}")
    y -= 24

    c.setFont("Helvetica", 9)
    text = c.beginText(72, y)
    for line in (report.content or "").splitlines():
        if y <= 72:
            c.drawText(text)
            c.showPage()
            y = height - 72
            text = c.beginText(72, y)
            c.setFont("Helvetica", 9)
        text.textLine(line[:200])
        y -= 11
    c.drawText(text)
    c.showPage()
    c.save()

    buf.seek(0)
    return StreamingResponse(buf, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=report_{report.id}.pdf"})


@router.get("/{report_id}/export/html")
def export_html(
    report_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_permission("read:reports")),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>{report.title}</title></head>
<body><h1>{report.title}</h1><pre>{(report.content or '').replace('<','&lt;')}</pre></body></html>"""
    return PlainTextResponse(html, media_type="text/html")


@router.get("/{report_id}/export/csv")
def export_csv(
    report_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_permission("read:reports")),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    safe_title = (report.title or "").replace('"', '""')
    lines = ["field,value"]
    lines.append(f"id,{report.id}")
    lines.append(f'title,"{safe_title}"')
    lines.append(f"report_type,{report.report_type}")
    lines.append(f"status,{report.status}")
    csv_text = "\n".join(lines) + "\n"
    return PlainTextResponse(csv_text, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=report_{report.id}.csv"})


@router.delete("/{report_id}")
def delete_report(
    report_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("delete:reports")),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    db.delete(report)
    db.commit()

    log_event(
        db,
        user_id=user.id,
        event_type="REPORT_GENERATION",
        action="delete_report",
        action_type="DELETE_REPORT",
        action_category="Reports",
        resource_type="report",
        resource_id=str(report_id),
        severity="warning",
        success=True,
        request=request,
        details={"report_id": report_id},
        is_impersonating=bool(getattr(user, "is_impersonating", False)),
        effective_role=getattr(user, "effective_role", None),
    )
    return {"deleted": True}


@router.post("/generate/auto")
def generate_auto(
    payload: ReportAutoGenerateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("create:reports")),
):
    since = datetime.utcnow() - timedelta(days=max(1, int(payload.days_back or 7)))
    q = db.query(Article).filter(Article.created_at >= since)
    if payload.include_high_priority_only:
        q = q.filter(Article.is_high_priority.is_(True))
    articles = q.order_by(Article.created_at.desc()).limit(50).all()
    article_ids = [a.id for a in articles]
    if not article_ids:
        raise HTTPException(status_code=400, detail="No articles in selected period")

    return create_report(
        ReportCreate(title=f"Auto {payload.report_type} report", article_ids=article_ids, report_type=payload.report_type),
        request=request,
        db=db,
        user=user,
    )
