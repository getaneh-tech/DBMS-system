"""API views for Business onboarding, verification, documents, categories, and branches."""
import mimetypes

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.businesses.models import (
    Branch,
    BusinessCategory,
    BusinessProfile,
    BusinessVerificationDocument,
    BusinessVerificationHistory,
    VerificationStatus,
)
from apps.businesses.serializers import (
    BranchSerializer,
    BranchWriteSerializer,
    BusinessCategorySerializer,
    BusinessCategoryWriteSerializer,
    BusinessDocumentReviewSerializer,
    BusinessDocumentSerializer,
    BusinessDocumentUploadSerializer,
    BusinessProfileSerializer,
    BusinessProfileUpdateSerializer,
    BusinessRegisterSerializer,
    BusinessReviewActionSerializer,
    BusinessSubmitSerializer,
    BusinessVerificationHistorySerializer,
)
from apps.businesses.services import (
    create_branch,
    create_or_update_category,
    register_business,
    review_business_status,
    review_verification_document,
    submit_business_for_review,
    update_branch,
    update_business_profile,
    upload_verification_document,
)
from apps.permissions.drf_permissions import IsActiveAuthenticated, require_permission
from apps.permissions.services import has_permission
from apps.tenants.context import resolve_tenant_context
from common.responses import success_response


def _get_active_tenant_business(request) -> BusinessProfile:
    tenant = resolve_tenant_context(request, required=True)
    return get_object_or_404(
        BusinessProfile.objects.select_related("tenant", "category", "owner"),
        tenant=tenant,
    )


