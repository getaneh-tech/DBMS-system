"""Shopping Cart API views (guest cookie + authenticated customer)."""
from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.authentication.views import PublicAuthAPIView
from apps.cart.models import CartItem
from apps.cart.serializers import AddCartItemSerializer, UpdateCartItemSerializer
from apps.cart.services import (
    add_item_to_cart,
    clear_cart,
    clear_guest_cart_cookie,
    merge_guest_cart_into_user,
    remove_cart_item,
    resolve_or_create_cart,
    serialize_cart_summary,
    set_guest_cart_cookie,
    update_cart_item_quantity,
)
from apps.permissions.drf_permissions import IsActiveAuthenticated
from common.responses import success_response


class CartView(APIView):
    """Retrieve or clear the current user's (or guest's) shopping cart."""

    permission_classes = [AllowAny]

    def get_permissions(self):
        return [AllowAny()]

    @extend_schema(
        tags=["Cart"],
        summary="Retrieve current shopping cart grouped by vendor with server-calculated totals",
        responses={200: OpenApiResponse(description="Cart summary.")},
    )
    def get(self, request):
        cart, _ = resolve_or_create_cart(request, create=False)
        return success_response(
            data=serialize_cart_summary(cart, request=request),
            message="Shopping cart retrieved.",
        )

    @method_decorator(csrf_protect)
    @extend_schema(
        tags=["Cart"],
        summary="Clear all items in the current shopping cart",
        responses={200: OpenApiResponse(description="Cart cleared.")},
    )
    def delete(self, request):
        cart, _ = resolve_or_create_cart(request, create=False)
        if cart is not None:
            clear_cart(cart=cart)
        return success_response(
            data=serialize_cart_summary(cart, request=request),
            message="Shopping cart cleared.",
        )


@method_decorator(csrf_protect, name="dispatch")
class CartItemAddView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Cart"],
        summary="Add a product to the shopping cart",
        request=AddCartItemSerializer,
        responses={201: OpenApiResponse(description="Updated cart summary.")},
    )
    def post(self, request):
        serializer = AddCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart, new_guest_token = resolve_or_create_cart(request, create=True)
        assert cart is not None
        add_item_to_cart(
            cart=cart,
            product_id=serializer.validated_data["product_id"],
            quantity=serializer.validated_data["quantity"],
        )
        response = success_response(
            data=serialize_cart_summary(cart, request=request),
            message="Product added to cart.",
            status_code=status.HTTP_201_CREATED,
        )
        if new_guest_token:
            set_guest_cart_cookie(response, new_guest_token)
        return response


@method_decorator(csrf_protect, name="dispatch")
class CartItemDetailView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Cart"],
        summary="Update quantity of a cart item (0 removes item)",
        request=UpdateCartItemSerializer,
        responses={200: OpenApiResponse(description="Updated cart summary.")},
    )
    def patch(self, request, pk):
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart, _ = resolve_or_create_cart(request, create=False)
        if cart is None:
            return success_response(
                data=serialize_cart_summary(None, request=request),
                message="Cart is empty.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        item = get_object_or_404(CartItem, pk=pk, cart=cart)
        update_cart_item_quantity(
            cart=cart,
            item=item,
            quantity=serializer.validated_data["quantity"],
        )
        return success_response(
            data=serialize_cart_summary(cart, request=request),
            message="Cart updated.",
        )

    @extend_schema(
        tags=["Cart"],
        summary="Remove an item from the shopping cart",
        responses={200: OpenApiResponse(description="Updated cart summary.")},
    )
    def delete(self, request, pk):
        cart, _ = resolve_or_create_cart(request, create=False)
        if cart is None:
            return success_response(
                data=serialize_cart_summary(None, request=request),
                message="Cart is empty.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        item = get_object_or_404(CartItem, pk=pk, cart=cart)
        remove_cart_item(cart=cart, item=item)
        return success_response(
            data=serialize_cart_summary(cart, request=request),
            message="Item removed from cart.",
        )


class CartMergeView(APIView):
    permission_classes = [IsActiveAuthenticated]

    @extend_schema(
        tags=["Cart"],
        summary="Merge guest cart cookie items into the authenticated customer's cart",
        request=None,
        responses={200: OpenApiResponse(description="Merged cart summary.")},
    )
    def post(self, request):
        raw_guest = request.COOKIES.get(settings.CART_COOKIE_NAME)
        cart = merge_guest_cart_into_user(user=request.user, raw_guest_token=raw_guest)
        response = success_response(
            data=serialize_cart_summary(cart, request=request),
            message="Shopping cart synchronized.",
        )
        if raw_guest:
            clear_guest_cart_cookie(response)
        return response


# Silence unused import if any linter flags PublicAuthAPIView; keep views self-contained.
_ = PublicAuthAPIView
