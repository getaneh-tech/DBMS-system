# Phase 6 — Platform Administration

## Implemented Functionality
- **`apps.platform`**:
  - `PlatformSetting`: Singleton global configuration (`platform_name`, `support_email`, `default_currency`, `default_country`, `default_tax_rate_percent`, registration toggles, `maintenance_mode`).
  - `PlatformDispute`: Escalated dispute queue (`open`, `under_review`, `resolved`, `dismissed`) with atomic resolution and audit logging.
  - `build_platform_analytics`: Live platform KPIs across users, businesses, marketplace GMV/orders, and governance alerts, plus CSV export.
- **API Endpoints (`/api/v1/platform/`):**
  - `GET /analytics/`, `GET /analytics/export/`
  - `GET|PATCH /settings/`
  - `GET|POST /disputes/`, `POST /disputes/<uuid>/resolve/`
- **PBAC Permissions (4 added; 60 total):**
  - `platform.settings.manage`, `platform.analytics.view`, `platform.disputes.view`, `platform.disputes.manage`.
- **Platform Admin Frontend (`:8080`):**
  - `/users` (`AdminUsersPage`), `/permissions` (`AdminPermissionsPage`), `/audit` (`AdminAuditLogsPage`), `/rules` (`AdminSettingsPage`), `/disputes` (`AdminDisputesPage`), `/reports` (`AdminReportsPage`).

## Scope & Security Audit Notes
- `rules/code guide.md` Section 26 maps Customer Experience to Phase 6 and Platform Administration to Phase 7, whereas this project milestone explicitly directed implementing **Platform Administration** in Phase 6 (`PlatformSetting`, `PlatformDispute`, `build_platform_analytics`, and Admin UI pages). Commissions, subscriptions, and marketplace payouts remain deferred.
- `POST /api/v1/platform/disputes/` enforces `require_permission("platform.disputes.manage")`, returning HTTP `401` for anonymous callers and HTTP `403` for customers, business owners, and employees.
