# Phase 2 — Business Management

Phase 2 builds on the Phase 1 foundation (custom user, HttpOnly cookie JWT, PBAC, multi-tenancy, immutable audit logging) without modifying earlier specifications or starting Phase 3 (product catalogue / marketplace shopping).

## Implemented Modules

### 1. `apps.businesses`
- **Business Categories (`BusinessCategory`):** Platform-managed business classification categories (`GET /api/v1/businesses/categories/` public read, `POST`/`PATCH` restricted to `business_categories.manage`). Seeded idempotently with 10 baseline categories via `seed_pbac`.
- **Business Registration & Profile (`BusinessProfile`):**
  - `POST /api/v1/businesses/register/` atomically creates a `Tenant`, owner `BusinessMembership`, `business-owner` `UserRoleAssignment`, `BusinessProfile` (`draft` or `submitted`), default primary `Branch` (`MAIN`), immutable `BusinessVerificationHistory`, and audit log entry.
  - `GET|PATCH /api/v1/businesses/current/` operates strictly on the verified `X-Tenant-ID` context. Clients cannot self-approve or modify `verification_status`.
  - `POST /api/v1/businesses/current/submit/` transitions `draft` or `more_info_required` → `submitted`.
- **Private Verification Documents (`BusinessVerificationDocument`):**
  - Stored outside public `MEDIA_ROOT` under `PRIVATE_MEDIA_ROOT` (`backend/private_media/`).
  - Validated for extension (`.pdf`, `.jpg`, `.jpeg`, `.png`, `.webp`), MIME type, and max size (`5 MB`).
  - Downloaded strictly via `GET /api/v1/businesses/documents/<uuid>/download/` (authorized tenant member with `business.profile.view` or platform reviewer with `businesses.review`), never via an unauthenticated media URL.
- **Verification Workflow & Immutable History (`BusinessVerificationHistory`):**
  - Statuses: `draft`, `submitted`, `under_review`, `more_info_required`, `approved`, `rejected`, `suspended`.
  - Validated state machine prevents skipping states; `rejected`, `more_info_required`, and `suspended` require decision notes.
  - Suspending a business synchronizes `Tenant.status = suspended` immediately, cutting off tenant API access. Reactivating restores `Tenant.status = active`.
  - `BusinessVerificationHistory` blocks updates and deletes at the model level.
  - `BusinessProfile.is_marketplace_eligible` returns `True` only when `verification_status == approved` and `tenant.status == active`.
- **Branches (`Branch`):**
  - `GET|POST /api/v1/businesses/branches/` and `GET|PATCH /api/v1/businesses/branches/<uuid>/`.
  - Database constraints enforce unique `(tenant, code)` and at most one `is_primary=True` branch per tenant.
  - Cannot deactivate or unset the primary branch without promoting another branch first.

### 2. `apps.employees`
- **Employee Invitations (`BusinessInvitation`):**
  - Hashed single-use token (`SHA-256`, 7-day default TTL via `INVITATION_TOKEN_TTL_DAYS`), emailed with link to `${BUSINESS_FRONTEND_URL}/accept-invitation?token=...`.
  - Rejects platform-scoped roles (`role.scope != tenant`), privilege escalation (roles with permissions the inviter lacks), and cross-tenant branches.
  - `POST /api/v1/employees/invitations/accept/` enforces matching authenticated user email, single-use semantics, expiration check, and atomically creates/activates `BusinessMembership`, `EmployeeProfile`, branch link, and tenant `UserRoleAssignment`.
- **Employee Directory & Lifecycle (`EmployeeProfile`):**
  - `GET /api/v1/employees/`, `GET|PATCH /api/v1/employees/<uuid>/`, `POST /api/v1/employees/<uuid>/status/`.
  - Unique `(tenant, employee_code)` constraint (when non-empty).
  - Suspending/revoking an employee disables their active `UserRoleAssignment` rows in that tenant immediately; self-suspension is blocked.
- **Assignable Roles:** `GET /api/v1/employees/roles/` returns only `scope=tenant` roles.

## Phase 2 PBAC Permissions

- **Platform scope:** `businesses.review`, `businesses.approve`, `businesses.suspend`, `business_categories.manage`
- **Tenant scope:** `business.profile.view`, `business.profile.update`, `branches.view`, `branches.manage`, `employees.invite`, `employees.update`, `employees.suspend`
- **Added role:** `Business Manager` (`business-manager`, tenant scope)

Total seeded by `python manage.py seed_pbac`: **25 permissions, 6 roles, 10 business categories**.

## Frontend Screens (Mandatory Ports Unchanged)

- **Business Workspace (`http://localhost:8070`):**
  - `/register-business` — Business registration form (save as draft or submit for review).
  - `/accept-invitation?token=...` — Invitation acceptance flow.
  - `/settings` — Business profile editor, private verification document upload/download, status badge, submission action, and immutable history timeline.
  - `/branches` — Branch creation, primary branch promotion, and activation/deactivation.
  - `/team` — Employee directory, role/branch invitations, revoke invite, suspend/reactivate staff.
- **Platform Administration (`http://localhost:8080`):**
  - `/businesses` & `/approvals` — Verification queue with search/status filter, document review/download, decision notes, approve/request-info/reject/suspend/reactivate actions, and status history.
  - `/categories` — Business category creation and enable/disable management.
- **Public Marketplace (`http://localhost:8060`):**
  - Keeps Phase 1 storefront shell (no Phase 3 catalogue yet) with a **Sell on DBMS** link pointing to `http://localhost:8070/register-business`.

## Environment Variables Added

- `PRIVATE_MEDIA_ROOT` (backend, default `backend/private_media`)
- `INVITATION_TOKEN_TTL_DAYS` (backend, default `7`)
