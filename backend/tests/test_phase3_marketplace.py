"""Phase 3 tests: product categories, products, publishing eligibility, discovery, customer accounts, and cart."""
import io
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.accounts.models import AccountStatus
from apps.accounts.services import create_user_account
from apps.audit.models import AuditLog
from apps.businesses.models import BusinessCategory, BusinessProfile, VerificationStatus
from apps.categories.models import ProductCategory
from apps.products.models import Product, ProductStatus
from apps.tenants.models import TenantStatus
from tests.conftest import STRONG_PASSWORD, auth_client_for_user, get_csrf_header


def _sample_png_upload(name: str = "item.png") -> SimpleUploadedFile:
    buf = io.BytesIO()
    img = Image.new("RGB", (16, 16), color=(37, 99, 235))
    img.save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type="image/png")


@pytest.fixture
def approved_vendor(active_customer, seeded_pbac):
    biz_cat = BusinessCategory.objects.first()
    client = auth_client_for_user(active_customer)
    reg = client.post(
        "/api/v1/businesses/register/",
        {
            "category": str(biz_cat.id),
            "legal_name": "EthioGadgets PLC",
            "display_name": "EthioGadgets",
            "contact_email": "sales@ethiogadgets.et",
            "contact_phone": "+251911777888",
            "city": "Addis Ababa",
            "submit_now": True,
        },
        format="json",
    )
    assert reg.status_code == 201
    biz = BusinessProfile.objects.select_related("tenant").get(id=reg.json()["data"]["id"])
    biz.verification_status = VerificationStatus.APPROVED
    biz.save(update_fields=["verification_status"])
    return {
        "owner": active_customer,
        "business": biz,
        "tenant": biz.tenant,
        "tenant_id": str(biz.tenant_id),
    }


@pytest.fixture
def second_approved_vendor(seeded_pbac):
    owner2 = create_user_account(
        email="vendor2@example.com",
        password=STRONG_PASSWORD,
        first_name="Vendor",
        last_name="Two",
        is_email_verified=True,
        account_status=AccountStatus.ACTIVE,
    )
    biz_cat = BusinessCategory.objects.first()
    client = auth_client_for_user(owner2)
    reg = client.post(
        "/api/v1/businesses/register/",
        {
            "category": str(biz_cat.id),
            "legal_name": "Bole Books PLC",
            "display_name": "Bole Books",
            "contact_email": "books@bolebooks.et",
            "contact_phone": "+251911999000",
            "city": "Addis Ababa",
            "submit_now": True,
        },
        format="json",
    )
    assert reg.status_code == 201
    biz = BusinessProfile.objects.select_related("tenant").get(id=reg.json()["data"]["id"])
    biz.verification_status = VerificationStatus.APPROVED
    biz.save(update_fields=["verification_status"])
    return {
        "owner": owner2,
        "business": biz,
        "tenant": biz.tenant,
        "tenant_id": str(biz.tenant_id),
    }


