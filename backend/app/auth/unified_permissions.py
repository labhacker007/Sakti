ROLE_API_PERMISSIONS = {
    "ADMIN": ["*"],
    "EXECUTIVE": [
        "read:dashboard",
        "read:reports",
        "read:connectors",
    ],
    "MANAGER": [
        "read:dashboard",
        "read:articles",
        "read:feed",
        "read:reports",
        "create:reports",
        "read:audit",
        "comment:articles",
        "read:connectors",
    ],
    "TI": [
        "read:dashboard",
        "read:articles",
        "triage:articles",
        "analyze:articles",
        "read:feed",
        "read:intelligence",
        "extract:intelligence",
        "read:hunts",
        "create:hunts",
        "read:reports",
        "create:reports",
        "share:reports",
        "read:sources",
        "manage:sources",
        "read:watchlist",
        "manage:watchlist",
        "comment:articles",
        "read:connectors",
    ],
    "TH": [
        "read:dashboard",
        "read:articles",
        "read:feed",
        "read:intelligence",
        "read:hunts",
        "create:hunts",
        "execute:hunts",
        "manage:hunts",
        "read:sources",
        "extract:intelligence",
        "comment:articles",
        "read:connectors",
    ],
    "IR": [
        "read:dashboard",
        "read:articles",
        "triage:articles",
        "read:feed",
        "read:intelligence",
        "read:hunts",
        "execute:hunts",
        "read:reports",
        "share:reports",
        "extract:intelligence",
        "comment:articles",
        "read:connectors",
    ],
    "VIEWER": [
        "read:feed",
        "read:articles",
    ],
}

PAGES = {
    "dashboard": {"name": "Operations Dashboard", "path": "/dashboard"},
    "news": {"name": "News & Feeds", "path": "/news"},
    "articles": {"name": "Article Queue", "path": "/articles"},
    "intelligence": {"name": "Intelligence", "path": "/intelligence"},
    "hunts": {"name": "Threat Hunts", "path": "/hunts"},
    "reports": {"name": "Reports", "path": "/reports"},
    "sources": {"name": "Sources", "path": "/sources"},
    "watchlist": {"name": "Watchlist", "path": "/watchlist"},
    "audit": {"name": "Audit Logs", "path": "/audit"},
    "admin": {"name": "Admin", "path": "/admin"},
    "login": {"name": "Login", "path": "/login"},
}

ROLE_PAGES = {
    "ADMIN": [k for k in PAGES.keys() if k != "login"],
    "EXECUTIVE": ["dashboard", "reports"],
    "MANAGER": ["dashboard", "news", "articles", "reports", "audit"],
    "TI": ["dashboard", "news", "articles", "intelligence", "hunts", "reports", "sources", "watchlist"],
    "TH": ["dashboard", "news", "articles", "intelligence", "hunts", "sources"],
    "IR": ["dashboard", "news", "articles", "intelligence", "hunts", "reports"],
    "VIEWER": ["news", "articles"],
}

ROLE_PAGE_ACCESS = {
    "ADMIN": ["*"] ,
    "EXECUTIVE": ["/dashboard", "/reports"],
    "MANAGER": ["/dashboard", "/feed", "/articles", "/reports", "/audit"],
    "TI": ["/dashboard", "/feed", "/articles", "/intelligence", "/hunts", "/reports", "/sources", "/watchlist"],
    "TH": ["/dashboard", "/feed", "/articles", "/intelligence", "/hunts", "/sources"],
    "IR": ["/dashboard", "/feed", "/articles", "/intelligence", "/hunts", "/reports"],
    "VIEWER": ["/feed"],
}

def get_role_pages(role: str) -> list[str]:
    return ROLE_PAGES.get(role, [])


def has_api_permission(role: str, permission: str) -> bool:
    perms = ROLE_API_PERMISSIONS.get(role, [])
    if "read:*" in perms or "write:*" in perms or "manage:*" in perms:
        # handled below by wildcard checks too; keep for compatibility
        pass
    if "*" in perms:
        return True
    if permission in perms:
        return True
    category = permission.split(":")[0]
    if f"{category}:*" in perms:
        return True
    return False
