from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.engagement.models import Complaint, Favorite, ProductReview
from apps.engagement.serializers import (
    ComplaintCreateSerializer,
    ComplaintResolveSerializer,
    ComplaintSellerResponseSerializer,
    ComplaintSerializer,
    FavoriteCreateSerializer,
    FavoriteSerializer,
    ProductReviewCreateSerializer,
    ProductReviewSerializer,
    ReviewModerateSerializer,
)
from apps.engagement.services import (
    add_favorite,
    admin_resolve_complaint,
    create_product_review,
    moderate_review,
    seller_respond_to_complaint,
    submit_complaint,
)
from apps.orders.models import SellerOrder
from apps.permissions.drf_permissions import require_permission
from apps.products.models import Product
from apps.tenants.context import resolve_tenant_context
from common.responses import success_response


class MyFavoriteListCreateView(APIView):
    permission_classes = [require_permission("favorites.manage", allow_platform_override=False)]

    @extend_schema(tags=["Engagement"], responses={200: FavoriteSerializer(many=True)})
    def get(self, request):
        qs = (
            Favorite.objects.filter(user=request.user)
            .select_related("product", "product__business")
            .order_by("-created_at")
        )
        return success_response(FavoriteSerializer(qs, many=True).data, "Favorites retrieved.")

    @extend_schema(
        tags=["Engagement"],
        request=FavoriteCreateSerializer,
        responses={201: FavoriteSerializer},
    )
    def post(self, request):
        serializer = FavoriteCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = get_object_or_404(Product, id=serializer.validated_data["product_id"])
        fav, created = add_favorite(user=request.user, product=product)
        return success_response(
            FavoriteSerializer(fav).data,
            "Product added to favorites." if created else "Product already in favorites.",
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class MyFavoriteDeleteView(APIView):
    permission_classes = [require_permission("favorites.manage", allow_platform_override=False)]

    @extend_schema(tags=["Engagement"], responses={200: dict})
    def delete(self, request, product_id):
        deleted, _ = Favorite.objects.filter(user=request.user, product_id=product_id).delete()
        return success_response({"removed": bool(deleted)}, "Favorite removed.")


class ProductReviewListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [require_permission("reviews.create", allow_platform_override=False)()]

    @extend_schema(tags=["Engagement"], responses={200: ProductReviewSerializer(many=True)})
    def get(self, request, product_id):
        qs = (
            ProductReview.objects.filter(product_id=product_id, is_moderated_hidden=False)
            .select_related("user")
            .order_by("-created_at")
        )
        return success_response(
            ProductReviewSerializer(qs, many=True).data, "Product reviews retrieved."
        )

    @extend_schema(
        tags=["Engagement"],
        request=ProductReviewCreateSerializer,
        responses={201: ProductReviewSerializer},
    )
    def post(self, request, product_id):
        product = get_object_or_404(Product, id=product_id)
        serializer = ProductReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = create_product_review(
            user=request.user,
            product=product,
            **serializer.validated_data,
        )
        return success_response(
            ProductReviewSerializer(review).data,
            "Review submitted.",
            status_code=status.HTTP_201_CREATED,
        )


class ReviewModerateView(APIView):
    permission_classes = [require_permission("reviews.moderate")]

    @extend_schema(
        tags=["Engagement"],
        request=ReviewModerateSerializer,
        responses={200: ProductReviewSerializer},
    )
    def patch(self, request, review_id):
        review = get_object_or_404(ProductReview, id=review_id)
        serializer = ReviewModerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = moderate_review(
            review=review,
            hide=serializer.validated_data["hide"],
            reason=serializer.validated_data.get("reason", ""),
            actor=request.user,
        )
        return success_response(ProductReviewSerializer(updated).data, "Review moderated.")


class MyComplaintListCreateView(APIView):
    permission_classes = [require_permission("complaints.create", allow_platform_override=False)]

    @extend_schema(tags=["Engagement"], responses={200: ComplaintSerializer(many=True)})
    def get(self, request):
        qs = (
            Complaint.objects.filter(customer=request.user)
            .select_related("customer", "tenant", "seller_order")
            .order_by("-created_at")
        )
        return success_response(ComplaintSerializer(qs, many=True).data, "Complaints retrieved.")

    @extend_schema(
        tags=["Engagement"],
        request=ComplaintCreateSerializer,
        responses={201: ComplaintSerializer},
    )
    def post(self, request):
        serializer = ComplaintCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        seller_order = (
            get_object_or_404(SellerOrder, id=data["seller_order_id"])
            if data.get("seller_order_id")
            else None
        )
        complaint = submit_complaint(
            customer=request.user,
            category=data["category"],
            subject=data["subject"],
            description=data["description"],
            seller_order=seller_order,
        )
        return success_response(
            ComplaintSerializer(complaint).data,
            "Complaint submitted.",
            status_code=status.HTTP_201_CREATED,
        )


class BusinessComplaintListView(APIView):
    permission_classes = [require_permission("complaints.respond", tenant_scoped=True)]

    @extend_schema(tags=["Engagement"], responses={200: ComplaintSerializer(many=True)})
    def get(self, request):
        tenant = resolve_tenant_context(request, required=True)
        qs = (
            Complaint.objects.filter(tenant=tenant)
            .select_related("customer", "tenant", "seller_order")
            .order_by("-created_at")
        )
        return success_response(
            ComplaintSerializer(qs, many=True).data, "Business complaints retrieved."
        )


class BusinessComplaintRespondView(APIView):
    permission_classes = [require_permission("complaints.respond", tenant_scoped=True)]

    @extend_schema(
        tags=["Engagement"],
        request=ComplaintSellerResponseSerializer,
        responses={200: ComplaintSerializer},
    )
    def post(self, request, complaint_id):
        tenant = resolve_tenant_context(request, required=True)
        complaint = get_object_or_404(Complaint, id=complaint_id, tenant=tenant)
        serializer = ComplaintSellerResponseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = seller_respond_to_complaint(
            complaint=complaint,
            response_text=serializer.validated_data["seller_response"],
            actor=request.user,
        )
        return success_response(ComplaintSerializer(updated).data, "Seller response recorded.")


class PlatformComplaintListView(APIView):
    permission_classes = [require_permission("complaints.manage")]

    @extend_schema(tags=["Engagement"], responses={200: ComplaintSerializer(many=True)})
    def get(self, request):
        qs = Complaint.objects.select_related(
            "customer", "tenant", "seller_order"
        ).order_by("-created_at")[:100]
        return success_response(ComplaintSerializer(qs, many=True).data, "Complaints retrieved.")


class PlatformComplaintResolveView(APIView):
    permission_classes = [require_permission("complaints.manage")]

    @extend_schema(
        tags=["Engagement"],
        request=ComplaintResolveSerializer,
        responses={200: ComplaintSerializer},
    )
    def post(self, request, complaint_id):
        complaint = get_object_or_404(Complaint, id=complaint_id)
        serializer = ComplaintResolveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = admin_resolve_complaint(
            complaint=complaint,
            new_status=serializer.validated_data["status"],
            resolution_notes=serializer.validated_data.get("resolution_notes", ""),
            actor=request.user,
        )
        return success_response(ComplaintSerializer(updated).data, "Complaint resolved.")
