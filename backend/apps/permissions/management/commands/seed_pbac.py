"""Idempotent management command seeding Phase 1 & Phase 2 PBAC permissions, roles, and business categories."""
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.permissions.models import Permission, PermissionScope, Role, RolePermission

SEED_PERMISSIONS = [
    # Platform permissions (Phase 1)
    ("platform.dashboard.view", "View Platform Dashboard", PermissionScope.PLATFORM),
    ("users.view", "View Users", PermissionScope.PLATFORM),
    ("users.create", "Create Users", PermissionScope.PLATFORM),
    ("users.update", "Update Users", PermissionScope.PLATFORM),
    ("users.delete", "Delete Users", PermissionScope.PLATFORM),
    ("tenants.view", "View Tenants", PermissionScope.PLATFORM),
    ("tenants.manage", "Manage Tenants", PermissionScope.PLATFORM),
    ("roles.manage", "Manage Roles", PermissionScope.PLATFORM),
    ("permissions.assign", "Assign Permissions", PermissionScope.PLATFORM),
    ("audit.view", "View Audit Logs", PermissionScope.PLATFORM),
    # Platform permissions (Phase 2 — Business Verification & Categories)
    ("businesses.review", "Review Business Applications", PermissionScope.PLATFORM),
    ("businesses.approve", "Approve or Reject Businesses", PermissionScope.PLATFORM),
    ("businesses.suspend", "Suspend or Reactivate Businesses", PermissionScope.PLATFORM),
    ("business_categories.manage", "Manage Business Categories", PermissionScope.PLATFORM),
    # Platform permissions (Phase 3 — Product Categories & Moderation)
    ("product_categories.manage", "Manage Product Categories", PermissionScope.PLATFORM),
    ("products.moderate", "Moderate Marketplace Products", PermissionScope.PLATFORM),
    # Platform permissions (Phase 4 — Orders & Payments Oversight)
    ("platform.orders.view", "View Marketplace Orders", PermissionScope.PLATFORM),
    ("payments.view", "View Payment Transactions", PermissionScope.PLATFORM),
    ("payments.manage", "Manage Payment Transactions", PermissionScope.PLATFORM),
    # Platform permissions (Phase 6 — Platform Settings, Analytics & Disputes)
    ("platform.settings.manage", "Manage Platform Settings", PermissionScope.PLATFORM),
    ("platform.analytics.view", "View Platform Analytics & Exports", PermissionScope.PLATFORM),
    ("platform.disputes.view", "View Platform Disputes", PermissionScope.PLATFORM),
    ("platform.disputes.manage", "Resolve Platform Disputes", PermissionScope.PLATFORM),
    # Platform permissions (Phase 6 — Moderation, Complaints & Refunds)
    ("reviews.moderate", "Moderate Product Reviews", PermissionScope.PLATFORM),
    ("complaints.manage", "Mediate Customer Complaints", PermissionScope.PLATFORM),
    ("refunds.manage", "Process Customer Refunds", PermissionScope.PLATFORM),
    # Platform permissions (Phase 7 — Commissions & Subscriptions)
    ("platform.commissions.view", "View Platform Commissions", PermissionScope.PLATFORM),
    ("platform.commissions.manage", "Manage Commission Rules & Settlements", PermissionScope.PLATFORM),
    ("platform.subscriptions.view", "View Business Subscriptions", PermissionScope.PLATFORM),
    ("platform.subscriptions.manage", "Manage Subscription Plans & Assignments", PermissionScope.PLATFORM),
    # Tenant permissions (Phase 1)
    ("business.dashboard.view", "View Business Dashboard", PermissionScope.TENANT),
    ("employees.view", "View Tenant Employees", PermissionScope.TENANT),
    # Tenant permissions (Phase 2 — Profile, Branches, Employees)
    ("business.profile.view", "View Business Profile", PermissionScope.TENANT),
    ("business.profile.update", "Update Business Profile & Documents", PermissionScope.TENANT),
    ("branches.view", "View Branches", PermissionScope.TENANT),
    ("branches.manage", "Manage Branches", PermissionScope.TENANT),
    ("employees.invite", "Invite Employees", PermissionScope.TENANT),
    ("employees.update", "Update Employees & Assignments", PermissionScope.TENANT),
    ("employees.suspend", "Suspend or Remove Employees", PermissionScope.TENANT),
    # Tenant permissions (Phase 3 — Product Management)
    ("products.view", "View Business Products", PermissionScope.TENANT),
    ("products.create", "Create Products", PermissionScope.TENANT),
    ("products.update", "Update Products", PermissionScope.TENANT),
    ("products.delete", "Archive or Delete Products", PermissionScope.TENANT),
    ("products.publish", "Publish Products to Marketplace", PermissionScope.TENANT),
    # Tenant permissions (Phase 4 — Orders, Inventory, Deliveries)
    ("orders.view", "View Business Orders", PermissionScope.TENANT),
    ("orders.manage", "Manage Business Orders", PermissionScope.TENANT),
    ("inventory.view", "View Inventory Balances", PermissionScope.TENANT),
    ("inventory.manage", "Manage Inventory Settings", PermissionScope.TENANT),
    ("inventory.adjust", "Adjust Stock Quantities", PermissionScope.TENANT),
    ("deliveries.manage", "Manage Delivery Options & Shipments", PermissionScope.TENANT),
    # Tenant permissions (Phase 5 — POS, Suppliers, Purchases, Expenses, Reports)
    ("pos.view", "View POS Sessions & Sales", PermissionScope.TENANT),
    ("pos.sell", "Create POS Sales", PermissionScope.TENANT),
    ("pos.manage_sessions", "Open and Close POS Sessions", PermissionScope.TENANT),
    ("suppliers.view", "View Suppliers", PermissionScope.TENANT),
    ("suppliers.manage", "Manage Suppliers", PermissionScope.TENANT),
    ("purchases.view", "View Purchase Orders", PermissionScope.TENANT),
    ("purchases.manage", "Manage Purchase Orders & Payments", PermissionScope.TENANT),
    ("purchases.receive", "Receive Purchase Goods into Stock", PermissionScope.TENANT),
    ("expenses.view", "View Business Expenses", PermissionScope.TENANT),
    ("expenses.manage", "Manage Business Expenses", PermissionScope.TENANT),
    ("reports.view", "View Financial & Operational Reports", PermissionScope.TENANT),
    # Tenant permissions (Phase 6 — Returns & Complaints)
    ("returns.manage", "Approve and Receive Customer Returns", PermissionScope.TENANT),
    ("complaints.respond", "Respond to Customer Complaints", PermissionScope.TENANT),
    # Customer permissions (Phase 1, Phase 3, Phase 4 & Phase 6)
    ("marketplace.browse", "Browse Marketplace", PermissionScope.CUSTOMER),
    ("profile.manage", "Manage Own Profile", PermissionScope.CUSTOMER),
    ("cart.manage", "Manage Shopping Cart", PermissionScope.CUSTOMER),
    ("orders.create", "Place Marketplace Orders", PermissionScope.CUSTOMER),
    ("orders.view_own", "View Own Orders", PermissionScope.CUSTOMER),
    ("orders.track_own", "Track Own Orders & Deliveries", PermissionScope.CUSTOMER),
    ("reviews.create", "Write Product Reviews", PermissionScope.CUSTOMER),
    ("favorites.manage", "Manage Favorite Products", PermissionScope.CUSTOMER),
    ("complaints.create", "Submit Customer Complaints", PermissionScope.CUSTOMER),
    ("returns.create", "Submit Return Requests", PermissionScope.CUSTOMER),
]

