"""Authoritative server-side Shopping Cart service (guest + authenticated, multi-vendor)."""
import secrets
from collections import defaultdict
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.accounts.models import User
from apps.authentication.tokens import hash_token
from apps.cart.models import Cart, CartItem
from apps.products.models import Product
from common.exceptions import ConflictError


def set_guest_cart_cookie(response, raw_token: str) -> None:
    response.set_cookie(
        key=settings.CART_COOKIE_NAME,
        value=raw_token,
        max_age=settings.CART_COOKIE_MAX_AGE_DAYS * 86400,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite=settings.AUTH_COOKIE_SAMESITE,
        domain=settings.AUTH_COOKIE_DOMAIN,
        path=settings.AUTH_COOKIE_PATH,
    )


def clear_guest_cart_cookie(response) -> None:
    response.delete_cookie(
        key=settings.CART_COOKIE_NAME,
        domain=settings.AUTH_COOKIE_DOMAIN,
        path=settings.AUTH_COOKIE_PATH,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )


def resolve_or_create_cart(request, *, create: bool = True) -> tuple[Cart | None, str | None]:
    """
    Resolve the Cart for the authenticated user or guest cookie.

    Returns (cart, new_guest_raw_token). Never allows accessing another user's cart.
    """
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        if create:
            cart, _ = Cart.objects.get_or_create(user=user)
            return cart, None
        return Cart.objects.filter(user=user).first(), None

    raw_guest = request.COOKIES.get(settings.CART_COOKIE_NAME)
    if raw_guest:
        existing = Cart.objects.filter(guest_token_hash=hash_token(raw_guest)).first()
        if existing is not None:
            return existing, None

    if not create:
        return None, None

    new_raw = secrets.token_urlsafe(32)
    cart = Cart.objects.create(guest_token_hash=hash_token(new_raw))
    return cart, new_raw


def _validate_quantity_against_product(product: Product, quantity: int) -> None:
    if quantity < 1:
        raise ValidationError({"quantity": ["Quantity must be at least 1."]})
    if not product.is_available_for_purchase:
        raise ConflictError("This product is currently unavailable for purchase.")
    if quantity < product.min_order_quantity:
        raise ValidationError(
            {"quantity": [f"Minimum order quantity for this product is {product.min_order_quantity}."]}
        )
    if product.max_order_quantity is not None and quantity > product.max_order_quantity:
        raise ValidationError(
            {"quantity": [f"Maximum order quantity for this product is {product.max_order_quantity}."]}
        )
    if product.is_tracked and quantity > product.stock_quantity:
        raise ValidationError(
            {"quantity": [f"Only {product.stock_quantity} unit(s) currently available in stock."]}
        )


@transaction.atomic
def add_item_to_cart(*, cart: Cart, product_id, quantity: int) -> CartItem:
    product = (
        Product.objects.select_related("tenant", "business", "category")
        .filter(pk=product_id)
        .first()
    )
    if product is None:
        raise ValidationError({"product_id": ["Product not found."]})

    existing = CartItem.objects.select_for_update().filter(cart=cart, product=product).first()
    target_qty = (existing.quantity + quantity) if existing else quantity
    _validate_quantity_against_product(product, target_qty)

    if existing is not None:
        existing.quantity = target_qty
        existing.save(update_fields=["quantity", "updated_at"])
        return existing

    return CartItem.objects.create(
        cart=cart,
        product=product,
        tenant=product.tenant,
        quantity=target_qty,
    )


@transaction.atomic
def update_cart_item_quantity(*, cart: Cart, item: CartItem, quantity: int) -> CartItem | None:
    if item.cart_id != cart.id:
        raise ValidationError({"item": ["Cart item does not belong to your cart."]})
    if quantity == 0:
        item.delete()
        return None
    product = Product.objects.select_related("tenant", "business", "category").get(pk=item.product_id)
    _validate_quantity_against_product(product, quantity)
    item.quantity = quantity
    item.save(update_fields=["quantity", "updated_at"])
    return item


@transaction.atomic
def remove_cart_item(*, cart: Cart, item: CartItem) -> None:
    if item.cart_id != cart.id:
        raise ValidationError({"item": ["Cart item does not belong to your cart."]})
    item.delete()


@transaction.atomic
def clear_cart(*, cart: Cart) -> None:
    cart.items.all().delete()


