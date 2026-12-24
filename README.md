# Digital Business Management System (DBMS)

Multi-tenant, multi-vendor digital business ecosystem designed initially for Ethiopia, connecting three independently served frontend applications to a centralized Django REST Framework API.

> **Current Stage:** Phase 3 — Marketplace complete and verified (awaiting approval before Phase 4).
> Original project specifications are preserved untouched under `rules/code guide.md` and `features/feature.md`.

## Application Ports & URLs

| Service | URL | Port | Purpose |
|---|---|---:|---|
| Django Backend API | `http://localhost:8000/api/v1/` | `8000` | Centralized API, auth cookies, PBAC, tenant isolation |
| Platform Administration Frontend | `http://localhost:8080` | `8080` | Platform governance, users, businesses, roles, audit logs |
| Business Workspace Frontend | `http://localhost:8070` | `8070` | Private tenant-isolated workspace for business owners/staff |
| Public Marketplace Frontend | `http://localhost:8060` | `8060` | Public customer storefront and browsing interface |

PostgreSQL (`5432`) and Redis (`6379`) remain internal to the Docker network and are not exposed on the host.

## Technology Stack

- **Backend:** Python 3.12+, Django 5, Django REST Framework, PostgreSQL 16, Redis 7, Celery, Django Filter, PyJWT, Argon2, drf-spectacular, google-auth.
- **Frontend:** React 18, TypeScript (strict), Vite (3 independent entry points), Tailwind CSS (blue-and-white semantic tokens, light/dark mode), Redux Toolkit, RTK Query, React Hook Form, Zod, React Router, React Icons (`react-icons/lu`).
- **Infrastructure:** Docker, Docker Compose, Nginx (optional 3-port reverse proxy config), pytest, Vitest.

## Quick Start (All Services via Docker Compose)

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

docker compose up -d --build
```

Key URLs:
- Platform Administration: `http://localhost:8080`
- Business Workspace: `http://localhost:8070`
- Public Marketplace: `http://localhost:8060`
- Backend API: `http://localhost:8000/api/v1/`
- OpenAPI Swagger UI: `http://localhost:8000/api/v1/docs/`
- Health Check: `http://localhost:8000/api/v1/health/`

## Running Each Frontend Independently

```bash
cd frontend
npm install
npm run dev:admin        # Platform Administration on http://localhost:8080
npm run dev:business     # Business Workspace on http://localhost:8070
npm run dev:marketplace  # Public Marketplace on http://localhost:8060
```

Production builds output separately into `frontend/dist/admin`, `frontend/dist/business`, and `frontend/dist/marketplace`:

```bash
cd frontend
npm run build            # Type-checks and builds all three applications
```

## Documentation

- [System Architecture](docs/architecture.md)
- [Phase 2 — Business Management](docs/phase2-business-management.md)
- [Phase 3 — Marketplace](docs/phase3-marketplace.md)
- [Database Schema](docs/database.md)
- [Authentication & Cookies](docs/authentication.md)
- [Permission-Based Access Control (PBAC)](docs/permissions.md)
- [Multi-Tenancy & Isolation](docs/multi-tenancy.md)
- [Development Setup](docs/development-setup.md)
- [Backend README](backend/README.md)
- [Frontend README](frontend/README.md)