@pytest.mark.django_db
class TestPhase3CategoriesAndProducts:
    def test_product_category_hierarchy_and_cycle_prevention(self, platform_admin, active_customer, seeded_pbac):
        admin_client = auth_client_for_user(platform_admin)
        cust_client = auth_client_for_user(active_customer)
        electronics = ProductCategory.objects.get(slug="electronics")

        # Customer cannot create product category
        assert cust_client.post(
            "/api/v1/categories/admin/",
            {"name": "HackCat"},
            format="json",
        ).status_code == 403

        # Admin creates child category
        child_resp = admin_client.post(
            "/api/v1/categories/admin/",
            {"name": "Smartphones", "parent": str(electronics.id), "sort_order": 1},
            format="json",
        )
        assert child_resp.status_code == 201
        child_id = child_resp.json()["data"]["id"]

        # Cycle prevention: electronics cannot have its child as parent
        electronics.parent_id = child_id
        with pytest.raises(DjangoValidationError):
            electronics.save()

    def test_unapproved_or_suspended_business_cannot_publish_products(
        self, active_customer, platform_admin, seeded_pbac
    ):
        biz_cat = BusinessCategory.objects.first()
        prod_cat = ProductCategory.objects.first()
        client = auth_client_for_user(active_customer)
        reg = client.post(
            "/api/v1/businesses/register/",
            {
                "category": str(biz_cat.id),
                "legal_name": "Draft Shop PLC",
                "display_name": "Draft Shop",
                "contact_email": "draft@shop.et",
                "contact_phone": "+251911222333",
                "city": "Addis Ababa",
                "submit_now": False,
            },
            format="json",
        )
        tid = reg.json()["data"]["tenant_id"]

        # Draft business CAN create a draft product
        draft_prod = client.post(
            "/api/v1/products/",
            {
                "category": str(prod_cat.id),
                "name": "Pending Coffee Maker",
                "price": "2500.00",
                "stock_quantity": 10,
                "status": "draft",
            },
            format="json",
            HTTP_X_TENANT_ID=tid,
        )
        assert draft_prod.status_code == 201
        prod_id = draft_prod.json()["data"]["id"]

        # Draft business CANNOT publish
        pub_fail = client.post(
            f"/api/v1/products/{prod_id}/publish/",
            {"publish": True},
            format="json",
            HTTP_X_TENANT_ID=tid,
        )
        assert pub_fail.status_code == 409

        # Direct create with status=published also blocked
        create_pub_fail = client.post(
            "/api/v1/products/",
            {
                "category": str(prod_cat.id),
                "name": "Direct Publish Attempt",
                "price": "100.00",
                "stock_quantity": 5,
                "status": "published",
            },
            format="json",
            HTTP_X_TENANT_ID=tid,
        )
        assert create_pub_fail.status_code == 409

    def test_product_crud_image_validation_and_cross_tenant_isolation(
        self, approved_vendor, second_approved_vendor
    ):
        owner_client = auth_client_for_user(approved_vendor["owner"])
        other_client = auth_client_for_user(second_approved_vendor["owner"])
        tid1 = approved_vendor["tenant_id"]
        tid2 = second_approved_vendor["tenant_id"]
        prod_cat = ProductCategory.objects.get(slug="electronics")

        # Create product
        resp = owner_client.post(
            "/api/v1/products/",
            {
                "category": str(prod_cat.id),
                "name": "Noise Cancelling Headphones",
                "sku": "NCH-100",
                "price": "4500.00",
                "discounted_price": "3999.00",
                "stock_quantity": 8,
                "status": "published",
            },
            format="json",
            HTTP_X_TENANT_ID=tid1,
        )
        assert resp.status_code == 201
        prod_id = resp.json()["data"]["id"]
        assert resp.json()["data"]["effective_price"] == "3999.00"

        # Invalid image bytes rejected
        bad_img = SimpleUploadedFile("fake.png", b"not-an-image", content_type="image/png")
        assert owner_client.post(
            f"/api/v1/products/{prod_id}/images/",
            {"image": bad_img},
            format="multipart",
            HTTP_X_TENANT_ID=tid1,
        ).status_code == 400

        # Valid PNG image accepted
        img_resp = owner_client.post(
            f"/api/v1/products/{prod_id}/images/",
            {"image": _sample_png_upload(), "alt_text": "Headphones"},
            format="multipart",
            HTTP_X_TENANT_ID=tid1,
        )
        assert img_resp.status_code == 201
        img_id = img_resp.json()["data"]["id"]

        # Cross-tenant modification/deletion strictly forbidden (404 under tenant2 / 403 under spoofed tid1)
        assert other_client.patch(
            f"/api/v1/products/{prod_id}/",
            {"price": "1.00"},
            format="json",
            HTTP_X_TENANT_ID=tid2,
        ).status_code == 404
        assert other_client.patch(
            f"/api/v1/products/{prod_id}/",
            {"price": "1.00"},
            format="json",
            HTTP_X_TENANT_ID=tid1,
        ).status_code == 403
        assert other_client.delete(
            f"/api/v1/products/images/{img_id}/",
            HTTP_X_TENANT_ID=tid2,
        ).status_code == 404

    def test_public_discovery_filtering_moderation_and_visibility(
        self, client, approved_vendor, second_approved_vendor, platform_admin
    ):
        c1 = auth_client_for_user(approved_vendor["owner"])
        c2 = auth_client_for_user(second_approved_vendor["owner"])
        admin_client = auth_client_for_user(platform_admin)
        electronics = ProductCategory.objects.get(slug="electronics")
        books = ProductCategory.objects.get(slug="books-stationery")

        p1 = c1.post(
            "/api/v1/products/",
            {
                "category": str(electronics.id),
                "name": "Bluetooth Speaker",
                "price": "1500.00",
                "stock_quantity": 5,
                "status": "published",
            },
            format="json",
            HTTP_X_TENANT_ID=approved_vendor["tenant_id"],
        ).json()["data"]["id"]

        # Draft product must NOT appear publicly
        p_draft = c1.post(
            "/api/v1/products/",
            {
                "category": str(electronics.id),
                "name": "Secret Draft Phone",
                "price": "9000.00",
                "stock_quantity": 3,
                "status": "draft",
            },
            format="json",
            HTTP_X_TENANT_ID=approved_vendor["tenant_id"],
        ).json()["data"]["id"]

        p2 = c2.post(
            "/api/v1/products/",
            {
                "category": str(books.id),
                "name": "Software Architecture Book",
                "price": "800.00",
                "stock_quantity": 0,
                "status": "published",
            },
            format="json",
            HTTP_X_TENANT_ID=second_approved_vendor["tenant_id"],
        ).json()["data"]["id"]

        # Public listing excludes draft
        pub = client.get("/api/v1/products/marketplace/")
        assert pub.status_code == 200
        ids = {row["id"] for row in pub.json()["data"]["results"]}
        assert p1 in ids
        assert p2 in ids
        assert p_draft not in ids
        # Private tenant field not exposed in public serializer
        assert "tenant" not in pub.json()["data"]["results"][0]

        # Price + in_stock filter
        filtered = client.get("/api/v1/products/marketplace/?min_price=1000&in_stock=true")
        filtered_ids = {row["id"] for row in filtered.json()["data"]["results"]}
        assert filtered_ids == {p1}

        # Admin moderation hides product from public discovery
        mod = admin_client.post(
            f"/api/v1/products/admin/{p1}/moderate/",
            {"hide": True, "notes": "Counterfeit claim"},
            format="json",
        )
        assert mod.status_code == 200
        assert client.get(f"/api/v1/products/marketplace/{p1}/").status_code == 404
        assert AuditLog.objects.filter(action="product.moderated_hidden", resource_id=p1).exists()


