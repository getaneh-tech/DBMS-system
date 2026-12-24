"""Customer marketplace profile and address services enforcing strict user ownership."""
from django.db import transaction

from apps.accounts.models import User
from apps.audit.services import log_event
from apps.customers.models import CustomerAddress, CustomerProfile


def get_or_create_customer_profile(user: User) -> CustomerProfile:
    profile, _ = CustomerProfile.objects.get_or_create(user=user)
    return profile


@transaction.atomic
def update_customer_profile(*, user: User, data: dict, request=None) -> CustomerProfile:
    profile = get_or_create_customer_profile(user)
    updated_fields: list[str] = []
    for field in ("default_shipping_city", "preferred_currency", "marketing_opt_in"):
        if field in data:
            val = data[field]
            setattr(profile, field, val.strip() if isinstance(val, str) else val)
            updated_fields.append(field)
    if updated_fields:
        updated_fields.append("updated_at")
        profile.save(update_fields=updated_fields)
        log_event(
            action="customer.profile_updated",
            resource_type="customer_profile",
            resource_id=str(profile.id),
            actor=user,
            outcome="success",
            request=request,
        )
    return profile


@transaction.atomic
def create_customer_address(*, user: User, data: dict, request=None) -> CustomerAddress:
    is_default = bool(data.get("is_default", False))
    if not CustomerAddress.objects.filter(user=user).exists():
        is_default = True
    if is_default:
        CustomerAddress.objects.filter(user=user, is_default=True).update(is_default=False)

    addr = CustomerAddress.objects.create(
        user=user,
        label=data.get("label", "Home").strip() or "Home",
        recipient_name=data["recipient_name"].strip(),
        phone_number=data["phone_number"].strip(),
        region=data.get("region", "").strip(),
        city=data["city"].strip(),
        subcity=data.get("subcity", "").strip(),
        address_line=data["address_line"].strip(),
        delivery_notes=data.get("delivery_notes", "").strip(),
        is_default=is_default,
    )
    log_event(
        action="customer.address_created",
        resource_type="customer_address",
        resource_id=str(addr.id),
        actor=user,
        outcome="success",
        request=request,
    )
    return addr


@transaction.atomic
def update_customer_address(*, user: User, address: CustomerAddress, data: dict, request=None) -> CustomerAddress:
    if data.get("is_default") is True and not address.is_default:
        CustomerAddress.objects.filter(user=user, is_default=True).exclude(pk=address.pk).update(
            is_default=False
        )
        address.is_default = True

    for field in (
        "label",
        "recipient_name",
        "phone_number",
        "region",
        "city",
        "subcity",
        "address_line",
        "delivery_notes",
    ):
        if field in data:
            val = data[field]
            setattr(address, field, val.strip() if isinstance(val, str) else val)
    address.save()
    log_event(
        action="customer.address_updated",
        resource_type="customer_address",
        resource_id=str(address.id),
        actor=user,
        outcome="success",
        request=request,
    )
    return address


@transaction.atomic
def delete_customer_address(*, user: User, address: CustomerAddress, request=None) -> None:
    was_default = address.is_default
    addr_id = str(address.id)
    address.delete()
    if was_default:
        next_addr = CustomerAddress.objects.filter(user=user).first()
        if next_addr is not None:
            next_addr.is_default = True
            next_addr.save(update_fields=["is_default"])
    log_event(
        action="customer.address_deleted",
        resource_type="customer_address",
        resource_id=addr_id,
        actor=user,
        outcome="success",
        request=request,
    )
