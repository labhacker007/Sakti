from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RecommendedSource:
    name: str
    description: str
    url: str
    feed_type: str
    high_fidelity: bool = False
    is_active: bool = True
    auto_fetch_enabled: bool = True


RECOMMENDED_SOURCES: list[RecommendedSource] = [
    RecommendedSource(
        name="Abuse.ch (feeds)",
        description="Abuse.ch (malware/URL/SSL intel). Specific sub-feeds vary; use as a portal reference.",
        url="https://abuse.ch/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="AlienVault OTX",
        description="Open Threat Exchange portal (API driven).",
        url="https://otx.alienvault.com/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="Emerging Threats (ET Open)",
        description="ET Open rules index (non-RSS).",
        url="https://rules.emergingthreats.net/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="Dan.me.uk",
        description="IP/Domain info & blacklists (non-RSS).",
        url="https://dan.me.uk/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="CINS Score",
        description="IP reputation list (non-RSS).",
        url="https://cinsscore.com/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="Blocklist.de",
        description="Attack/abuse lists (non-RSS).",
        url="https://www.blocklist.de/en/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="threatfeeds.io",
        description="Free threat feeds directory (non-RSS).",
        url="https://threatfeeds.io/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="MISP Project",
        description="MISP project homepage (non-RSS).",
        url="https://www.misp-project.org/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="Cisco Talos",
        description="Cisco Talos intelligence portal.",
        url="https://talosintelligence.com/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="GitHub Security Advisories",
        description="GitHub advisories listing (API driven; non-RSS).",
        url="https://github.com/advisories",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="NVD (NIST)",
        description="National Vulnerability Database portal (API driven).",
        url="https://nvd.nist.gov/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="CISA ICS Advisories",
        description="CISA ICS advisories page (may block bots).",
        url="https://www.cisa.gov/uscert/ics/advisories",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="SOCRadar Free & Open TI Feed List",
        description="Directory of free/open TI feeds (non-RSS).",
        url="https://socradar.io/blog/the-ultimate-list-of-free-and-open-source-threat-intelligence-feeds/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="Bert-JanP Open Source TI Feeds (GitHub)",
        description="Curated list of open source TI feeds (non-RSS).",
        url="https://github.com/Bert-JanP/Open-Source-Threat-Intel-Feeds",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="FeedSpot Cybersecurity RSS Directory",
        description="Directory of cybersecurity RSS feeds (non-RSS).",
        url="https://rss.feedspot.com/cyber_security_rss_feeds/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="US-CERT Alerts",
        description="US-CERT alerts page (may block bots).",
        url="https://www.cisa.gov/uscert/ncas/alerts",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="The Hacker News (RSS)",
        description="Cybersecurity news RSS.",
        url="https://feeds.feedburner.com/TheHackersNews",
        feed_type="rss",
        high_fidelity=True,
    ),
    RecommendedSource(
        name="Dark Reading",
        description="Security news (homepage). Some environments may block automated fetch; enable manually if needed.",
        url="https://www.darkreading.com/",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
    RecommendedSource(
        name="SANS ISC StormCast (RSS)",
        description="SANS Internet Storm Center daily podcast feed.",
        url="https://isc.sans.edu/dailypodcast.xml",
        feed_type="rss",
    ),
    RecommendedSource(
        name="MSRC Security Update Guide (RSS)",
        description="Microsoft Security Response Center Update Guide RSS.",
        url="https://api.msrc.microsoft.com/update-guide/rss",
        feed_type="rss",
        high_fidelity=True,
    ),
    RecommendedSource(
        name="CISA Advisories (CISA)",
        description="CISA advisories portal (may block bots).",
        url="https://www.cisa.gov/news-events/cybersecurity-advisories",
        feed_type="url",
        is_active=False,
        auto_fetch_enabled=False,
    ),
]
