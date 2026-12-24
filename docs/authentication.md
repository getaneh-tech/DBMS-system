# Authentication & Cookie Security

## Token & Cookie Architecture

- **Access Token:** JWT (HS256), 15-minute expiration, `HttpOnly` cookie (`dbms_access`).
- **Refresh Token:** JWT (HS256), 30-day expiration, `HttpOnly` cookie (`dbms_refresh`), represented in PostgreSQL by its SHA-256 hash (`auth_refresh_session`).
- Tokens are **never** returned in JSON bodies and **never** stored in `localStorage`, `sessionStorage`, or Redux state.
- Production enforces `Secure=True` and `HttpOnly=True` with `SameSite=Lax`.

## Concurrency-Safe Automatic Rotation

1. On each authenticated request, `CookieJWTAuthentication` validates `dbms_access`.
2. If valid, it authenticates the user and verifies account status (`can_authenticate()`).
3. If expired and `dbms_refresh` is present, `rotate_refresh_token()` acquires a row lock (`SELECT ... FOR UPDATE`):
   - **Unrotated valid token:** creates a new `RefreshSession` in the same `family_id`, sets `rotated_at` and `replaced_by`, and queues fresh `dbms_access` + `dbms_refresh` cookies via `AuthCookieMiddleware`.
   - **Already rotated within `JWT_REFRESH_GRACE_SECONDS` (default 15s):** issues a fresh access cookie without re-rotating, allowing legitimate parallel requests to succeed without breaking the user's session.
   - **Reused outside grace window or after revocation:** revokes the entire `family_id`, clears auth cookies, logs `auth.refresh_reuse_detected`, and returns `401`.

## CSRF Protection

Because authentication uses cookies, every unsafe method (`POST`, `PUT`, `PATCH`, `DELETE`) requires a valid `X-CSRFToken` header matching the `csrftoken` cookie:
- Call `GET /api/v1/auth/csrf/` to obtain the cookie.
- Both `CookieJWTAuthentication` (for authenticated requests) and `@method_decorator(csrf_protect, name="dispatch")` on public auth endpoints (because DRF `APIView` defaults to `csrf_exempt`) enforce CSRF.
- Public auth views inherit from `PublicAuthAPIView` (`authentication_classes = []` with `get_authenticate_header()` returning `'Cookie realm="api"'`), so stale/corrupted cookies never block login/register/verify or trigger refresh rotation right before logout while keeping HTTP `401` responses for `AuthenticationFailed`.

## Frontend Auth Pages & Open-Redirect Protection

- `/login` — Email/password sign-in, link to `/forgot-password`, and Google Sign-In button (`GoogleSignInButton`).
- `/register` — Account creation with Zod validation and Google Sign-In option.
- `/forgot-password` — Requests a password-reset email via `POST /api/v1/auth/password/reset/`.
- `/reset-password?token=...` — Validates strong password rules and submits `POST /api/v1/auth/password/reset/confirm/`.
- `/verify-email?token=...` — Automatically verifies the email token via `POST /api/v1/auth/email/verify/`.
- Post-login redirects pass through `getSafeRedirectPath()` to block open-redirect payloads (`//`, `\`, control chars, external URLs).

## Google OAuth 2.0 / OpenID Connect Configuration

1. Create an OAuth 2.0 **Web application** Client ID in Google Cloud Console.
2. Add your frontend origins (e.g., `http://localhost:5173` and `http://localhost:8080`) to **Authorized JavaScript origins**.
3. Set `GOOGLE_OAUTH_CLIENT_ID` in `backend/.env` (or root `.env`) and matching `VITE_GOOGLE_CLIENT_ID` in `frontend/.env`.
4. The frontend `GoogleSignInButton` loads Google Identity Services (`https://accounts.google.com/gsi/client`) only when `VITE_GOOGLE_CLIENT_ID` is configured (otherwise it displays a clear unconfigured notice).
5. The backend verifies signature, issuer, audience, expiration, and `email_verified` via `google-auth`, securely links/creates the account without duplicates, and issues DBMS HttpOnly cookies.

> **Note:** Automated tests verify Google identity validation using mocked `verify_oauth2_token` calls. Live Google Sign-In verification requires real OAuth credentials.