SEED_ROLES = [
    (
        "Platform Super Administrator",
        "platform-super-admin",
        PermissionScope.PLATFORM,
        [code for code, _, scope in SEED_PERMISSIONS if scope == PermissionScope.PLATFORM]
        + [
            "business.dashboard.view",
            "business.profile.view",
            "branches.view",
            "employees.view",
        ],
    ),
    (
        "Platform Administrator",
        "platform-admin",
        PermissionScope.PLATFORM,
        [
            "platform.dashboard.view",
            "users.view",
            "users.update",
            "tenants.view",
            "tenants.manage",
            "businesses.review",
            "businesses.approve",
            "businesses.suspend",
            "business_categories.manage",
            "product_categories.manage",
            "products.moderate",
            "platform.orders.view",
            "payments.view",
            "payments.manage",
            "platform.settings.manage",
            "platform.analytics.view",
            "platform.disputes.view",
            "platform.disputes.manage",
            "reviews.moderate",
            "complaints.manage",
            "refunds.manage",
            "platform.commissions.view",
            "platform.commissions.manage",
            "platform.subscriptions.view",
            "platform.subscriptions.manage",
            "audit.view",
        ],
    ),
    (
        "Business Owner",
        "business-owner",
        PermissionScope.TENANT,
        [
            "business.dashboard.view",
            "business.profile.view",
            "business.profile.update",
            "tenants.view",
            "tenants.manage",
            "branches.view",
            "branches.manage",
            "employees.view",
            "employees.invite",
            "employees.update",
            "employees.suspend",
            "products.view",
            "products.create",
            "products.update",
            "products.delete",
            "products.publish",
            "orders.view",
            "orders.manage",
            "inventory.view",
            "inventory.manage",
            "inventory.adjust",
            "deliveries.manage",
            "pos.view",
            "pos.sell",
            "pos.manage_sessions",
            "suppliers.view",
            "suppliers.manage",
            "purchases.view",
            "purchases.manage",
            "purchases.receive",
            "expenses.view",
            "expenses.manage",
            "reports.view",
            "returns.manage",
            "complaints.respond",
            "permissions.assign",
            "audit.view",
        ],
    ),
    (
        "Business Manager",
        "business-manager",
        PermissionScope.TENANT,
        [
            "business.dashboard.view",
            "business.profile.view",
            "business.profile.update",
            "tenants.view",
            "branches.view",
            "branches.manage",
            "employees.view",
            "employees.invite",
            "employees.update",
            "products.view",
            "products.create",
            "products.update",
            "products.publish",
            "orders.view",
            "orders.manage",
            "inventory.view",
            "inventory.manage",
            "inventory.adjust",
            "deliveries.manage",
            "pos.view",
            "pos.sell",
            "pos.manage_sessions",
            "suppliers.view",
            "suppliers.manage",
            "purchases.view",
            "purchases.manage",
            "purchases.receive",
            "expenses.view",
            "expenses.manage",
            "reports.view",
            "returns.manage",
            "complaints.respond",
            "audit.view",
        ],
    ),
    (
        "Business Staff",
        "business-staff",
        PermissionScope.TENANT,
        [
            "business.dashboard.view",
            "business.profile.view",
            "branches.view",
            "products.view",
            "orders.view",
            "inventory.view",
            "pos.view",
            "pos.sell",
            "suppliers.view",
            "purchases.view",
            "expenses.view",
            "tenants.view",
        ],
    ),
    (
        "Customer",
        "customer",
        PermissionScope.CUSTOMER,
        [
            "marketplace.browse",
            "profile.manage",
            "cart.manage",
            "orders.create",
            "orders.view_own",
            "orders.track_own",
            "reviews.create",
            "favorites.manage",
            "complaints.create",
            "returns.create",
        ],
    ),
]

