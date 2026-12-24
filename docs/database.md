# Database Schema — Phase 1 Foundation

All models use UUID primary keys and PostgreSQL constraints/indexes.

## Tables

### `accounts_user`
- Custom user model (`AUTH_USER_MODEL = "accounts.User"`).
- Case-insensitive unique index on `LOWER(email)`.
- Stores `account_status` (`pending_verification`, `active`, `suspended`, `deactivated`), `is_email_verified`, `phone_number`, `profile_image`, timestamps.
- Password hashed with Argon2.

### `auth_refresh_session`
- Stores `token_hash` (SHA-256 hex digest of refresh JWT — raw token is never persisted).
- Tracks `family_id`, `jti`, `replaced_by` (OneToOne self-FK), `rotated_at`, `revoked_at`, `revocation_reason`, `expires_at`.

### `auth_external_identity`
- Links local `User` to OAuth/OIDC provider (`google`) via `provider_subject`.
- Unique constraints on `(provider, provider_subject)` and `(user, provider)`.

### `auth_action_token`
- Hashed single-use tokens for `email_verification` and `password_reset` with `expires_at` and `used_at`.

### `tenants_tenant`
- Represents an independent business tenant (`id`, `name`, `slug`, `status`, timestamps).

### `tenants_membership`
- Connects `User` and `Tenant` with `status` (`active`, `invited`, `suspended`, `revoked`).
- Unique constraint on `(user, tenant)`.

### `permissions_permission`, `permissions_role`, `permissions_role_permission`
- Atomic `resource.action` permissions grouped into configurable roles.

### `permissions_user_role_assignment`, `permissions_direct_user_permission`
- Global (`tenant IS NULL`) or tenant-scoped (`tenant IS NOT NULL`) assignments.
- Conditional `UniqueConstraint`s enforce uniqueness cleanly in PostgreSQL for both NULL and non-NULL `tenant_id`.

### `audit_log`
- Append-only record capturing `actor`, `actor_email`, `tenant`, `action`, `resource_type`, `resource_id`, `outcome`, `ip_address`, `user_agent`, sanitized `metadata`, `created_at`.
- `save()` blocks updates and `delete()` raises `PermissionDenied`.
