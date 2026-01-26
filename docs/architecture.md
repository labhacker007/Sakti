# Sakti Architecture

This repository follows the Orion/Sakti specification:

- `backend/app` contains the FastAPI modules for ingestion, extraction, hunts, reports, and admin features.
- `frontend/src` contains the React UI with Ant Design and Zustand stores.
- `infra` contains Dockerfiles for dev and containerized deployment.

## Next Implementation Milestones

1. Implement auth (JWT + optional SAML), password hashing, and RBAC middleware.
2. Build ingestion pipeline (feed parsing, normalization, dedupe, watchlist matching).
3. Add GenAI provider abstraction + RAG pipeline for summarization and hunt generation.
4. Wire SIEM/XDR connectors and hunt execution.
5. Add report generation and audit logging.
