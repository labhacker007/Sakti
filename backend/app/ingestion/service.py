from __future__ import annotations

import hashlib
from datetime import datetime, timedelta
from typing import Any

import feedparser
import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from ..models import Article, ArticleStatus, FeedSource, WatchlistKeyword


def _normalize_html(content: str) -> str:
    if not content:
        return ""
    soup = BeautifulSoup(content, "html.parser")
    return soup.get_text(" ", strip=True)


def _extract_title(html: str, fallback: str) -> str:
    if not html:
        return fallback
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else None
    return title or fallback


def _hash_external_id(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _entry_content(entry: dict[str, Any]) -> str:
    if entry.get("content"):
        try:
            return entry["content"][0].get("value", "")
        except (IndexError, AttributeError):
            return ""
    return entry.get("summary", "") or entry.get("description", "") or ""


def _entry_published(entry: dict[str, Any]) -> datetime | None:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if parsed:
        return datetime(*parsed[:6])
    return None


def _entry_image(entry: dict[str, Any]) -> str | None:
    if entry.get("media_content"):
        try:
            return entry["media_content"][0].get("url")
        except (IndexError, AttributeError):
            return None
    if entry.get("links"):
        for link in entry["links"]:
            if link.get("type", "").startswith("image/"):
                return link.get("href")
    return None


def _match_keywords(text: str, keywords: list[str]) -> list[str]:
    lowered = text.lower()
    return [keyword for keyword in keywords if keyword in lowered]


def ingest_feed_source(db: Session, source: FeedSource) -> dict[str, Any]:
    headers = source.headers or {}
    request_headers = {
        # Many TI/news sites block unknown or empty user agents.
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    request_headers.update(headers)
    response = httpx.get(
        source.url,
        headers=request_headers,
        timeout=30.0,
        follow_redirects=True,
    )
    response.raise_for_status()

    parsed = feedparser.parse(response.content)
    watchlist_keywords = (
        db.query(WatchlistKeyword)
        .filter(WatchlistKeyword.is_active.is_(True))
        .all()
    )
    keyword_list = [keyword.keyword.lower() for keyword in watchlist_keywords]

    created = 0
    skipped = 0

    entries = parsed.entries
    if source.feed_type in {"url", "html"} and not entries:
        entries = [
            {
                "title": _extract_title(response.text, source.name),
                "link": source.url,
                "summary": response.text[:200000],
            }
        ]

    for entry in entries:
        title = entry.get("title", "(untitled)")
        link = entry.get("link", source.url)
        external_raw = entry.get("id") or entry.get("guid") or f"{link}-{title}"
        external_id = external_raw if len(external_raw) <= 255 else _hash_external_id(external_raw)

        exists = (
            db.query(Article)
            .filter(Article.source_id == source.id, Article.external_id == external_id)
            .first()
        )
        if exists:
            skipped += 1
            continue

        raw_content = _entry_content(entry)[:200000]
        normalized = _normalize_html(raw_content)[:200000]
        summary = normalized[:240] if normalized else None
        haystack = f"{title} {normalized}".lower()
        matched_keywords = _match_keywords(haystack, keyword_list) if keyword_list else []
        is_high_priority = source.high_fidelity or bool(matched_keywords)
        published_at = _entry_published(entry)

        article = Article(
            source_id=source.id,
            external_id=external_id,
            title=title,
            raw_content=raw_content,
            normalized_content=normalized,
            summary=summary,
            url=link,
            image_url=_entry_image(entry),
            published_at=published_at,
            status=ArticleStatus.NEW,
            is_high_priority=is_high_priority,
            watchlist_match_keywords=matched_keywords or None,
        )
        db.add(article)
        created += 1

    source.last_fetched = datetime.utcnow()
    if source.refresh_interval_minutes:
        source.next_fetch = source.last_fetched + timedelta(minutes=source.refresh_interval_minutes)
    source.fetch_error = None

    db.commit()
    return {"created": created, "skipped": skipped, "total": created + skipped}
