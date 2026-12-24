# Permission-Based Access Control (PBAC)

## Core Principle

Roles are **only** named collections of permissions. Business logic, views, and UI components check permission codes formatted as `resource.action`, never hardcoded role names.

## Models

- `Permission`: atomic capability (`users.view`, `tenants.manage`, `permissions.assign`, etc.).
- `Role`: named collection of permissions (`platform`, `tenant`, or `customer` scope).
- `RolePermission`: links `Role` ↔ `Permission`.
- `UserRoleAssignment`: assigns a `Role` to a `User` globally (`tenant=NULL`) or within a specific `Tenant`.
- `DirectUserPermission`: direct `allow` or `deny` override. Explicit `deny` always wins.

## Evaluation Rules

1. Anonymous, inactive, or suspended users always evaluate to an empty permission set.
2. Tenant-scoped checks require an active `BusinessMembership` for that tenant.
3. Effective permissions = `(Union of active role permissions ∪ Direct ALLOW) − Direct DENY`.
4. Privilege escalation protection: actors without platform-wide `roles.manage` cannot grant roles or permissions they do not personally hold.

## Seeding Baseline Data

```bash
python manage.py seed_pbac
```

The command is idempotent and seeds baseline Phase 1 permissions and system role groups.
