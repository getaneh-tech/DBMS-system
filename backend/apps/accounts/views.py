"""User management API views."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.serializers import (
    UserProfileUpdateSerializer,
    UserSerializer,
    UserSuspendSerializer,
)
from apps.accounts.services import activate_user, suspend_user, update_user_profile
from apps.permissions.drf_permissions import IsActiveAuthenticated, require_permission
from apps.permissions.services import has_permission
from common.responses import error_response, success_response


@extend_schema(tags=["Users"], summary="List users (requires users.view)")
class UserListView(generics.ListAPIView):
    """List users (requires `users.view` permission)."""

    serializer_class = UserSerializer
    permission_classes = [IsActiveAuthenticated, require_permission("users.view")]
    queryset = User.objects.all()
    filterset_fields = ["account_status", "is_email_verified", "is_active"]
    search_fields = ["email", "first_name", "last_name", "phone_number"]
    ordering_fields = ["created_at", "date_joined", "email"]


class UserDetailView(APIView):
    """Retrieve a user profile (self or authorized via `users.view`)."""

    permission_classes = [IsActiveAuthenticated]

    @extend_schema(
        tags=["Users"],
        summary="Retrieve user profile (self or users.view)",
        responses={
            200: UserSerializer,
            403: OpenApiResponse(description="Forbidden."),
            404: OpenApiResponse(description="Not found."),
        },
    )
    def get(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user.id != request.user.id and not has_permission(request.user, "users.view"):
            raise PermissionDenied("You are not authorized to view this user profile.")
        serializer = UserSerializer(user, context={"request": request})
        return success_response(data=serializer.data, message="User retrieved successfully.")


class CurrentUserProfileUpdateView(APIView):
    """Allow the authenticated user to update their own safe profile fields."""

    permission_classes = [IsActiveAuthenticated]

    @extend_schema(
        tags=["Users"],
        summary="Update current user's profile",
        request=UserProfileUpdateSerializer,
        responses={200: UserSerializer},
    )
    def patch(self, request):
        serializer = UserProfileUpdateSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        updated = update_user_profile(request.user, serializer.validated_data)
        return success_response(
            data=UserSerializer(updated, context={"request": request}).data,
            message="Profile updated successfully.",
        )


class UserSuspendView(APIView):
    """Suspend a user account (requires `users.update`)."""

    permission_classes = [IsActiveAuthenticated, require_permission("users.update")]

    @extend_schema(
        tags=["Users"],
        summary="Suspend a user account and revoke all active sessions",
        request=UserSuspendSerializer,
        responses={200: UserSerializer, 400: OpenApiResponse(description="Self-suspension blocked.")},
    )
    def post(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        if target.id == request.user.id:
            return error_response(
                message="You cannot suspend your own account.",
                errors={"detail": ["Self-suspension is not allowed."]},
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        serializer = UserSuspendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = suspend_user(
            actor=request.user,
            target_user=target,
            reason=serializer.validated_data.get("reason", ""),
            request=request,
        )
        return success_response(
            data=UserSerializer(updated, context={"request": request}).data,
            message="User account suspended successfully.",
        )


class UserActivateView(APIView):
    """Activate or reactivate a user account (requires `users.update`)."""

    permission_classes = [IsActiveAuthenticated, require_permission("users.update")]

    @extend_schema(
        tags=["Users"],
        summary="Activate or reactivate a user account",
        request=None,
        responses={200: UserSerializer},
    )
    def post(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        updated = activate_user(actor=request.user, target_user=target, request=request)
        return success_response(
            data=UserSerializer(updated, context={"request": request}).data,
            message="User account activated successfully.",
        )
