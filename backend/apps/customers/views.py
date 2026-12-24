"""API views for customer marketplace profile and saved delivery addresses."""
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics, status
from rest_framework.views import APIView

from apps.customers.models import CustomerAddress
from apps.customers.serializers import (
    CustomerAddressSerializer,
    CustomerAddressWriteSerializer,
    CustomerProfileSerializer,
    CustomerProfileUpdateSerializer,
)
from apps.customers.services import (
    create_customer_address,
    delete_customer_address,
    get_or_create_customer_profile,
    update_customer_address,
    update_customer_profile,
)
from apps.permissions.drf_permissions import IsActiveAuthenticated
from common.responses import success_response


class CurrentCustomerProfileView(APIView):
    permission_classes = [IsActiveAuthenticated]

    @extend_schema(
        tags=["Customers"],
        summary="Get the authenticated customer's marketplace profile",
        responses={200: CustomerProfileSerializer},
    )
    def get(self, request):
        profile = get_or_create_customer_profile(request.user)
        return success_response(
            data=CustomerProfileSerializer(profile).data,
            message="Customer profile retrieved successfully.",
        )

    @extend_schema(
        tags=["Customers"],
        summary="Update the authenticated customer's marketplace preferences",
        request=CustomerProfileUpdateSerializer,
        responses={200: CustomerProfileSerializer},
    )
    def patch(self, request):
        serializer = CustomerProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_customer_profile(
            user=request.user,
            data=serializer.validated_data,
            request=request,
        )
        return success_response(
            data=CustomerProfileSerializer(updated).data,
            message="Customer profile updated successfully.",
        )


@extend_schema_view(
    get=extend_schema(tags=["Customers"], summary="List current customer's saved delivery addresses"),
    post=extend_schema(
        tags=["Customers"],
        summary="Add a delivery address for the current customer",
        request=CustomerAddressWriteSerializer,
        responses={201: CustomerAddressSerializer},
    ),
)
class CustomerAddressListCreateView(generics.ListCreateAPIView):
    serializer_class = CustomerAddressSerializer
    permission_classes = [IsActiveAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return CustomerAddress.objects.none()
        return CustomerAddress.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = CustomerAddressWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        addr = create_customer_address(
            user=request.user,
            data=serializer.validated_data,
            request=request,
        )
        return success_response(
            data=CustomerAddressSerializer(addr).data,
            message="Delivery address saved successfully.",
            status_code=status.HTTP_201_CREATED,
        )


class CustomerAddressDetailView(APIView):
    permission_classes = [IsActiveAuthenticated]

    def _get_own_address(self, request, pk) -> CustomerAddress:
        return get_object_or_404(CustomerAddress, pk=pk, user=request.user)

    @extend_schema(tags=["Customers"], summary="Retrieve own delivery address", responses={200: CustomerAddressSerializer})
    def get(self, request, pk):
        addr = self._get_own_address(request, pk)
        return success_response(
            data=CustomerAddressSerializer(addr).data,
            message="Address retrieved successfully.",
        )

    @extend_schema(
        tags=["Customers"],
        summary="Update own delivery address",
        request=CustomerAddressWriteSerializer,
        responses={200: CustomerAddressSerializer},
    )
    def patch(self, request, pk):
        addr = self._get_own_address(request, pk)
        serializer = CustomerAddressWriteSerializer(addr, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = update_customer_address(
            user=request.user,
            address=addr,
            data=serializer.validated_data,
            request=request,
        )
        return success_response(
            data=CustomerAddressSerializer(updated).data,
            message="Address updated successfully.",
        )

    @extend_schema(
        tags=["Customers"],
        summary="Delete own delivery address",
        responses={200: OpenApiResponse(description="Address deleted.")},
    )
    def delete(self, request, pk):
        addr = self._get_own_address(request, pk)
        delete_customer_address(user=request.user, address=addr, request=request)
        return success_response(data={}, message="Address deleted successfully.")
