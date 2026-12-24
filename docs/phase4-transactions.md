# Phase 4 — Transactions and Order Management

## Overview
Phase 4 implements the multi-vendor checkout, order lifecycle, provider-independent payment architecture, transactional inventory synchronization, and delivery/shipment tracking across the three DBMS applications while preserving Phase 1–3 functionality and strict Phase 5+ boundaries.

## Backend Modules & Models
1. **`apps.inventory`**
   - `StockBalance`: Authoritative per-product (and optional branch) `quantity_on_hand`, `reserved_quantity`, `low_stock_threshold`, and computed `available_quantity`.
   - `StockMovement`: Immutable stock ledger (`restock`, `sale`, `adjustment`, `reservation`, `release`, `cancellation_restore`).
   - `StockReservation`: Transactional order reservations locked via `select_for_update()` during checkout to prevent overselling.
2. **`apps.orders`**
   - `Order`: Parent marketplace checkout order (`pending_payment`, `paid`, `processing`, `completed`, `cancelled`) with `(customer, idempotency_key)` uniqueness.
   - `SellerOrder`: Tenant-scoped vendor sub-order (`pending_payment`, `confirmed`, `processing`, `ready_for_dispatch`, `shipped`, `delivered`, `cancelled`, `rejected`).
   - `OrderItem`: Immutable historical snapshot of `product_name`, `product_sku`, `unit_price`, `quantity`, and `line_subtotal`.
   - `OrderStatusHistory`: Append-only transition audit trail.
3. **`apps.payments`**
   - `Payment`: Provider-independent payment intent (`cash_on_delivery`, `bank_transfer`, `provider_sandbox`) with `idempotency_key` and zero card/CVV storage.
   - `PaymentWebhookEvent`: Idempotent webhook audit log (`event_id` unique) with HMAC-SHA256 signature verification (`X-Payment-Signature`).
4. **`apps.deliveries`**
   - `DeliveryOption`: Tenant-configured pickup or seller-delivery methods with fees and ETA windows.
   - `Shipment` & `TrackingEvent`: 1:1 with `SellerOrder` for carrier/driver assignment and customer-visible tracking updates.
5. **`apps.notifications`**
   - `Notification`: In-app + fault-tolerant Celery email dispatch triggered via `transaction.on_commit(...)`.

## API Endpoints (`/api/v1/`)
- **Orders:** `POST /orders/checkout/`, `GET /orders/my/`, `GET /orders/my/<uuid>/`, `POST /orders/my/vendor-orders/<uuid>/cancel/`, `GET /orders/business/`, `GET /orders/business/<uuid>/`, `POST /orders/business/<uuid>/transition/`, `GET /orders/platform/`
- **Inventory:** `GET /inventory/balances/`, `POST /inventory/adjust/`, `GET /inventory/movements/`
- **Payments:** `POST /payments/initiate/`, `GET /payments/my/`, `POST /payments/webhook/<provider>/`, `GET /payments/platform/`, `POST /payments/platform/<uuid>/confirm/`
- **Deliveries:** `GET /deliveries/options/`, `GET|POST /deliveries/business/options/`, `PATCH /deliveries/business/options/<uuid>/`, `POST /deliveries/business/shipments/<uuid>/assign/`
- **Notifications:** `GET /notifications/`, `POST /notifications/<uuid>/read/`

## PBAC Permissions Added
- **Platform:** `platform.orders.view`, `payments.view`, `payments.manage`
- **Tenant:** `orders.view`, `orders.manage`, `inventory.view`, `inventory.manage`, `inventory.adjust`, `deliveries.manage`
- **Customer:** `orders.create`, `orders.view_own`, `orders.track_own`

## Security & Payment Boundaries
- Checkout prices, delivery fees, and totals are always computed server-side from authoritative database records.
- Orders are never marked `paid` from frontend redirects; payment confirmation requires either an HMAC-verified provider webhook or authorized Platform Admin settlement confirmation (`payments.manage`).
- No Phase 5+ features (POS, expenses, suppliers, financial accounting, reviews, returns/refunds) are included.
