from __future__ import annotations

import re

from .ioc_extract import normalize_text


def _sentences(text: str) -> list[str]:
    # Very lightweight sentence splitter.
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def generate_exec_summary(text_or_html: str) -> str:
    text = normalize_text(text_or_html)
    sents = _sentences(text)
    if not sents:
        return "No content available."
    # 2 short paragraphs max.
    first = " ".join(sents[:2])
    second = " ".join(sents[2:5])
    out = first
    if second:
        out += "\n\n" + second
    return out


def generate_tech_summary(text_or_html: str) -> str:
    text = normalize_text(text_or_html)
    sents = _sentences(text)
    if not sents:
        return "No content available."
    # Tech summary: quick bullets from early content.
    bullets = sents[:6]
    lines = ["## Technical Summary", ""]
    for b in bullets:
        lines.append(f"- {b}")
    return "\n".join(lines)