@transaction.atomic
def merge_guest_cart_into_user(*, user: User, raw_guest_token: str | None) -> Cart:
    """Merge any guest cart items into `user`'s cart safely, respecting stock limits."""
    user_cart, _ = Cart.objects.get_or_create(user=user)
    if not raw_guest_token:
        return user_cart

    guest_cart = Cart.objects.filter(guest_token_hash=hash_token(raw_guest_token)).first()
    if guest_cart is None or guest_cart.id == user_cart.id:
        return user_cart

    guest_items = (
        CartItem.objects.select_related("product", "product__tenant", "product__business", "product__category")
        .filter(cart=guest_cart)
    )
    for g_item in guest_items:
        product = g_item.product
        if not product.is_available_for_purchase:
            continue
        existing = CartItem.objects.filter(cart=user_cart, product=product).first()
        desired_qty = (existing.quantity if existing else 0) + g_item.quantity
        if product.is_tracked:
            desired_qty = min(desired_qty, product.stock_quantity)
        if product.max_order_quantity is not None:
            desired_qty = min(desired_qty, product.max_order_quantity)
        if desired_qty < 1:
            continue
        if existing is not None:
            existing.quantity = desired_qty
            existing.save(update_fields=["quantity", "updated_at"])
        else:
            CartItem.objects.create(
                cart=user_cart,
                product=product,
                tenant=product.tenant,
                quantity=desired_qty,
            )

    guest_cart.delete()
    return user_cart


def serialize_cart_summary(cart: Cart | None, request=None) -> dict:
    """Build authoritative multi-vendor cart summary strictly from database Product records."""
    if cart is None:
        return {
            "id": None,
            "currency": settings.DEFAULT_CURRENCY_CODE,
            "total_items": 0,
            "subtotal": "0.00",
            "has_unavailable_items": False,
            "vendor_groups": [],
        }

    items = list(
        CartItem.objects.select_related(
            "product",
            "product__business",
            "product__category",
            "product__tenant",
        )
        .prefetch_related("product__images")
        .filter(cart=cart)
    )

    vendor_buckets: dict[str, dict] = {}
    items_by_vendor: dict[str, list[dict]] = defaultdict(list)
    grand_total = Decimal("0.00")
    total_items = 0
    has_unavailable = False

    for item in items:
        product = item.product
        unit_price = product.effective_price
        available = product.is_available_for_purchase
        stock_ok = (not product.is_tracked) or item.quantity <= product.stock_quantity
        item_valid = available and stock_ok

        unavailable_reason = ""
        if not available:
            unavailable_reason = "This product is no longer available."
            has_unavailable = True
        elif not stock_ok:
            unavailable_reason = f"Only {product.stock_quantity} unit(s) available in stock."
            has_unavailable = True

        line_subtotal = (unit_price * item.quantity).quantize(Decimal("0.01"))
        if item_valid:
            grand_total += line_subtotal
        total_items += item.quantity

        primary_img = next((img for img in product.images.all() if img.is_primary), None)
        if primary_img is None:
            primary_img = next(iter(product.images.all()), None)
        img_url = None
        if primary_img and primary_img.image:
            img_url = request.build_absolute_uri(primary_img.image.url) if request else primary_img.image.url

        vid = str(product.business_id)
        if vid not in vendor_buckets:
            vendor_buckets[vid] = {
                "business_id": vid,
                "business_name": product.business.display_name,
                "tenant_id": str(product.tenant_id),
                "subtotal": Decimal("0.00"),
                "items": [],
            }
        if item_valid:
            vendor_buckets[vid]["subtotal"] += line_subtotal

        items_by_vendor[vid].append(
            {
                "id": str(item.id),
                "product_id": str(product.id),
                "product_name": product.name,
                "product_slug": product.slug,
                "image_url": img_url,
                "unit_price": f"{unit_price:.2f}",
                "regular_price": f"{product.price:.2f}",
                "currency": product.currency,
                "quantity": item.quantity,
                "line_subtotal": f"{line_subtotal:.2f}",
                "stock_quantity": product.stock_quantity,
                "is_tracked": product.is_tracked,
                "is_available": item_valid,
                "unavailable_reason": unavailable_reason,
            }
        )

    vendor_groups = []
    for vid, bucket in vendor_buckets.items():
        vendor_groups.append(
            {
                "business_id": bucket["business_id"],
                "business_name": bucket["business_name"],
                "tenant_id": bucket["tenant_id"],
                "subtotal": f"{bucket['subtotal']:.2f}",
                "items": items_by_vendor[vid],
            }
        )

    return {
        "id": str(cart.id),
        "currency": settings.DEFAULT_CURRENCY_CODE,
        "total_items": total_items,
        "subtotal": f"{grand_total:.2f}",
        "has_unavailable_items": has_unavailable,
        "vendor_groups": vendor_groups,
    }
