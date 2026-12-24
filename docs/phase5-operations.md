# Phase 5 — Business Operations (POS, Suppliers, Purchasing, Expenses, Financial Reports)

## Scope & Reconciliation
Per `rules/code guide.md` Section 26 (Phase 5: Business Operations) and `features/feature.md` Sections 7.9–7.11 & 7.14, Phase 5 delivers in-store POS, supplier & purchase order management with goods receiving, operational expense tracking, and tenant-scoped financial/operational reporting. Phase 6+ features (reviews, favorites, complaints, returns/refunds, commissions, payouts, subscriptions) remain deferred.

## Backend Modules & Models
1. **`apps.pos`**: `POSSession`, `POSSale`, `POSSaleItem` — cash drawer open/close reconciliation, Decimal tax/discount calculation, receipt numbering, idempotency, and atomic `deduct_pos_stock(...)` synchronization with `apps.inventory`.
2. **`apps.suppliers`**: `Supplier`, `PurchaseOrder`, `PurchaseOrderItem`, `GoodsReceipt`, `GoodsReceiptItem` — supplier directory, PO creation, partial/full goods receiving (`receive_purchase_order_goods` -> `receive_purchase_stock(...)`), and supplier payment tracking.
3. **`apps.expenses`**: `ExpenseCategory`, `Expense` — tenant-scoped expense recording with category, branch, date, payee, and audit logging.
4. **`apps.reports`**: `build_business_financial_report` — distinguishes recognized sales revenue (`pos_net_sales_revenue + online_paid_revenue`), pending-payment online orders, operating expenses (`operating_expenses_total`), operating surplus before COGS (`total_recognized_sales_revenue - operating_expenses_total`), inventory purchase/receipt values (`inventory_purchases_ordered_total`, `inventory_purchases_received_value`), and supplier payments (`supplier_payments_total`, `unpaid_purchase_order_commitments` — representing unpaid PO commitments rather than confirmed invoiced supplier debt). Does not expense inventory purchases and labels COGS/Gross Profit/Net Profit as `null` (`unavailable`) until per-sale cost valuation is added.

## API Endpoints (`/api/v1/`)
- **POS:** `GET|POST /pos/sessions/`, `POST /pos/sessions/<uuid>/close/`, `GET|POST /pos/sales/`
- **Suppliers & Purchases:** `GET|POST /suppliers/`, `PATCH /suppliers/<uuid>/`, `GET|POST /suppliers/purchase-orders/`, `POST /suppliers/purchase-orders/<uuid>/receive/`, `POST /suppliers/purchase-orders/<uuid>/pay/`
- **Expenses:** `GET|POST /expenses/`, `GET|POST /expenses/categories/`, `DELETE /expenses/<uuid>/`
- **Reports:** `GET /reports/business/financial/`

## PBAC Permissions Added
- `pos.view`, `pos.sell`, `pos.manage_sessions`
- `suppliers.view`, `suppliers.manage`
- `purchases.view`, `purchases.manage`, `purchases.receive`
- `expenses.view`, `expenses.manage`
- `reports.view`
