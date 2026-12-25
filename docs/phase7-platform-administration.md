# Phase 7 — Platform Administration (Final Phase)

## Scope
Completes `rules/code guide.md` Section 26 (*Phase 7: Platform Administration*) on top of the earlier `apps.platform` checkpoint (`docs/phase6-platform-administration.md`):
1. **Platform Analytics (`GET /api/v1/platform/analytics/`, `/export/`):** Date-range filtering (`start_date`, `end_date`), clear distinction between `recorded_order_totals`, `paid_gmv`, `succeeded_payments_total`, `pending_payments_total`, `refunded_amount_total`, and `commission_earned_total`, plus CSV export.
2. **Commission Management (`CommissionRule`, `CommissionRecord`):** Default or category-specific Decimal commission rules, historical rate snapshots on paid `SellerOrder`s, automatic reversal on order cancellation or completed refund, and admin settlement (`POST /api/v1/platform/commissions/records/<id>/settle/`).
3. **Subscription Management (`SubscriptionPlan`, `BusinessSubscription`):** SaaS plan definitions with product/branch/employee entitlements, tenant assignment (`POST /api/v1/platform/subscriptions/assign/`), and Business Workspace read-only view (`GET /api/v1/platform/subscriptions/my/`).
4. **Dispute Management, Audit Logs & Platform Settings:** Preserved and integrated from `apps.platform` and `apps.audit`.

## PBAC Permissions Added (73 total)
- `platform.commissions.view`, `platform.commissions.manage`
- `platform.subscriptions.view`, `platform.subscriptions.manage`
