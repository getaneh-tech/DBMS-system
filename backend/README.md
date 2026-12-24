# DBMS Backend

Modular Django 5 + Django REST Framework API following `Views → Services → Models`.

## Apps

- `apps.accounts` — Custom email-based `User` model, Argon2 password hashing, profile management, activation/suspension.
- `apps.authentication` — HttpOnly cookie JWT (15m access, 30d rotating refresh), concurrency-safe grace window, reuse detection, CSRF enforcement, email verification, password reset, Google OAuth/OIDC verification.
- `apps.tenants` — `Tenant` and `BusinessMembership` models, server-side tenant context resolution, strict isolation helpers.
- `apps.permissions` — PBAC (`Permission`, `Role`, `RolePermission`, `UserRoleAssignment`, `DirectUserPermission`), `seed_pbac` command, DRF permission classes.
- `apps.audit` — Immutable append-only `AuditLog` with automatic redaction of sensitive keys.

## Local Setup

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements/dev.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_pbac
python manage.py runserver
```

## Running Tests, Linting & OpenAPI Validation

```bash
python manage.py check
python manage.py migrate --check
pytest
ruff check config common apps tests
python manage.py spectacular --validate --fail-on-warn --file /tmp/dbms_schema.yml && rm -f /tmp/dbms_schema.yml
```
