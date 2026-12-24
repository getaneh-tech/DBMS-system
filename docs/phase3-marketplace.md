# Phase 3 — Marketplace

Phase 3 adds marketplace product categories, tenant-scoped product management, public product discovery/search/filtering, customer marketplace accounts, and multi-vendor shopping cart functionality on top of Phase 1 and Phase 2.

## Implemented Backend Apps

### 1. `apps.categories`
- **`ProductCategory` (`categories_product_category`):** Hierarchical categories (`parent` self-FK with cycle detection), `slug`, `description`, `image`, `sort_order`, `is_active`, `is_visible`.
- Distinct from Phase 2 `BusinessCategory`.
- Public browsing: `GET /api/v1/categories/`
- Platform admin management (`product_categories.manage`): `GET|POST /api/v1/categories/admin/`, `PATCH /api/v1/categories/admin/<uuid>/`

### 2. `apps.products`
- **`Product` (`products_product`) & `ProductImage` (`products_product_image`):**
  - Tenant-owned (`tenant` + `business`), `Decimal` monetary fields (`price`, `discounted_price`, `currency="ETB"`), `stock_quantity`, `is_tracked`, `min_order_quantity`, `max_order_quantity`, `attributes` JSON.
  - Lifecycle statuses: `draft`, `published`, `archived`.
  - Publishing gate: `assert_can_publish_product()` enforces `business.is_marketplace_eligible` (`verification_status == approved` and `tenant.status == active`).
  - Image validation: `validate_product_image()` verifies extension (`.jpg`, `.jpeg`, `.png`, `.webp`), MIME type, size (≤ 5 MB), and actual image bytes via Pillow.
- **Endpoints:**
  - Business Workspace (tenant-scoped): `GET|POST /api/v1/products/`, `GET|PATCH|DELETE /api/v1/products/<uuid>/`, `POST /api/v1/products/<uuid>/publish/`, `POST /api/v1/products/<uuid>/images/`, `DELETE /api/v1/products/images/<uuid>/`
  - Public Discovery: `GET /api/v1/products/marketplace/`, `GET /api/v1/products/marketplace/<uuid>/`, `GET /api/v1/products/marketplace/businesses/<uuid>/`
  - Platform Moderation (`products.moderate`): `GET /api/v1/products/admin/`, `POST /api/v1/products/admin/<uuid>/moderate/`

### 3. `apps.customers`
- **`CustomerProfile` & `CustomerAddress`:** Reuses `accounts.User` and cookie JWT auth. Enforces strict `user=request.user` ownership and single default address constraint per user.
- **Endpoints:** `GET|PATCH /api/v1/customers/profile/`, `GET|POST /api/v1/customers/addresses/`, `GET|PATCH|DELETE /api/v1/customers/addresses/<uuid>/`

### 4. `apps.cart`
- **`Cart` & `CartItem`:** Supports both authenticated users (`user`) and guest sessions (`HttpOnly` `dbms_cart` cookie storing SHA-256 `guest_token_hash`), with `POST /api/v1/cart/merge/` on login.
- **Server-side integrity:** Never persists or trusts client-submitted prices or totals. `serialize_cart_summary()` recalculates `unit_price` (`effective_price`), `line_subtotal`, vendor subtotals, and `subtotal` using `Decimal` arithmetic directly from database `Product` records, and flags unavailable or out-of-stock items.
- **Endpoints:** `GET|DELETE /api/v1/cart/`, `POST /api/v1/cart/items/`, `PATCH|DELETE /api/v1/cart/items/<uuid>/`, `POST /api/v1/cart/merge/`

## New PBAC Permissions

- **Platform:** `product_categories.manage`, `products.moderate`
- **Tenant:** `products.view`, `products.create`, `products.update`, `products.delete`, `products.publish`
- **Customer:** `cart.manage`

Total seeded by `python manage.py seed_pbac`: **33 permissions, 6 roles, 10 business categories, and 9 product categories**.
