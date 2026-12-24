"""Service layer for marketplace ProductCategory administration."""
from django.db import transaction

from apps.accounts.models import User
from apps.audit.services import log_event
from apps.categories.models import ProductCategory
from common.validators import validate_product_image


@transaction.atomic
def create_product_category(*, actor: User, data: dict, request=None) -> ProductCategory:
    image = data.get("image")
    if image is not None:
        validate_product_image(image)
    cat = ProductCategory.objects.create(
        name=data["name"].strip(),
        parent=data.get("parent"),
        description=data.get("description", "").strip(),
        image=image,
        sort_order=data.get("sort_order", 0),
        is_active=data.get("is_active", True),
        is_visible=data.get("is_visible", True),
    )
    log_event(
        action="product_category.created",
        resource_type="product_category",
        resource_id=str(cat.id),
        actor=actor,
        outcome="success",
        metadata={"name": cat.name, "slug": cat.slug},
        request=request,
    )
    return cat


@transaction.atomic
def update_product_category(
    *, actor: User, category: ProductCategory, data: dict, request=None
) -> ProductCategory:
    if "image" in data and data["image"] is not None:
        validate_product_image(data["image"])
    updated_fields: list[str] = []
    for field in ("name", "parent", "description", "image", "sort_order", "is_active", "is_visible"):
        if field in data:
            val = data[field]
            setattr(category, field, val.strip() if isinstance(val, str) else val)
            updated_fields.append(field)
    if updated_fields:
        category.save()
        log_event(
            action="product_category.updated",
            resource_type="product_category",
            resource_id=str(category.id),
            actor=actor,
            outcome="success",
            metadata={"updated_fields": updated_fields, "is_active": category.is_active},
            request=request,
        )
    return category
