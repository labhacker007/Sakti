from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ReportCreate(BaseModel):
    title: str
    article_ids: list[int] = Field(default_factory=list)
    report_type: str = "executive"
    use_genai: bool = False


class ReportUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    executive_summary: str | None = None
    technical_summary: str | None = None
    key_findings: list[str] | None = None
    recommendations: list[str] | None = None


class ReportShareRequest(BaseModel):
    emails: list[str] = Field(default_factory=list)


class ReportPublishRequest(BaseModel):
    notes: str | None = None


class ReportOut(BaseModel):
    id: int
    title: str
    article_ids: list[int]
    content: str
    executive_summary: str | None = None
    technical_summary: str | None = None
    key_findings: list[str] | None = None
    recommendations: list[str] | None = None
    report_type: str
    status: str
    generated_by_id: int
    generated_at: datetime
    edited_by_id: int | None = None
    edited_at: datetime | None = None
    published_by_id: int | None = None
    published_at: datetime | None = None
    version: int
    shared_with_emails: list[str] | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ReportList(BaseModel):
    items: list[ReportOut]
    total: int


class ReportAutoGenerateRequest(BaseModel):
    report_type: str = "executive"
    days_back: int = 7
    include_high_priority_only: bool = False


def build_report_content(title: str, articles: list[dict[str, Any]], report_type: str) -> dict[str, Any]:
    """Deterministic report generator (no GenAI yet)."""
    lines: list[str] = []
    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"Report type: {report_type}")
    lines.append(f"Generated at: {datetime.utcnow().isoformat()}Z")
    lines.append("")
    lines.append("## Articles")
    for a in articles:
        lines.append(f"- {a.get('title')} ({a.get('source_name')})")
    lines.append("")
    content = "\n".join(lines)

    executive = "This report summarizes recent threat intelligence articles and highlights key risks and recommended actions."
    technical = "Technical details are derived from the ingested articles and extracted intelligence. Review IOCs and hunts for validation."
    return {
        "content": content,
        "executive_summary": executive if report_type in {"executive", "comprehensive"} else None,
        "technical_summary": technical if report_type in {"technical", "comprehensive"} else None,
        "key_findings": [],
        "recommendations": [],
    }

