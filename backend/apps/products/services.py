"""Service layer for tenant-scoped product management, publishing, images, and public discovery."""
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.audit.services import log_event
from apps.businesses.models import BusinessProfile, VerificationStatus
from apps.products.models import Product, ProductImage, ProductStatus
from apps.tenants.models import TenantStatus
from common.exceptions import ConflictError
from common.validators import validate_product_image


def public_marketplace_products_queryset():
    """Authoritative queryset exposing ONLY eligible public marketplace products."""
    return (
        Product.objects.select_related("tenant", "business", "category")
        .prefetch_related("images")
        .filter(
            status=ProductStatus.PUBLISHED,
            is_visible=True,
            is_moderated_hidden=False,
            category__is_active=True,
            category__is_visible=True,
            business__verification_status=VerificationStatus.APPROVED,
            tenant__status=TenantStatus.ACTIVE,
        )
    )


def assert_can_publish_product(business: BusinessProfile) -> None:
    """Only approved businesses with an active tenant may publish marketplace listings."""
    if not business.is_marketplace_eligible:
        raise ConflictError(
            "Only approved businesses with an active tenant can publish products to the marketplace."
        )


@transaction.atomic
def create_product(
    *,
    actor: User,
    business: BusinessProfile,
    data: dict,
    request=None,
) -> Product:
    category = data["category"]
    if not category.is_active:
        raise ValidationError({"category": ["Selected product category is inactive."]})

    target_status = data.get("status", ProductStatus.DRAFT)
    if target_status == ProductStatus.PUBLISHED:
        assert_can_publish_product(business)

    sku = data.get("sku", "").strip().upper()
    if sku and Product.objects.filter(tenant=business.tenant, sku=sku).exists():
        raise ValidationError({"sku": ["A product with this SKU already exists in your business."]})

    product = Product.objects.create(
        tenant=business.tenant,
        business=business,
        category=category,
        name=data["name"].strip(),
        sku=sku,
        description=data.get("description", "").strip(),
        price=data["price"],
        discounted_price=data.get("discounted_price"),
        currency=data.get("currency", "ETB").upper(),
        stock_quantity=data.get("stock_quantity", 0),
        is_tracked=data.get("is_tracked", True),
        min_order_quantity=data.get("min_order_quantity", 1),
        max_order_quantity=data.get("max_order_quantity"),
        attributes=data.get("attributes") or {},
        status=target_status,
        is_visible=data.get("is_visible", True),
        published_at=timezone.now() if target_status == ProductStatus.PUBLISHED else None,
    )
    log_event(
        action="product.created",
        resource_type="product",
        resource_id=str(product.id),
        actor=actor,
        tenant=business.tenant,
        outcome="success",
        metadata={"name": product.name, "sku": product.sku, "status": product.status},
        request=request,
    )
    return product


@transaction.atomic
def update_product(
    *,
    actor: User,
    product: Product,
    data: dict,
    request=None,
) -> Product:
    if "category" in data and not data["category"].is_active:
        raise ValidationError({"category": ["Selected product category is inactive."]})

    if "sku" in data:
        new_sku = data["sku"].strip().upper()
        if (
            new_sku
            and Product.objects.filter(tenant=product.tenant, sku=new_sku)
            .exclude(pk=product.pk)
            .exists()
        ):
            raise ValidationError({"sku": ["Another product in your business already uses this SKU."]})
        product.sku = new_sku

    if data.get("status") == ProductStatus.PUBLISHED:
        assert_can_publish_product(product.business)
        if product.published_at is None:
            product.published_at = timezone.now()

    for field in (
        "category",
        "name",
        "description",
        "price",
        "discounted_price",
        "currency",
        "stock_quantity",
        "is_tracked",
        "min_order_quantity",
        "max_order_quantity",
        "attributes",
        "status",
        "is_visible",
    ):
        if field in data:
            val = data[field]
            setattr(product, field, val.strip() if isinstance(val, str) else val)

    product.save()
    log_event(
        action="product.updated",
        resource_type="product",
        resource_id=str(product.id),
        actor=actor,
        tenant=product.tenant,
        outcome="success",
        metadata={"status": product.status, "is_visible": product.is_visible},
        request=request,
    )
    return product


