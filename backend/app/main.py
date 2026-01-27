from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import settings
from .core.database import Base, SessionLocal, engine
from .core.logging import configure_logging
from .core.schema import ensure_schema
from .auth.router import router as auth_router
from .users.router import router as users_router
from .articles.router import router as articles_router
from .hunts.router import router as hunts_router
from .reports.router import router as reports_router
from .sources.router import router as sources_router
from .watchlist.router import router as watchlist_router
from .connectors.router import router as connectors_router
from .admin.router import router as admin_router
from .audit.router import router as audit_router
from .analytics.router import router as analytics_router
from .chatbot.router import router as chatbot_router
from .knowledge.router import router as knowledge_router
from .models import FeedSource


configure_logging()

app = FastAPI(title="Sakti", version="0.1.0")

origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    ensure_schema(engine)
    try:
        from .sources.seed import seed_recommended_sources

        db = SessionLocal()
        try:
            # Always attempt to seed; duplicates are skipped.
            seed_recommended_sources(db)
        finally:
            db.close()
    except Exception:
        # Seeding is best-effort; do not block startup.
        pass


app.include_router(auth_router)
app.include_router(users_router)
app.include_router(articles_router)
app.include_router(hunts_router)
app.include_router(reports_router)
app.include_router(sources_router)
app.include_router(watchlist_router)
app.include_router(connectors_router)
app.include_router(admin_router)
app.include_router(audit_router)
app.include_router(analytics_router)
app.include_router(chatbot_router)
app.include_router(knowledge_router)
