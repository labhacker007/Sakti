from __future__ import annotations

import re
from dataclasses import dataclass

from bs4 import BeautifulSoup


@dataclass(frozen=True)
class ExtractedItem:
    kind: str  # IOC | TTP | ATLAS
    value: str
    ioc_type: str | None = None
    mitre_id: str | None = None
    confidence: int = 70
    evidence: str | None = None


_RE_IPV4 = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")
_RE_IPV6 = re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{1,4}\b")
_RE_EMAIL = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
_RE_URL = re.compile(r"\bhttps?://[^\s<>\"]+\b", re.IGNORECASE)
_RE_MD5 = re.compile(r"\b[a-fA-F0-9]{32}\b")
_RE_SHA1 = re.compile(r"\b[a-fA-F0-9]{40}\b")
_RE_SHA256 = re.compile(r"\b[a-fA-F0-9]{64}\b")
_RE_CVE = re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.IGNORECASE)
_RE_DOMAIN = re.compile(r"\b(?:[a-zA-Z0-9-]{1,63}\.)+(?:[a-zA-Z]{2,63})\b")
_RE_MITRE_TTP = re.compile(r"\bT\d{4}(?:\.\d{3})?\b")
_RE_ATLAS = re.compile(r"\bAML\.T\d{4}\b", re.IGNORECASE)


def normalize_text(text_or_html: str) -> str:
    if not text_or_html:
        return ""
    # Strip HTML and collapse whitespace.
    soup = BeautifulSoup(text_or_html, "html.parser")
    text = soup.get_text(" ", strip=True)
    return re.sub(r"\s+", " ", text).strip()


def _dedupe(items: list[ExtractedItem]) -> list[ExtractedItem]:
    seen: set[tuple[str, str]] = set()
    out: list[ExtractedItem] = []
    for it in items:
        key = (it.kind, it.value)
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out


def extract_iocs_and_ttps(text_or_html: str) -> list[ExtractedItem]:
    text = normalize_text(text_or_html)
    if not text:
        return []

    items: list[ExtractedItem] = []

    for v in _RE_IPV4.findall(text):
        items.append(ExtractedItem(kind="IOC", value=v, ioc_type="ipv4", confidence=85))
    for v in _RE_IPV6.findall(text):
        items.append(ExtractedItem(kind="IOC", value=v, ioc_type="ipv6", confidence=80))
    for v in _RE_EMAIL.findall(text):
        items.append(ExtractedItem(kind="IOC", value=v.lower(), ioc_type="email", confidence=75))
    for v in _RE_URL.findall(text):
        items.append(ExtractedItem(kind="IOC", value=v, ioc_type="url", confidence=80))
    for v in _RE_CVE.findall(text):
        items.append(ExtractedItem(kind="IOC", value=v.upper(), ioc_type="cve", confidence=90))
    for v in _RE_SHA256.findall(text):
        items.append(ExtractedItem(kind="IOC", value=v.lower(), ioc_type="hash_sha256", confidence=90))
    for v in _RE_SHA1.findall(text):
        items.append(ExtractedItem(kind="IOC", value=v.lower(), ioc_type="hash_sha1", confidence=85))
    for v in _RE_MD5.findall(text):
        items.append(ExtractedItem(kind="IOC", value=v.lower(), ioc_type="hash_md5", confidence=80))

    # Domain extraction is noisy; exclude obvious false positives from URLs/emails already captured.
    for v in _RE_DOMAIN.findall(text):
        if v.lower().startswith("http"):
            continue
        if "@" in v:
            continue
        # avoid matching CVE-2024-1234 like patterns
        if v.upper().startswith("CVE-"):
            continue
        items.append(ExtractedItem(kind="IOC", value=v.lower(), ioc_type="domain", confidence=65))

    for v in _RE_MITRE_TTP.findall(text):
        items.append(ExtractedItem(kind="TTP", value=v.upper(), mitre_id=v.upper(), confidence=70))
    for v in _RE_ATLAS.findall(text):
        items.append(ExtractedItem(kind="ATLAS", value=v.upper(), mitre_id=v.upper(), confidence=70))

    return _dedupe(items)