@pytest.mark.django_db
class TestPhase3CustomerAccountsAndCart:
    def test_customer_profile_and_address_isolation(self, active_customer, other_customer):
        c1 = auth_client_for_user(active_customer)
        c2 = auth_client_for_user(other_customer)

        # Customer 1 creates address
        addr = c1.post(
            "/api/v1/customers/addresses/",
            {
                "label": "Home",
                "recipient_name": "Selam Tadesse",
                "phone_number": "+251911223344",
                "city": "Addis Ababa",
                "address_line": "Bole Atlas",
            },
            format="json",
        )
        assert addr.status_code == 201
        addr_id = addr.json()["data"]["id"]
        assert addr.json()["data"]["is_default"] is True

        # Customer 2 cannot read, update, or delete Customer 1's address
        assert c2.get(f"/api/v1/customers/addresses/{addr_id}/").status_code == 404
        assert c2.patch(
            f"/api/v1/customers/addresses/{addr_id}/",
            {"city": "Hawassa"},
            format="json",
        ).status_code == 404
        assert c2.delete(f"/api/v1/customers/addresses/{addr_id}/").status_code == 404

    def test_multivendor_cart_server_totals_stock_validation_and_guest_merge(
        self, csrf_client, approved_vendor, second_approved_vendor, other_customer
    ):
        v1 = auth_client_for_user(approved_vendor["owner"])
        v2 = auth_client_for_user(second_approved_vendor["owner"])
        cat1 = ProductCategory.objects.get(slug="electronics")
        cat2 = ProductCategory.objects.get(slug="books-stationery")

        p1_id = v1.post(
            "/api/v1/products/",
            {
                "category": str(cat1.id),
                "name": "USB-C Hub",
                "price": "1200.00",
                "discounted_price": "1000.00",
                "stock_quantity": 3,
                "status": "published",
            },
            format="json",
            HTTP_X_TENANT_ID=approved_vendor["tenant_id"],
        ).json()["data"]["id"]

        p2_id = v2.post(
            "/api/v1/products/",
            {
                "category": str(cat2.id),
                "name": "Clean Code",
                "price": "500.00",
                "stock_quantity": 10,
                "status": "published",
            },
            format="json",
            HTTP_X_TENANT_ID=second_approved_vendor["tenant_id"],
        ).json()["data"]["id"]

        # Guest adds items to cart (tampered price field from client is ignored)
        headers = get_csrf_header(csrf_client)
        r1 = csrf_client.post(
            "/api/v1/cart/items/",
            {"product_id": p1_id, "quantity": 2, "price": "0.01"},
            format="json",
            **headers,
        )
        assert r1.status_code == 201
        assert r1.json()["data"]["subtotal"] == "2000.00"  # Uses DB effective_price 1000.00 * 2

        # Exceeding stock is rejected
        over_stock = csrf_client.post(
            "/api/v1/cart/items/",
            {"product_id": p1_id, "quantity": 5},
            format="json",
            **headers,
        )
        assert over_stock.status_code == 400

        # Add second vendor's product -> grouped into 2 vendor groups
        r2 = csrf_client.post(
            "/api/v1/cart/items/",
            {"product_id": p2_id, "quantity": 1},
            format="json",
            **headers,
        )
        assert r2.status_code == 201
        data = r2.json()["data"]
        assert len(data["vendor_groups"]) == 2
        assert Decimal(data["subtotal"]) == Decimal("2500.00")

        # Guest logs in and merges cart
        login_resp = csrf_client.post(
            "/api/v1/auth/login/",
            {"email": other_customer.email, "password": STRONG_PASSWORD},
            format="json",
            **headers,
        )
        assert login_resp.status_code == 200
        merge_resp = csrf_client.post("/api/v1/cart/merge/", format="json", **headers)
        assert merge_resp.status_code == 200
        assert merge_resp.json()["data"]["subtotal"] == "2500.00"

        # If vendor suspends/unpublishes p1, cart flags unavailable item and excludes it from subtotal
        Product.objects.filter(pk=p1_id).update(status=ProductStatus.DRAFT)
        cart_after = csrf_client.get("/api/v1/cart/").json()["data"]
        assert cart_after["has_unavailable_items"] is True
        assert cart_after["subtotal"] == "500.00"

        # Tenant suspended also makes product unavailable
        Product.objects.filter(pk=p1_id).update(status=ProductStatus.PUBLISHED)
        approved_vendor["tenant"].status = TenantStatus.SUSPENDED
        approved_vendor["tenant"].save(update_fields=["status"])
        cart_suspended = csrf_client.get("/api/v1/cart/").json()["data"]
        assert cart_suspended["has_unavailable_items"] is True
        assert cart_suspended["subtotal"] == "500.00"
