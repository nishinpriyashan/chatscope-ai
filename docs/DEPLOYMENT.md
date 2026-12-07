# ChatScope AI — Production Deployment Guide

## 1. Prerequisites
- Docker Engine 24+ and Docker Compose v2 (`docker compose version`)
- At least 2 GB RAM for backend Python analytics/NLP runtime

---

## 2. Production Environment Configuration

1. Copy `.env.example` to `.env`:
   - **Windows PowerShell**: `Copy-Item .env.example .env`
   - **Linux / macOS**: `cp .env.example .env`

2. Update the following critical values in `.env` before deploying:
   - `APP_ENV=production`
   - `DEBUG=false`
   - `REQUIRE_AUTH=true` (enforces JWT authentication on all private endpoints)
   - `SECRET_KEY` — generate a strong random secret:
     ```bash
     python -c "import secrets; print(secrets.token_urlsafe(48))"
     ```
   - `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` — use strong database credentials.
   - `CORS_ORIGINS` — restrict to your production domain(s), e.g. `["https://chatscope.example.com"]`.
   - **Optional External AI**: Keep `ENABLE_EXTERNAL_AI=false` unless you want users to opt into OpenAI (`OPENAI_API_KEY`) or Gemini (`GEMINI_API_KEY`) summaries.

---

## 3. Running with Docker Compose

Build and start PostgreSQL 16, FastAPI (with automatic `alembic upgrade head` on startup), and Nginx-served React frontend:

```bash
docker compose up -d --build
```

Verify service health:
```bash
docker compose ps
docker compose logs -f backend
```

Access the application:
- Frontend UI: `http://localhost:5173`
- Backend API (proxied via `/api` or direct): `http://localhost:8000/api/health`
- OpenAPI / Swagger Docs: `http://localhost:8000/docs`

---

## 4. Database Migrations & Backups

Run migrations manually inside the running backend container if needed:
```bash
docker compose exec backend alembic upgrade head
```

Backup PostgreSQL database:
```bash
docker compose exec postgres pg_dump -U chatscope chatscope_db > backup.sql
```

Restore PostgreSQL database:
```bash
Get-Content backup.sql | docker compose exec -T postgres psql -U chatscope chatscope_db
```

---

## 5. Production TLS & Reverse Proxy Notes
- Terminate HTTPS/TLS in front of the `frontend` Nginx container using Caddy, Traefik, Cloudflare, or an upstream load balancer.
- Keep `client_max_body_size 30M;` aligned with `MAX_UPLOAD_SIZE_MB=25` if you adjust upload size limits.