@extend_schema_view(
    get=extend_schema(tags=["Businesses"], summary="List active business categories"),
    post=extend_schema(
        tags=["Businesses"],
        summary="Create a business category (platform business_categories.manage)",
        request=BusinessCategoryWriteSerializer,
        responses={201: BusinessCategorySerializer},
    ),
)
class BusinessCategoryListCreateView(generics.ListCreateAPIView):
    serializer_class = BusinessCategorySerializer
    filterset_fields = ["is_active"]
    search_fields = ["name", "slug"]
    ordering_fields = ["name", "created_at"]

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsActiveAuthenticated(), require_permission("business_categories.manage")()]

    def get_queryset(self):
        qs = BusinessCategory.objects.all()
        user = self.request.user
        if user.is_authenticated and has_permission(user, "business_categories.manage"):
            return qs
        return qs.filter(is_active=True)

    def create(self, request, *args, **kwargs):
        serializer = BusinessCategoryWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cat = create_or_update_category(actor=request.user, data=serializer.validated_data, request=request)
        return success_response(
            data=BusinessCategorySerializer(cat).data,
            message="Business category created successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class BusinessCategoryDetailView(APIView):
    permission_classes = [IsActiveAuthenticated, require_permission("business_categories.manage")]

    @extend_schema(
        tags=["Businesses"],
        summary="Update a business category",
        request=BusinessCategoryWriteSerializer,
        responses={200: BusinessCategorySerializer},
    )
    def patch(self, request, pk):
        cat = get_object_or_404(BusinessCategory, pk=pk)
        serializer = BusinessCategoryWriteSerializer(cat, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = create_or_update_category(
            actor=request.user, data=serializer.validated_data, category=cat, request=request
        )
        return success_response(
            data=BusinessCategorySerializer(updated).data,
            message="Business category updated successfully.",
        )


class BusinessRegisterView(APIView):
    """Any active authenticated user may register a new business tenant & application."""

    permission_classes = [IsActiveAuthenticated]

    @extend_schema(
        tags=["Businesses"],
        summary="Register a new business application (creates tenant, profile, primary branch)",
        request=BusinessRegisterSerializer,
        responses={201: BusinessProfileSerializer},
    )
    def post(self, request):
        serializer = BusinessRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        submit_now = data.pop("submit_now", False)
        business = register_business(
            owner=request.user,
            data=data,
            submit_now=submit_now,
            request=request,
        )
        return success_response(
            data=BusinessProfileSerializer(business, context={"request": request}).data,
            message=(
                "Business application submitted for review."
                if submit_now
                else "Business registration saved as draft."
            ),
            status_code=status.HTTP_201_CREATED,
        )


class CurrentBusinessProfileView(APIView):
    """View or update the business profile scoped to the verified X-Tenant-ID."""

    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsActiveAuthenticated(), require_permission("business.profile.view", tenant_scoped=True)()]
        return [IsActiveAuthenticated(), require_permission("business.profile.update", tenant_scoped=True)()]

    @extend_schema(
        tags=["Businesses"],
        summary="Get the active tenant's business profile",
        responses={200: BusinessProfileSerializer},
    )
    def get(self, request):
        business = _get_active_tenant_business(request)
        return success_response(
            data=BusinessProfileSerializer(business, context={"request": request}).data,
            message="Business profile retrieved successfully.",
        )

    @extend_schema(
        tags=["Businesses"],
        summary="Update the active tenant's business profile",
        request=BusinessProfileUpdateSerializer,
        responses={200: BusinessProfileSerializer},
    )
    def patch(self, request):
        business = _get_active_tenant_business(request)
        serializer = BusinessProfileUpdateSerializer(business, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_business_profile(
            actor=request.user,
            business=business,
            data=serializer.validated_data,
            request=request,
        )
        return success_response(
            data=BusinessProfileSerializer(updated, context={"request": request}).data,
            message="Business profile updated successfully.",
        )


class CurrentBusinessSubmitView(APIView):
    permission_classes = [
        IsActiveAuthenticated,
        require_permission("business.profile.update", tenant_scoped=True),
    ]

    @extend_schema(
        tags=["Businesses"],
        summary="Submit draft or resubmittable business application for admin review",
        request=BusinessSubmitSerializer,
        responses={200: BusinessProfileSerializer, 409: OpenApiResponse(description="Invalid state transition.")},
    )
    def post(self, request):
        business = _get_active_tenant_business(request)
        serializer = BusinessSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = submit_business_for_review(
            actor=request.user,
            business=business,
            notes=serializer.validated_data.get("notes", ""),
            request=request,
        )
        return success_response(
            data=BusinessProfileSerializer(updated, context={"request": request}).data,
            message="Business application submitted for review.",
        )


@extend_schema_view(
    get=extend_schema(
        tags=["Businesses"],
        summary="List verification documents for the active tenant",
    ),
    post=extend_schema(
        tags=["Businesses"],
        summary="Upload a private verification document for the active tenant",
        request=BusinessDocumentUploadSerializer,
        responses={201: BusinessDocumentSerializer},
    ),
)
class CurrentBusinessDocumentsView(generics.ListCreateAPIView):
    serializer_class = BusinessDocumentSerializer
    parser_classes = [MultiPartParser, FormParser]

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsActiveAuthenticated(), require_permission("business.profile.view", tenant_scoped=True)()]
        return [IsActiveAuthenticated(), require_permission("business.profile.update", tenant_scoped=True)()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return BusinessVerificationDocument.objects.none()
        business = _get_active_tenant_business(self.request)
        return BusinessVerificationDocument.objects.select_related("uploaded_by").filter(
            tenant=business.tenant
        )

    def create(self, request, *args, **kwargs):
        business = _get_active_tenant_business(request)
        serializer = BusinessDocumentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        doc = upload_verification_document(
            actor=request.user,
            business=business,
            document_type=serializer.validated_data["document_type"],
            file_obj=serializer.validated_data["file"],
            request=request,
        )
        return success_response(
            data=BusinessDocumentSerializer(doc).data,
            message="Verification document uploaded successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class BusinessDocumentDownloadView(APIView):
    """Protected download endpoint streaming private evidence files."""

    permission_classes = [IsActiveAuthenticated]

    @extend_schema(
        tags=["Businesses"],
        summary="Download a private verification document (authorized tenant member or platform reviewer)",
        responses={200: OpenApiResponse(description="Binary document stream.")},
    )
    def get(self, request, pk):
        doc = get_object_or_404(BusinessVerificationDocument.objects.select_related("tenant"), pk=pk)
        user = request.user
        allowed = has_permission(user, "businesses.review", tenant_id=None) or has_permission(
            user, "business.profile.view", tenant_id=doc.tenant_id
        )
        if not allowed:
            raise PermissionDenied("You are not authorized to access this verification document.")
        content_type = doc.content_type or mimetypes.guess_type(doc.original_filename)[0] or "application/octet-stream"
        response = FileResponse(doc.file.open("rb"), content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{doc.original_filename}"'
        response["X-Content-Type-Options"] = "nosniff"
        return response


@extend_schema_view(
    get=extend_schema(
        tags=["Businesses"],
        summary="List branches for the active tenant",
    ),
    post=extend_schema(
        tags=["Businesses"],
        summary="Create a branch for the active tenant",
        request=BranchWriteSerializer,
        responses={201: BranchSerializer},
    ),
)
class BranchListCreateView(generics.ListCreateAPIView):
    serializer_class = BranchSerializer
    filterset_fields = ["is_active", "is_primary", "city"]
    search_fields = ["name", "code", "city", "address_line"]
    ordering_fields = ["name", "code", "created_at"]

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsActiveAuthenticated(), require_permission("branches.view", tenant_scoped=True)()]
        return [IsActiveAuthenticated(), require_permission("branches.manage", tenant_scoped=True)()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Branch.objects.none()
        tenant = resolve_tenant_context(self.request, required=True)
        return Branch.objects.filter(tenant=tenant)

    def create(self, request, *args, **kwargs):
        business = _get_active_tenant_business(request)
        serializer = BranchWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        branch = create_branch(
            actor=request.user,
            business=business,
            data=serializer.validated_data,
            request=request,
        )
        return success_response(
            data=BranchSerializer(branch).data,
            message="Branch created successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class BranchDetailView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [IsActiveAuthenticated(), require_permission("branches.view", tenant_scoped=True)()]
        return [IsActiveAuthenticated(), require_permission("branches.manage", tenant_scoped=True)()]

    def _get_branch(self, request, pk) -> Branch:
        tenant = resolve_tenant_context(request, required=True)
        return get_object_or_404(Branch, pk=pk, tenant=tenant)

    @extend_schema(tags=["Businesses"], summary="Retrieve a tenant branch", responses={200: BranchSerializer})
    def get(self, request, pk):
        branch = self._get_branch(request, pk)
        return success_response(data=BranchSerializer(branch).data, message="Branch retrieved successfully.")

    @extend_schema(
        tags=["Businesses"],
        summary="Update a tenant branch",
        request=BranchWriteSerializer,
        responses={200: BranchSerializer},
    )
    def patch(self, request, pk):
        branch = self._get_branch(request, pk)
        serializer = BranchWriteSerializer(branch, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_branch(
            actor=request.user,
            branch=branch,
            data=serializer.validated_data,
            request=request,
        )
        return success_response(data=BranchSerializer(updated).data, message="Branch updated successfully.")


# ---- Platform Admin Verification Endpoints ----

@extend_schema_view(
    get=extend_schema(
        tags=["Businesses"],
        summary="List business applications for platform admin review (businesses.review)",
    )
)
class AdminBusinessListView(generics.ListAPIView):
    serializer_class = BusinessProfileSerializer
    permission_classes = [IsActiveAuthenticated, require_permission("businesses.review")]
    queryset = BusinessProfile.objects.select_related("tenant", "category", "owner").all()
    filterset_fields = ["verification_status", "category", "city"]
    search_fields = ["display_name", "legal_name", "registration_number", "tax_id", "owner__email"]
    ordering_fields = ["created_at", "submitted_at", "display_name"]


class AdminBusinessDetailView(APIView):
    permission_classes = [IsActiveAuthenticated, require_permission("businesses.review")]

    @extend_schema(
        tags=["Businesses"],
        summary="Retrieve full business application, documents, and immutable history",
        responses={200: BusinessProfileSerializer},
    )
    def get(self, request, pk):
        business = get_object_or_404(
            BusinessProfile.objects.select_related("tenant", "category", "owner"),
            pk=pk,
        )
        docs = BusinessVerificationDocument.objects.select_related("uploaded_by").filter(business=business)
        history = BusinessVerificationHistory.objects.filter(business=business)
        return success_response(
            data={
                "business": BusinessProfileSerializer(business, context={"request": request}).data,
                "documents": BusinessDocumentSerializer(docs, many=True).data,
                "history": BusinessVerificationHistorySerializer(history, many=True).data,
            },
            message="Business application retrieved successfully.",
        )


class AdminBusinessReviewActionView(APIView):
    permission_classes = [IsActiveAuthenticated]

    @extend_schema(
        tags=["Businesses"],
        summary="Transition a business verification status (approve/reject/more_info/suspend/reactivate)",
        request=BusinessReviewActionSerializer,
        responses={200: BusinessProfileSerializer},
    )
    def post(self, request, pk):
        business = get_object_or_404(BusinessProfile.objects.select_related("tenant"), pk=pk)
        serializer = BusinessReviewActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target_status = serializer.validated_data["status"]

        if target_status == VerificationStatus.SUSPENDED or (
            business.verification_status == VerificationStatus.SUSPENDED
            and target_status == VerificationStatus.APPROVED
        ):
            required_perm = "businesses.suspend"
        elif target_status == VerificationStatus.UNDER_REVIEW:
            required_perm = "businesses.review"
        else:
            required_perm = "businesses.approve"

        if not has_permission(request.user, required_perm, tenant_id=None):
            raise PermissionDenied(f"Permission '{required_perm}' is required for this transition.")

        updated = review_business_status(
            actor=request.user,
            business=business,
            target_status=target_status,
            notes=serializer.validated_data.get("notes", ""),
            request=request,
        )
        return success_response(
            data=BusinessProfileSerializer(updated, context={"request": request}).data,
            message=f"Business status updated to '{updated.verification_status}'.",
        )


class AdminDocumentReviewView(APIView):
    permission_classes = [IsActiveAuthenticated, require_permission("businesses.approve")]

    @extend_schema(
        tags=["Businesses"],
        summary="Verify or reject a business verification document",
        request=BusinessDocumentReviewSerializer,
        responses={200: BusinessDocumentSerializer},
    )
    def post(self, request, pk):
        doc = get_object_or_404(BusinessVerificationDocument.objects.select_related("tenant"), pk=pk)
        serializer = BusinessDocumentReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = review_verification_document(
            actor=request.user,
            doc=doc,
            status=serializer.validated_data["status"],
            review_notes=serializer.validated_data.get("review_notes", ""),
            request=request,
        )
        return success_response(
            data=BusinessDocumentSerializer(updated).data,
            message="Document review recorded.",
        )


@extend_schema_view(
    get=extend_schema(
        tags=["Businesses"],
        summary="List verification status history for the active tenant",
    )
)
class CurrentBusinessHistoryView(generics.ListAPIView):
    serializer_class = BusinessVerificationHistorySerializer
    permission_classes = [
        IsActiveAuthenticated,
        require_permission("business.profile.view", tenant_scoped=True),
    ]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return BusinessVerificationHistory.objects.none()
        business = _get_active_tenant_business(self.request)
        return BusinessVerificationHistory.objects.filter(business=business)
