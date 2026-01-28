from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .core.database import Base


class ArticleStatus(str, Enum):
    NEW = "NEW"
    IN_ANALYSIS = "IN_ANALYSIS"
    NEED_TO_HUNT = "NEED_TO_HUNT"
    HUNT_GENERATED = "HUNT_GENERATED"
    REVIEWED = "REVIEWED"
    ARCHIVED = "ARCHIVED"


class HuntStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    PARTIAL = "PARTIAL"


class UserRole(str, Enum):
    ADMIN = "ADMIN"
    EXECUTIVE = "EXECUTIVE"
    MANAGER = "MANAGER"
    TI = "TI"
    TH = "TH"
    IR = "IR"
    VIEWER = "VIEWER"


class ExtractedIntelligenceType(str, Enum):
    IOC = "IOC"
    IOA = "IOA"
    TTP = "TTP"
    ATLAS = "ATLAS"


class AuditEventType(str, Enum):
    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"
    ARTICLE_LIFECYCLE = "ARTICLE_LIFECYCLE"
    EXTRACTION = "EXTRACTION"
    CONNECTOR_CONFIG = "CONNECTOR_CONFIG"
    HUNT_TRIGGER = "HUNT_TRIGGER"
    NOTIFICATION = "NOTIFICATION"
    REPORT_GENERATION = "REPORT_GENERATION"
    RBAC_CHANGE = "RBAC_CHANGE"
    SYSTEM_CONFIG = "SYSTEM_CONFIG"
    GENAI_SUMMARIZATION = "GENAI_SUMMARIZATION"
    KNOWLEDGE_BASE = "KNOWLEDGE_BASE"


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)
    full_name: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole), default=UserRole.VIEWER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_saml_user: Mapped[bool] = mapped_column(Boolean, default=False)
    saml_nameid: Mapped[str | None] = mapped_column(String(255), nullable=True)
    otp_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    otp_secret: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    replaced_by_id: Mapped[int | None] = mapped_column(ForeignKey("refresh_tokens.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(128))

    # Normalized fields used for filtering/reporting.
    action_type: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    action_category: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    resource_type: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    resource_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    severity: Mapped[str | None] = mapped_column(String(16), index=True, nullable=True)
    endpoint: Mapped[str | None] = mapped_column(String(255), nullable=True)
    response_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    success: Mapped[bool] = mapped_column(Boolean, default=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    is_impersonating: Mapped[bool] = mapped_column(Boolean, default=False)
    effective_role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class FeedSource(Base, TimestampMixin):
    __tablename__ = "feed_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    description: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(String(2048), unique=True)
    feed_type: Mapped[str] = mapped_column(String(50))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    high_fidelity: Mapped[bool] = mapped_column(Boolean, default=False)
    headers: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    last_fetched: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    next_fetch: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    fetch_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    refresh_interval_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    auto_fetch_enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class Article(Base, TimestampMixin):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("feed_sources.id"))
    external_id: Mapped[str] = mapped_column(String(255), index=True)
    title: Mapped[str] = mapped_column(Text)
    raw_content: Mapped[str] = mapped_column(Text)
    normalized_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str] = mapped_column(String(2048))
    image_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[ArticleStatus] = mapped_column(SAEnum(ArticleStatus), default=ArticleStatus.NEW)
    assigned_analyst_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    genai_analysis_remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    executive_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    technical_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    analyzed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    analyzed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_high_priority: Mapped[bool] = mapped_column(Boolean, default=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    watchlist_match_keywords: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)


class ExtractedIntelligence(Base, TimestampMixin):
    __tablename__ = "extracted_intelligence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"))
    hunt_execution_id: Mapped[int | None] = mapped_column(ForeignKey("hunt_executions.id"), nullable=True)
    intelligence_type: Mapped[ExtractedIntelligenceType] = mapped_column(SAEnum(ExtractedIntelligenceType))
    value: Mapped[str] = mapped_column(Text)
    confidence: Mapped[int] = mapped_column(Integer)
    evidence: Mapped[str] = mapped_column(Text)
    mitre_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    meta: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    is_reviewed: Mapped[bool] = mapped_column(Boolean, default=False)
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_false_positive: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class Hunt(Base, TimestampMixin):
    __tablename__ = "hunts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"))
    platform: Mapped[str] = mapped_column(String(50))
    query_logic: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    initiated_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    initiated_by_type: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(50))
    generated_by_model: Mapped[str] = mapped_column(String(100))
    prompt_template_version: Mapped[str] = mapped_column(String(50))
    response_hash: Mapped[str] = mapped_column(String(128))
    parent_hunt_id: Mapped[int | None] = mapped_column(ForeignKey("hunts.id"), nullable=True)


class HuntExecution(Base, TimestampMixin):
    __tablename__ = "hunt_executions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hunt_id: Mapped[int] = mapped_column(ForeignKey("hunts.id"))
    trigger_type: Mapped[str] = mapped_column(String(50))
    status: Mapped[HuntStatus] = mapped_column(SAEnum(HuntStatus), default=HuntStatus.PENDING)
    executed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    results: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    findings_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    hits_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    email_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    servicenow_ticket_id: Mapped[str | None] = mapped_column(String(255), nullable=True)


class Report(Base, TimestampMixin):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    article_ids: Mapped[list[int]] = mapped_column(JSON)
    content: Mapped[str] = mapped_column(Text)
    executive_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    technical_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_findings: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    recommendations: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    report_type: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(50))
    generated_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    edited_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    edited_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    published_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    shared_with_emails: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)


class WatchlistKeyword(Base, TimestampMixin):
    __tablename__ = "watchlist_keywords"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    keyword: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class ConnectorConfig(Base, TimestampMixin):
    __tablename__ = "connector_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    connector_type: Mapped[str] = mapped_column(String(64), index=True)
    config: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    last_test_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_test_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)


class ArticleComment(Base, TimestampMixin):
    __tablename__ = "article_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("article_comments.id"), nullable=True)

    comment_text: Mapped[str] = mapped_column(Text)
    is_internal: Mapped[bool] = mapped_column(Boolean, default=True)
