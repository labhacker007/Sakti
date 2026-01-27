# Sakti

AI-powered Threat Intelligence Command Center.

## Quickstart (Docker)

```bash
docker-compose up --build -d
```

- Backend: http://localhost:8000
- Frontend: http://localhost:3000

Default admin (dev):
- Email: admin@sakti.local
- Password: admin123admin123

## Local Development

### Backend

```bash
cd backend
python -m venv .venv
. .venv/Scripts/Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH="${PWD}\app"
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Helper Scripts

```powershell
./scripts/dev.ps1 -Build
./scripts/stop.ps1
```

## Feed Ingestion (News & Feeds)

1. Open http://localhost:3000/news
2. Click **Add Source** and paste an RSS/Atom URL
3. Click **Ingest All** (or **Sync** per source)

## Environment Files

- `backend/.env.example`
- `frontend/.env.example`

## Notes

- Sources + watchlist ingestion are functional (articles are created and prioritized on keyword match).
- JWT auth + refresh tokens + RBAC guards are functional (login required for most APIs/pages).
