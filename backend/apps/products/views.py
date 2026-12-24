"""API views for tenant-scoped product management, moderation, and public discovery."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.businesses.models import BusinessProfile, VerificationStatus
from apps.permissions.drf_permissions import IsActiveAuthenticated, require_permission
from apps.products.models import Product, ProductImage
from apps.products.serializers import (
    ProductImageSerializer,
    ProductImageUploadSerializer,
    ProductModerateSerializer,
    ProductPublishSerializer,
    PublicBusinessStorefrontSerializer,
    PublicProductSerializer,
    TenantProductSerializer,
    TenantProductWriteSerializer,
)
from apps.products.services import (
    add_product_image,
    archive_product,
    create_product,
    delete_product_image,
    filter_public_products,
    moderate_product,
    public_marketplace_products_queryset,
    publish_product,
    update_product,
)
from apps.tenants.context import resolve_tenant_context
from apps.tenants.models import TenantStatus
from common.responses import success_response


def _get_tenant_business(request) -> BusinessProfile:
    tenant = resolve_tenant_context(request, required=True)
    return get_object_or_404(
        BusinessProfile.objects.select_related("tenant", "category"),
        tenant=tenant,
    )


# ---- Business Workspace (Tenant-Scoped) Product Views ----

@extend_schema_view(
    get=extend_schema(tags=["Products"], summary="List products owned by the active business tenant"),
    post=extend_schema(
        tags=["Products"],
        summary="Create a product in the active business tenant (products.create)",
        request=TenantProductWriteSerializer,
        responses={201: TenantProductSerializer},
    ),
)
class TenantProductListCreateView(generics.ListCreateAPIView):
    serializer_class = TenantProductSerializer
    filterset_fields = ["status", "category", "is_visible"]
    search_fields = ["name", "sku", "description"]
    ordering_fields = ["name", "price", "created_at", "stock_quantity"]

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsActiveAuthenticated(), require_permission("products.view", tenant_scoped=True)()]
        return [IsActiveAuthenticated(), require_permission("products.create", tenant_scoped=True)()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Product.objects.none()
        tenant = resolve_tenant_context(self.request, required=True)
        return (
            Product.objects.select_related("tenant", "business", "category")
            .prefetch_related("images")
            .filter(tenant=tenant)
        )

    def create(self, request, *args, **kwargs):
        business = _get_tenant_business(request)
        serializer = TenantProductWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = create_product(
            actor=request.user,
            business=business,
            data=serializer.validated_data,
            request=request,
        )
        return success_response(
            data=TenantProductSerializer(product, context={"request": request}).data,
            message="Product created successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class TenantProductDetailView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [IsActiveAuthenticated(), require_permission("products.view", tenant_scoped=True)()]
        if self.request.method == "DELETE":
            return [IsActiveAuthenticated(), require_permission("products.delete", tenant_scoped=True)()]
        return [IsActiveAuthenticated(), require_permission("products.update", tenant_scoped=True)()]

    def _get_product(self, request, pk) -> Product:
        tenant = resolve_tenant_context(request, required=True)
        return get_object_or_404(
            Product.objects.select_related("tenant", "business", "category").prefetch_related("images"),
            pk=pk,
            tenant=tenant,
        )

    @extend_schema(tags=["Products"], summary="Retrieve a tenant product", responses={200: TenantProductSerializer})
    def get(self, request, pk):
        product = self._get_product(request, pk)
        return success_response(
            data=TenantProductSerializer(product, context={"request": request}).data,
            message="Product retrieved successfully.",
        )

    @extend_schema(
        tags=["Products"],
        summary="Update a tenant product (products.update)",
        request=TenantProductWriteSerializer,
        responses={200: TenantProductSerializer},
    )
    def patch(self, request, pk):
        product = self._get_product(request, pk)
        serializer = TenantProductWriteSerializer(product, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_product(
            actor=request.user,
            product=product,
            data=serializer.validated_data,
            request=request,
        )
        return success_response(
            data=TenantProductSerializer(updated, context={"request": request}).data,
            message="Product updated successfully.",
        )

    @extend_schema(
        tags=["Products"],
        summary="Archive a tenant product (products.delete)",
        responses={200: TenantProductSerializer},
    )
    def delete(self, request, pk):
        product = self._get_product(request, pk)
        archived = archive_product(actor=request.user, product=product, request=request)
        return success_response(
            data=TenantProductSerializer(archived, context={"request": request}).data,
            message="Product archived successfully.",
        )


class TenantProductPublishView(APIView):
    permission_classes = [
        IsActiveAuthenticated,
        require_permission("products.publish", tenant_scoped=True),
    ]

    @extend_schema(
        tags=["Products"],
        summary="Publish or unpublish a product (requires approved active business)",
        request=ProductPublishSerializer,
        responses={200: TenantProductSerializer, 409: OpenApiResponse(description="Business not eligible.")},
    )
    def post(self, request, pk):
        tenant = resolve_tenant_context(request, required=True)
        product = get_object_or_404(
            Product.objects.select_related("tenant", "business", "category").prefetch_related("images"),
            pk=pk,
            tenant=tenant,
        )
        serializer = ProductPublishSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = publish_product(
            actor=request.user,
            product=product,
            publish=serializer.validated_data["publish"],
            request=request,
        )
        return success_response(
            data=TenantProductSerializer(updated, context={"request": request}).data,
            message=(
                "Product published to marketplace."
                if updated.status == "published"
                else "Product unpublished."
            ),
        )


class TenantProductImageUploadView(APIView):
    permission_classes = [
        IsActiveAuthenticated,
        require_permission("products.update", tenant_scoped=True),
    ]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        tags=["Products"],
        summary="Upload an image to a tenant product (products.update)",
        request=ProductImageUploadSerializer,
        responses={201: ProductImageSerializer},
    )
    def post(self, request, pk):
        tenant = resolve_tenant_context(request, required=True)
        product = get_object_or_404(Product, pk=pk, tenant=tenant)
        serializer = ProductImageUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        img = add_product_image(
            actor=request.user,
            product=product,
            file_obj=serializer.validated_data["image"],
            alt_text=serializer.validated_data.get("alt_text", ""),
            is_primary=serializer.validated_data.get("is_primary", False),
            request=request,
        )
        return success_response(
            data=ProductImageSerializer(img, context={"request": request}).data,
            message="Product image uploaded successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class TenantProductImageDeleteView(APIView):
    permission_classes = [
        IsActiveAuthenticated,
        require_permission("products.update", tenant_scoped=True),
    ]

    @extend_schema(
        tags=["Products"],
        summary="Delete a product image belonging to the active tenant",
        responses={204: OpenApiResponse(description="Deleted.")},
    )
    def delete(self, request, pk):
        tenant = resolve_tenant_context(request, required=True)
        img = get_object_or_404(ProductImage, pk=pk, tenant=tenant)
        delete_product_image(
            actor=request.user,
            image=img,
            tenant_id=tenant.id,
            request=request,
        )
        return success_response(data={}, message="Product image deleted.", status_code=status.HTTP_200_OK)


# ---- Public Marketplace Discovery Views ----

@extend_schema_view(
    get=extend_schema(tags=["Products"], summary="Browse, search, and filter public marketplace products")
)
class PublicProductListView(generics.ListAPIView):
    serializer_class = PublicProductSerializer
    permission_classes = [AllowAny]
    search_fields = ["name", "description", "sku", "business__display_name", "category__name"]
    ordering_fields = ["price", "created_at", "name", "published_at"]

    def get_queryset(self):
        qs = public_marketplace_products_queryset()
        return filter_public_products(qs, self.request.query_params)


class PublicProductDetailView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Products"],
        summary="Retrieve public marketplace product detail",
        responses={200: PublicProductSerializer, 404: OpenApiResponse(description="Not available.")},
    )
    def get(self, request, pk):
        product = get_object_or_404(public_marketplace_products_queryset(), pk=pk)
        return success_response(
            data=PublicProductSerializer(product, context={"request": request}).data,
            message="Product retrieved successfully.",
        )


class PublicBusinessStorefrontView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Products"],
        summary="Retrieve public storefront info for an approved active business",
        responses={200: PublicBusinessStorefrontSerializer},
    )
    def get(self, request, pk):
        business = get_object_or_404(
            BusinessProfile.objects.select_related("category", "tenant"),
            pk=pk,
            verification_status=VerificationStatus.APPROVED,
            tenant__status=TenantStatus.ACTIVE,
        )
        return success_response(
            data=PublicBusinessStorefrontSerializer(business, context={"request": request}).data,
            message="Storefront retrieved successfully.",
        )


# ---- Platform Admin Product Moderation ----

@extend_schema_view(
    get=extend_schema(tags=["Products"], summary="List all products for platform moderation (products.moderate)")
)
class AdminProductListView(generics.ListAPIView):
    serializer_class = TenantProductSerializer
    permission_classes = [IsActiveAuthenticated, require_permission("products.moderate")]
    queryset = Product.objects.select_related("tenant", "business", "category").prefetch_related("images").all()
    filterset_fields = ["status", "is_moderated_hidden", "category", "business"]
    search_fields = ["name", "sku", "business__display_name"]
    ordering_fields = ["created_at", "name", "price"]


class AdminProductModerateView(APIView):
    permission_classes = [IsActiveAuthenticated, require_permission("products.moderate")]
    parser_classes = [JSONParser]

    @extend_schema(
        tags=["Products"],
        summary="Hide or restore a product listing on the marketplace (products.moderate)",
        request=ProductModerateSerializer,
        responses={200: TenantProductSerializer},
    )
    def post(self, request, pk):
        product = get_object_or_404(
            Product.objects.select_related("tenant", "business", "category").prefetch_related("images"),
            pk=pk,
        )
        serializer = ProductModerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = moderate_product(
            actor=request.user,
            product=product,
            hide=serializer.validated_data["hide"],
            notes=serializer.validated_data.get("notes", ""),
            request=request,
        )
        return success_response(
            data=TenantProductSerializer(updated, context={"request": request}).data,
            message="Product moderation status updated.",
        )
