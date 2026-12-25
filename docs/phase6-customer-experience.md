# Phase 6 — Customer Experience

## Scope & Alignment
Per `rules/code guide.md` Section 26 (*Phase 6: Customer Experience*), this phase delivers:
- **Order Tracking:** Reused Phase 4 `CustomerOrdersPage`, `CustomerOrderDetailPage`, `Shipment`, and `TrackingEvent`.
- **Favorites (`apps.engagement.Favorite`):** Save/remove/list favorite products with customer ownership and availability badges.
- **Verified Product Reviews (`apps.engagement.ProductReview`):** Eligible-purchase verification, duplicate review prevention (`uniq_review_user_product`), and `reviews.moderate` moderation.
- **Complaints (`apps.engagement.Complaint`):** Customer submission, seller response (`complaints.respond`), and platform mediation (`complaints.manage`).
- **Returns & Refunds (`apps.returns.ReturnRequest`, `Refund`):** Delivered-order validation, quantity bounds, seller approval/receipt (`returns.manage`), single-time inventory restoration (`inventory_restored` flag), 1:1 `Refund` record (`pending` -> `completed` | `rejected` via `refunds.manage`).
- **Notifications (`apps.notifications`):** Idempotent `dedupe_key` unique constraint (`uniq_notif_user_dedupe_key`) preventing duplicate notifications on retries, plus `POST /api/v1/notifications/read-all/`.

> Note: `docs/phase6-platform-administration.md` documents the early Phase 7 Platform Administration checkpoint, which remains preserved without modification.
