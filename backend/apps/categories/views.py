"""API views for marketplace ProductCategory browsing and platform administration."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.categories.models import ProductCategory
from apps.categories.serializers import ProductCategorySerializer, ProductCategoryWriteSerializer
from apps.categories.services import create_product_category, update_product_category
from apps.permissions.drf_permissions import IsActiveAuthenticated, require_permission
from common.responses import success_response


@extend_schema_view(
    get=extend_schema(tags=["Categories"], summary="List active & visible marketplace product categories")
)
class PublicProductCategoryListView(generics.ListAPIView):
    serializer_class = ProductCategorySerializer
    permission_classes = [AllowAny]
    filterset_fields = ["parent"]
    search_fields = ["name", "slug", "description"]
    ordering_fields = ["sort_order", "name", "created_at"]

    def get_queryset(self):
        return ProductCategory.objects.select_related("parent").filter(
            is_active=True, is_visible=True
        )


@extend_schema_view(
    get=extend_schema(tags=["Categories"], summary="List all product categories (platform admin)"),
    post=extend_schema(
        tags=["Categories"],
        summary="Create a product category (product_categories.manage)",
        request=ProductCategoryWriteSerializer,
        responses={201: ProductCategorySerializer},
    ),
)
class AdminProductCategoryListCreateView(generics.ListCreateAPIView):
    serializer_class = ProductCategorySerializer
    permission_classes = [IsActiveAuthenticated, require_permission("product_categories.manage")]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    queryset = ProductCategory.objects.select_related("parent").all()
    filterset_fields = ["is_active", "is_visible", "parent"]
    search_fields = ["name", "slug"]
    ordering_fields = ["sort_order", "name", "created_at"]

    def create(self, request, *args, **kwargs):
        serializer = ProductCategoryWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cat = create_product_category(
            actor=request.user,
            data=serializer.validated_data,
            request=request,
        )
        return success_response(
            data=ProductCategorySerializer(cat, context={"request": request}).data,
            message="Product category created successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class AdminProductCategoryDetailView(APIView):
    permission_classes = [IsActiveAuthenticated, require_permission("product_categories.manage")]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    @extend_schema(
        tags=["Categories"],
        summary="Update a product category (product_categories.manage)",
        request=ProductCategoryWriteSerializer,
        responses={200: ProductCategorySerializer},
    )
    def patch(self, request, pk):
        cat = get_object_or_404(ProductCategory, pk=pk)
        serializer = ProductCategoryWriteSerializer(cat, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_product_category(
            actor=request.user,
            category=cat,
            data=serializer.validated_data,
            request=request,
        )
        return success_response(
            data=ProductCategorySerializer(updated, context={"request": request}).data,
            message="Product category updated successfully.",
        )