@transaction.atomic
def publish_product(*, actor: User, product: Product, publish: bool = True, request=None) -> Product:
    if publish:
        assert_can_publish_product(product.business)
        product.status = ProductStatus.PUBLISHED
        if product.published_at is None:
            product.published_at = timezone.now()
        action = "product.published"
    else:
        product.status = ProductStatus.DRAFT
        action = "product.unpublished"
    product.save()
    log_event(
        action=action,
        resource_type="product",
        resource_id=str(product.id),
        actor=actor,
        tenant=product.tenant,
        outcome="success",
        metadata={"status": product.status},
        request=request,
    )
    return product


@transaction.atomic
def archive_product(*, actor: User, product: Product, request=None) -> Product:
    product.status = ProductStatus.ARCHIVED
    product.is_visible = False
    product.save()
    log_event(
        action="product.archived",
        resource_type="product",
        resource_id=str(product.id),
        actor=actor,
        tenant=product.tenant,
        outcome="success",
        metadata={"name": product.name},
        request=request,
    )
    return product


@transaction.atomic
def add_product_image(
    *,
    actor: User,
    product: Product,
    file_obj,
    alt_text: str = "",
    is_primary: bool = False,
    request=None,
) -> ProductImage:
    validate_product_image(file_obj)
    if is_primary:
        ProductImage.objects.filter(product=product, is_primary=True).update(is_primary=False)
    elif not ProductImage.objects.filter(product=product).exists():
        is_primary = True

    img = ProductImage.objects.create(
        tenant=product.tenant,
        product=product,
        image=file_obj,
        alt_text=alt_text.strip()[:160],
        sort_order=ProductImage.objects.filter(product=product).count(),
        is_primary=is_primary,
    )
    log_event(
        action="product.image_added",
        resource_type="product_image",
        resource_id=str(img.id),
        actor=actor,
        tenant=product.tenant,
        outcome="success",
        metadata={"product_id": str(product.id)},
        request=request,
    )
    return img


@transaction.atomic
def delete_product_image(*, actor: User, image: ProductImage, tenant_id, request=None) -> None:
    if image.tenant_id != tenant_id:
        raise PermissionDenied("Cross-tenant image deletion is forbidden.")
    tenant = image.tenant
    product_id = image.product_id
    was_primary = image.is_primary
    image_id = str(image.id)
    if image.image:
        image.image.delete(save=False)
    image.delete()
    if was_primary:
        next_img = ProductImage.objects.filter(product_id=product_id).first()
        if next_img is not None:
            next_img.is_primary = True
            next_img.save(update_fields=["is_primary"])
    log_event(
        action="product.image_deleted",
        resource_type="product_image",
        resource_id=image_id,
        actor=actor,
        tenant=tenant,
        outcome="success",
        metadata={"product_id": str(product_id)},
        request=request,
    )


@transaction.atomic
def moderate_product(
    *,
    actor: User,
    product: Product,
    hide: bool,
    notes: str = "",
    request=None,
) -> Product:
    if hide and not notes.strip():
        raise ValidationError({"notes": ["Moderation notes are required when hiding a product."]})
    product.is_moderated_hidden = hide
    product.moderation_notes = notes.strip()
    product.save()
    log_event(
        action="product.moderated_hidden" if hide else "product.moderated_restored",
        resource_type="product",
        resource_id=str(product.id),
        actor=actor,
        tenant=product.tenant,
        outcome="success",
        metadata={"hidden": hide, "notes": notes.strip()},
        request=request,
    )
    return product


def filter_public_products(queryset, params):
    """Apply safe server-side filtering for marketplace discovery."""
    category = params.get("category")
    if category:
        queryset = queryset.filter(
            Q(category_id=category) | Q(category__parent_id=category)
        )
    business = params.get("business")
    if business:
        queryset = queryset.filter(business_id=business)
    min_price = params.get("min_price")
    if min_price not in (None, ""):
        queryset = queryset.filter(price__gte=min_price)
    max_price = params.get("max_price")
    if max_price not in (None, ""):
        queryset = queryset.filter(price__lte=max_price)
    in_stock = params.get("in_stock")
    if str(in_stock).lower() in ("true", "1", "yes"):
        queryset = queryset.filter(Q(is_tracked=False) | Q(stock_quantity__gt=0))
    return queryset
