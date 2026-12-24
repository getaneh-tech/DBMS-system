# System Architecture — Phase 1 Foundation

## Overview

DBMS uses a modular multi-tenant monolith backend (Django + DRF + PostgreSQL + Redis + Celery) paired with a React + TypeScript + Vite SPA.

```
Platform Admin (:8080) ─┐
Business Workspace (:8070) ─┼─ credentials: "include" + X-CSRFToken + X-Tenant-ID ─▶ Django + DRF (:8000/api/v1/)
Public Marketplace (:8060) ─┘                                                         ├── AuthCookieMiddleware
                                                                                      ├── CookieJWTAuthentication
                                                                                      ├── PBAC & Tenant Context Layer
                                                                                      ├── Service Layer
                                                                                      └── PostgreSQL 16 / Redis 7 (internal)
```

## Key Architectural Decisions

1. **Three independent frontend entry points:** Shared UI primitives, Redux store, RTK Query API clients, auth pages, and design tokens live once in `frontend/src/`, while three separate entry points (`admin.html`, `business.html`, `marketplace.html`) build and run independently on ports `8080`, `8070`, and `8060` with distinct visual shells aligned to the three UI references (`AdminLayout` solid royal blue sidebar, `BusinessLayout` clean white grouped sidebar, `CustomerLayout` marketplace header + categories + hero).
2. **Single icon package (`react-icons`):** `rules/code guide.md` and project instructions mandate `react-icons` exclusively, while `features/feature.md` mentions Lucide icons visually. We import from `react-icons/lu` (Lucide icon set bundled inside `react-icons`), satisfying both requirements without adding competing libraries.
3. **Standard API envelope:** All JSON responses return `{ "success": true|false, "message": "...", "data"|"errors": ... }`.
4. **Centralized backend token renewal:** Rather than authenticating inside Django middleware directly, `CookieJWTAuthentication` performs atomic refresh rotation when an access cookie expires and queues new cookies on the request object; `AuthCookieMiddleware` writes them cleanly onto the response.
5. **Ethiopia localization defaults:** `Africa/Addis_Ababa`, country `ET`, currency `ETB`.
