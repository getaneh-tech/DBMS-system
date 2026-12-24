from rest_framework import serializers

from apps.customers.models import CustomerAddress, CustomerProfile


class CustomerProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)
    phone_number = serializers.CharField(source="user.phone_number", read_only=True)

    class Meta:
        model = CustomerProfile
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "default_shipping_city",
            "preferred_currency",
            "marketing_opt_in",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "email", "first_name", "last_name", "phone_number", "created_at", "updated_at"]


class CustomerProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerProfile
        fields = ["default_shipping_city", "preferred_currency", "marketing_opt_in"]


class CustomerAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerAddress
        fields = [
            "id",
            "label",
            "recipient_name",
            "phone_number",
            "region",
            "city",
            "subcity",
            "address_line",
            "delivery_notes",
            "is_default",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class CustomerAddressWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerAddress
        fields = [
            "label",
            "recipient_name",
            "phone_number",
            "region",
            "city",
            "subcity",
            "address_line",
            "delivery_notes",
            "is_default",
        ]
