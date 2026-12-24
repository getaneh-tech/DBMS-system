# Development Setup Guide

## Mandatory Application Ports

| Service | Local URL | Port |
|---|---|---:|
| Django Backend API | `http://localhost:8000` | `8000` |
| Platform Administration Frontend | `http://localhost:8080` | `8080` |
| Business Workspace Frontend | `http://localhost:8070` | `8070` |
| Public Marketplace Frontend | `http://localhost:8060` | `8060` |

## Prerequisites

- Docker & Docker Compose
- Node.js 20+ (optional for host-side frontend dev)
- Python 3.12+ (optional for host-side backend dev)

## Option A — Full Docker Compose Stack (Recommended)

```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
```

All three frontend containers communicate directly with the centralized backend API at `http://localhost:8000/api/v1/` with `credentials: "include"` and cached `X-CSRFToken` headers obtained from `GET /api/v1/auth/csrf/`.

PostgreSQL and Redis use `expose` inside Docker Compose so internal database/broker ports are not published on the host network.

## Option B — Running Each Frontend Independently on the Host

Start the backend (`http://localhost:8000`), then run any or all of the three frontend entry points in separate terminals:

```bash
cd frontend
npm install
cp .env.example .env

npm run dev:admin        # http://localhost:8080 (admin.html -> src/entries/admin.tsx)
npm run dev:business     # http://localhost:8070 (business.html -> src/entries/business.tsx)
npm run dev:marketplace  # http://localhost:8060 (marketplace.html -> src/entries/marketplace.tsx)
```

## Cross-Origin Cookie & CSRF Behavior

- In local development, `http://localhost:8080`, `http://localhost:8070`, `http://localhost:8060`, and `http://localhost:8000` are **cross-origin** (different ports) yet **same-site** (`http` + `localhost`).
- Therefore, `HttpOnly`, `SameSite=Lax` JWT cookies issued by `:8000` are automatically included on credentialed requests from all three frontend ports, provided `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` explicitly list all three origins and `CORS_ALLOW_CREDENTIALS = True`.
- `GET /api/v1/auth/csrf/` returns the CSRF token in JSON alongside setting the `csrftoken` cookie; the frontend caches that token in memory and attaches `X-CSRFToken` on every unsafe request (`POST`, `PUT`, `PATCH`, `DELETE`).
- **Production note:** Deploy all three apps and the API as subdomains of the same registrable domain (e.g., `admin.example.com`, `business.example.com`, `marketplace.example.com`, `api.example.com`) with HTTPS, `AUTH_COOKIE_SECURE=true`, `CSRF_COOKIE_SECURE=true`, and `SameSite=Lax`. If separate registrable domains are ever used, `SameSite=None; Secure=True` would be required.

## Nginx Multi-Port Configuration

`infrastructure/nginx/default.conf` defines three separate `server` blocks:
- `:8080` → `admin_frontend:8080` (+ `/api/` → `backend:8000`)
- `:8070` → `business_frontend:8070` (+ `/api/` → `backend:8000`)
- `:8060` → `marketplace_frontend:8060` (+ `/api/` → `backend:8000`)

Do not run the `nginx` container simultaneously with host-bound `admin_frontend`/`business_frontend`/`marketplace_frontend` ports (`8080`, `8070`, `8060`). Use it as a reverse-proxy/production template or override host port bindings when enabling `--profile proxy`.

## Running Tests & Verification

```bash
# Backend (inside Docker Compose)
docker compose exec backend pytest
docker compose exec backend python manage.py check
docker compose exec backend python manage.py migrate --check
docker compose exec backend ruff check config common apps tests
docker compose exec backend python manage.py spectacular --validate --fail-on-warn --file /tmp/schema.yml

# Frontend (host)
cd frontend
npm run typecheck
npm run lint
npm test
npm run build
```