SEED_BUSINESS_CATEGORIES = [
    ("Electronics & Appliances", "electronics-appliances", "Phones, computers, accessories, and appliances."),
    ("Fashion & Apparel", "fashion-apparel", "Clothing, shoes, textiles, and accessories."),
    ("Grocery & Food", "grocery-food", "Supermarkets, mini-markets, coffee, and food retail."),
    ("Health & Beauty", "health-beauty", "Cosmetics, skincare, and personal care businesses."),
    ("Home & Furniture", "home-furniture", "Furniture, decor, kitchenware, and home goods."),
    ("Hardware & Building Materials", "hardware-building", "Tools, construction supplies, and fixtures."),
    ("Books & Stationery", "books-stationery", "Bookshops, office supplies, and educational materials."),
    ("Automotive & Spare Parts", "automotive-parts", "Vehicle parts, lubricants, and service centers."),
    ("Pharmacy & Medical Supplies", "pharmacy-medical", "Authorized pharmacies and medical supply shops."),
    ("General Retail & Services", "general-retail", "Multi-category shops and local service providers."),
]


SEED_PRODUCT_CATEGORIES = [
    ("Electronics", "electronics", "Smartphones, laptops, audio, and accessories.", 1),
    ("Fashion", "fashion", "Apparel, footwear, and bags.", 2),
    ("Home & Living", "home-living", "Furniture, kitchenware, and home essentials.", 3),
    ("Beauty & Personal Care", "beauty-personal-care", "Skincare, cosmetics, and grooming.", 4),
    ("Sports & Outdoors", "sports-outdoors", "Fitness gear and outdoor equipment.", 5),
    ("Toys & Games", "toys-games", "Games, puzzles, and kids toys.", 6),
    ("Automotive", "automotive", "Car accessories, tools, and spare parts.", 7),
    ("Books & Stationery", "books-stationery", "Books, notebooks, and office supplies.", 8),
    ("Health & Wellness", "health-wellness", "Wellness supplements and personal health.", 9),
]


class Command(BaseCommand):
    help = "Seed Phase 1–3 permissions, system roles, business categories, and product categories."

    @transaction.atomic
    def handle(self, *args, **options):
        perm_map: dict[str, Permission] = {}
        for code, name, scope in SEED_PERMISSIONS:
            perm, _ = Permission.objects.update_or_create(
                code=code,
                defaults={"name": name, "scope": scope},
            )
            perm_map[code] = perm

        for name, slug, scope, codes in SEED_ROLES:
            role, _ = Role.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "scope": scope, "is_system": True},
            )
            for code in codes:
                RolePermission.objects.get_or_create(role=role, permission=perm_map[code])

        from apps.businesses.models import BusinessCategory
        from apps.categories.models import ProductCategory

        for name, slug, description in SEED_BUSINESS_CATEGORIES:
            BusinessCategory.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "description": description, "is_active": True},
            )

        for name, slug, description, sort_order in SEED_PRODUCT_CATEGORIES:
            ProductCategory.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "description": description,
                    "sort_order": sort_order,
                    "is_active": True,
                    "is_visible": True,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(SEED_PERMISSIONS)} permissions, {len(SEED_ROLES)} roles, "
                f"{len(SEED_BUSINESS_CATEGORIES)} business categories, and "
                f"{len(SEED_PRODUCT_CATEGORIES)} product categories."
            )
        )
