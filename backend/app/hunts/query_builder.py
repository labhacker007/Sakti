from __future__ import annotations

from collections import defaultdict

from ..models import ExtractedIntelligence, ExtractedIntelligenceType


def _group_iocs(intel: list[ExtractedIntelligence]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = defaultdict(list)
    for item in intel:
        if item.intelligence_type != ExtractedIntelligenceType.IOC:
            continue
        ioc_type = None
        if isinstance(item.meta, dict):
            ioc_type = item.meta.get("ioc_type")
        key = str(ioc_type or "unknown")
        groups[key].append(item.value)
    return groups


def build_query(platform: str, intel: list[ExtractedIntelligence]) -> str:
    """Very small, deterministic query builder (no GenAI yet)."""
    platform = (platform or "").strip().lower()
    iocs = _group_iocs(intel)

    # Defender / Sentinel KQL
    if platform in {"defender", "sentinel", "kql"}:
        lines = ["// Sakti generated hunt (KQL)", "DeviceNetworkEvents"]
        clauses: list[str] = []
        if iocs.get("ipv4"):
            clauses.append("RemoteIP in~ (" + ", ".join(f"'{v}'" for v in sorted(set(iocs["ipv4"]))) + ")")
        if iocs.get("domain"):
            clauses.append("RemoteUrl has_any (" + ", ".join(f"'{v}'" for v in sorted(set(iocs["domain"]))) + ")")
        if iocs.get("url"):
            clauses.append("RemoteUrl has_any (" + ", ".join(f"'{v}'" for v in sorted(set(iocs["url"]))) + ")")
        if iocs.get("hash_sha256"):
            # Hash hunting typically uses process/file tables; keep simple.
            lines = ["// Sakti generated hunt (KQL)", "DeviceFileEvents"]
            clauses.append("SHA256 in~ (" + ", ".join(f"'{v}'" for v in sorted(set(iocs["hash_sha256"]))) + ")")

        if clauses:
            lines.append("| where " + " or ".join(clauses))
        else:
            lines.append("| where Timestamp > ago(7d)")
        lines.append("| take 200")
        return "\n".join(lines)

    # Splunk SPL
    if platform in {"splunk", "spl"}:
        terms: list[str] = []
        for t in ("ipv4", "domain", "url", "hash_sha256", "hash_sha1", "hash_md5"):
            for v in sorted(set(iocs.get(t, []))):
                terms.append(f"\"{v}\"")
        query = "search " + (" OR ".join(terms) if terms else "*") + " | head 200"
        return query

    # XSIAM XQL (placeholder)
    if platform in {"xsiam", "xql"}:
        return "dataset = xdr_data\n| filter time > now() - 7d\n| limit 200"

    # Wiz WQL (placeholder)
    if platform in {"wiz", "wql"}:
        return "# Wiz query placeholder (configure connector)\n"

    return "// Unsupported platform"

