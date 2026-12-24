# Multi-Tenancy & Data Isolation

## Strategy

Phase 1 uses a **shared PostgreSQL database** with explicit `tenant` foreign keys and strict server-side authorization. This allows future migration to schema-per-tenant or database-per-tenant if required without restructuring application modules.

## Enforcement Layers

1. **Database Constraints:** Unique constraints prevent duplicate `(user, tenant)` memberships and scope role/permission assignments per tenant.
2. **Server-Derived Tenant Context:** `apps.tenants.context.resolve_tenant_context()` parses `X-Tenant-ID` only as a candidate and verifies active `BusinessMembership` (and active `Tenant.status`) on every request.
3. **Query Scoping:** `scope_queryset_to_tenant(queryset, tenant)` restricts database reads to the verified tenant.
4. **DRF Permissions:** `require_permission(..., tenant_scoped=True)` and `IsTenantMember` enforce tenant membership and object-level `tenant_id` checks.
5. **Frontend Isolation:** Tenant switcher updates `X-Tenant-ID` for UX, but backend verification is always authoritative.

Platform administration permissions (`tenant=NULL`) remain strictly separated from tenant-level memberships.
