from rest_framework import serializers

from apps.permissions.models import (
    DirectUserPermission,
    Permission,
    PermissionEffect,
    Role,
    UserRoleAssignment,
)


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "code", "name", "description", "scope", "created_at"]
        read_only_fields = ["id", "created_at"]


class RoleSerializer(serializers.ModelSerializer):
    permissions = PermissionSerializer(many=True, read_only=True)
    permission_codes = serializers.ListField(
        child=serializers.CharField(),
        write_only=True,
        required=False,
    )

    class Meta:
        model = Role
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "scope",
            "is_system",
            "permissions",
            "permission_codes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "is_system", "created_at", "updated_at"]

    def create(self, validated_data):
        codes = validated_data.pop("permission_codes", [])
        role = Role.objects.create(**validated_data)
        if codes:
            perms = Permission.objects.filter(code__in=codes)
            role.permissions.set(perms)
        return role


class RoleAssignmentInputSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    role_id = serializers.UUIDField()
    tenant_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class UserRoleAssignmentSerializer(serializers.ModelSerializer):
    role_slug = serializers.CharField(source="role.slug", read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True)

    class Meta:
        model = UserRoleAssignment
        fields = ["id", "user", "role", "role_slug", "role_name", "tenant", "is_active", "created_at"]
        read_only_fields = fields


class DirectPermissionInputSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    permission_code = serializers.CharField()
    effect = serializers.ChoiceField(choices=PermissionEffect.choices, default=PermissionEffect.ALLOW)
    tenant_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class DirectUserPermissionSerializer(serializers.ModelSerializer):
    permission_code = serializers.CharField(source="permission.code", read_only=True)

    class Meta:
        model = DirectUserPermission
        fields = ["id", "user", "permission", "permission_code", "tenant", "effect", "created_at"]
        read_only_fields = fields
