# Sakti API Notes (Current Behavior)

These notes capture the **current** Sakti API behavior so the UI specs can stay aligned while we continue to add features.

## Articles (Triage / News)

Endpoint: `GET /articles/triage`

Query params (current):
- `limit` (int, default 50)
- `offset` (int, default 0)
- `source_id` (int, optional)
- `status` (string, optional) - e.g. `NEW`, `IN_ANALYSIS`, `NEED_TO_HUNT`, `HUNT_GENERATED`, `REVIEWED`, `ARCHIVED`
- `unread_only` (bool, optional) - uses `Article.is_read == false`
- `high_priority_only` (bool, optional)
- `sla_breached` (bool, optional)
- `search` (string, optional) - title + normalized content
- `time_range` (string, optional) - `24h|7d|30d|90d|all` (filters by `published_at`, falls back to `created_at`)

Unread semantics (current):
- **Unread is not derived from status**.
- An article is unread when `Article.is_read == false`.
- This is currently a global per-article flag (not per-user). If you need per-user read tracking later, we'll introduce a junction table.

## Intelligence

Endpoint: `GET /articles/intelligence/list`

Supports `article_id` (optional) to fetch intelligence for a single article.

