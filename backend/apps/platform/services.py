"""Platform analytics, settings, dispute, commission, and subscription services."""
import secrets
from datetime import date, timedelta
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.accounts.models import AccountStatus, User
from apps.audit.models import AuditLog, AuditOutcome
from apps.audit.services import log_event
from apps.businesses.models import BusinessProfile, VerificationStatus
from apps.orders.models import Order, OrderPaymentStatus, SellerOrder, SellerOrderStatus
from apps.payments.models import Payment, PaymentStatus
from apps.platform.models import (
    BusinessSubscription,
    CommissionRecord,
    CommissionRule,
    CommissionStatus,
    DisputeStatus,
    PlatformDispute,
    PlatformSetting,
    SubscriptionPlan,
    SubscriptionStatus,
)
from apps.products.models import Product, ProductStatus
from apps.returns.models import Refund, RefundStatus
from apps.tenants.models import Tenant, TenantStatus


def get_or_create_platform_settings() -> PlatformSetting:
    obj, _ = PlatformSetting.objects.get_or_create(singleton_key="default")
    return obj


@transaction.atomic
def update_platform_settings(*, data: dict, actor) -> PlatformSetting:
    setting = PlatformSetting.objects.select_for_update(of=("self",)).get(
        id=get_or_create_platform_settings().id
    )
    changed_fields = []
    for field in (
        "platform_name",
        "support_email",
        "default_currency",
        "default_country",
        "default_tax_rate_percent",
        "allow_customer_registrations",
        "allow_business_registrations",
        "maintenance_mode",
    ):
        if field in data:
            setattr(setting, field, data[field])
            changed_fields.append(field)

    setting.updated_by = actor
    setting.save()
    log_event(
        action="platform.settings.updated",
        resource_type="platform_setting",
        resource_id=str(setting.id),
        actor=actor,
        metadata={"changed_fields": changed_fields},
    )
    return setting


@transaction.atomic
def open_dispute(
    *,
    opened_by,
    subject: str,
    description: str,
    tenant=None,
    seller_order=None,
) -> PlatformDispute:
    ref = f"DSP-{timezone.now().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    dispute = PlatformDispute.objects.create(
        reference_number=ref,
        opened_by=opened_by,
        tenant=tenant or (seller_order.tenant if seller_order else None),
        seller_order=seller_order,
        subject=subject.strip()[:180],
        description=description.strip(),
    )
    log_event(
        action="platform.dispute.opened",
        resource_type="platform_dispute",
        resource_id=str(dispute.id),
        actor=opened_by,
        tenant=dispute.tenant,
        metadata={"reference_number": dispute.reference_number, "subject": dispute.subject},
    )
    return dispute


@transaction.atomic
def resolve_dispute(
    *,
    dispute: PlatformDispute,
    new_status: str,
    resolution_notes: str,
    actor,
) -> PlatformDispute:
    locked = PlatformDispute.objects.select_for_update(of=("self",)).get(id=dispute.id)
    if new_status not in DisputeStatus.values:
        raise ValidationError({"status": "Invalid dispute status."})
    if locked.status in (DisputeStatus.RESOLVED, DisputeStatus.DISMISSED):
        raise ValidationError({"status": f"Dispute is already finalized ({locked.status})."})

    locked.status = new_status
    locked.resolution_notes = (resolution_notes or "").strip()
    if new_status in (DisputeStatus.RESOLVED, DisputeStatus.DISMISSED):
        locked.resolved_by = actor
        locked.resolved_at = timezone.now()
    locked.save()

    log_event(
        action=f"platform.dispute.{new_status}",
        resource_type="platform_dispute",
        resource_id=str(locked.id),
        actor=actor,
        tenant=locked.tenant,
        metadata={"reference_number": locked.reference_number, "status": new_status},
    )
    return locked


@transaction.atomic
def create_commission_rule(
    *,
    name: str,
    rate_percent: Decimal,
    category=None,
    is_active: bool = True,
    actor=None,
) -> CommissionRule:
    if is_active:
        CommissionRule.objects.filter(category=category, is_active=True).update(is_active=False)

    rule = CommissionRule.objects.create(
        name=name.strip(),
        category=category,
        rate_percent=Decimal(rate_percent).quantize(Decimal("0.01")),
        is_active=is_active,
        created_by=actor,
    )
    log_event(
        action="platform.commission_rule.created",
        resource_type="commission_rule",
        resource_id=str(rule.id),
        actor=actor,
        metadata={
            "name": rule.name,
            "rate_percent": str(rule.rate_percent),
            "category_id": str(category.id) if category else None,
        },
    )
    return rule


def _resolve_active_commission_rule(seller_order: SellerOrder) -> CommissionRule | None:
    if seller_order.business_id and seller_order.business.category_id:
        cat_rule = (
            CommissionRule.objects.filter(
                category_id=seller_order.business.category_id, is_active=True
            )
            .order_by("-created_at")
            .first()
        )
        if cat_rule is not None:
            return cat_rule
    return (
        CommissionRule.objects.filter(category__isnull=True, is_active=True)
        .order_by("-created_at")
        .first()
    )


@transaction.atomic
def record_commission_for_seller_order(
    *,
    seller_order: SellerOrder,
    actor=None,
) -> CommissionRecord | None:
    """Idempotently compute and store historical CommissionRecord for a paid SellerOrder."""
    if seller_order.status in (SellerOrderStatus.CANCELLED, SellerOrderStatus.REJECTED):
        return None
    existing = CommissionRecord.objects.filter(seller_order=seller_order).first()
    if existing is not None:
        return existing

    rule = _resolve_active_commission_rule(seller_order)
    rate = rule.rate_percent if rule is not None else Decimal("0.00")
    gross = Decimal(seller_order.subtotal_amount).quantize(Decimal("0.01"))
    commission_amt = ((gross * rate) / Decimal("100.00")).quantize(Decimal("0.01"))
    seller_net = max(Decimal("0.00"), (gross - commission_amt).quantize(Decimal("0.01")))

    try:
        record = CommissionRecord.objects.create(
            seller_order=seller_order,
            tenant=seller_order.tenant,
            commission_rule=rule,
            applied_rate_percent=rate,
            gross_amount=gross,
            commission_amount=commission_amt,
            seller_net_amount=seller_net,
            currency=seller_order.order.currency,
            status=CommissionStatus.EARNED,
        )
    except IntegrityError:
        return CommissionRecord.objects.get(seller_order=seller_order)

    log_event(
        action="platform.commission.recorded",
        resource_type="commission_record",
        resource_id=str(record.id),
        actor=actor,
        tenant=seller_order.tenant,
        metadata={
            "seller_order_number": seller_order.order_number,
            "applied_rate_percent": str(rate),
            "commission_amount": str(commission_amt),
        },
    )
    return record


@transaction.atomic
def reverse_commission_for_seller_order(
    *,
    seller_order: SellerOrder,
    reason: str,
    actor=None,
) -> CommissionRecord | None:
    record = CommissionRecord.objects.select_for_update(of=("self",)).filter(
        seller_order=seller_order
    ).first()
    if record is None or record.status == CommissionStatus.REVERSED:
        return record
    if record.status == CommissionStatus.SETTLED:
        return record

    record.status = CommissionStatus.REVERSED
    record.reversed_reason = (reason or "Order cancelled or refunded")[:255]
    record.save(update_fields=["status", "reversed_reason", "updated_at"])
    log_event(
        action="platform.commission.reversed",
        resource_type="commission_record",
        resource_id=str(record.id),
        actor=actor,
        tenant=record.tenant,
        metadata={"seller_order_number": seller_order.order_number, "reason": record.reversed_reason},
    )
    return record


@transaction.atomic
def settle_commission_record(*, record: CommissionRecord, actor) -> CommissionRecord:
    locked = CommissionRecord.objects.select_for_update(of=("self",)).get(id=record.id)
    if locked.status != CommissionStatus.EARNED:
        raise ValidationError(
            {"status": f"Only earned commissions can be settled (current: {locked.status})."}
        )
    locked.status = CommissionStatus.SETTLED
    locked.settled_at = timezone.now()
    locked.save(update_fields=["status", "settled_at", "updated_at"])
    log_event(
        action="platform.commission.settled",
        resource_type="commission_record",
        resource_id=str(locked.id),
        actor=actor,
        tenant=locked.tenant,
        metadata={"commission_amount": str(locked.commission_amount)},
    )
    return locked


@transaction.atomic
def assign_business_subscription(
    *,
    tenant: Tenant,
    plan: SubscriptionPlan,
    status: str,
    actor,
) -> BusinessSubscription:
    if status not in SubscriptionStatus.values:
        raise ValidationError({"status": "Invalid subscription status."})
    now = timezone.now()
    trial_end = now + timedelta(days=plan.trial_days) if status == SubscriptionStatus.TRIAL else None
    period_end = now + timedelta(days=30) if status in (SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIAL) else None
    cancelled_at = now if status == SubscriptionStatus.CANCELLED else None

    sub, _ = BusinessSubscription.objects.update_or_create(
        tenant=tenant,
        defaults={
            "plan": plan,
            "status": status,
            "trial_ends_at": trial_end,
            "current_period_end": period_end,
            "cancelled_at": cancelled_at,
            "updated_by": actor,
        },
    )
    log_event(
        action="platform.subscription.assigned",
        resource_type="business_subscription",
        resource_id=str(sub.id),
        actor=actor,
        tenant=tenant,
        metadata={"plan_code": plan.code, "status": status},
    )
    return sub


def build_platform_analytics(
    *,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    """Compute platform-wide KPIs with strict separation of paid vs pending/refunded figures."""
    orders_qs = Order.objects.all()
    payments_qs = Payment.objects.all()
    refunds_qs = Refund.objects.all()
    commissions_qs = CommissionRecord.objects.all()
    disputes_qs = PlatformDispute.objects.all()
    audit_qs = AuditLog.objects.all()

    if start_date:
        orders_qs = orders_qs.filter(created_at__date__gte=start_date)
        payments_qs = payments_qs.filter(created_at__date__gte=start_date)
        refunds_qs = refunds_qs.filter(created_at__date__gte=start_date)
        commissions_qs = commissions_qs.filter(created_at__date__gte=start_date)
        disputes_qs = disputes_qs.filter(created_at__date__gte=start_date)
        audit_qs = audit_qs.filter(created_at__date__gte=start_date)
    if end_date:
        orders_qs = orders_qs.filter(created_at__date__lte=end_date)
        payments_qs = payments_qs.filter(created_at__date__lte=end_date)
        refunds_qs = refunds_qs.filter(created_at__date__lte=end_date)
        commissions_qs = commissions_qs.filter(created_at__date__lte=end_date)
        disputes_qs = disputes_qs.filter(created_at__date__lte=end_date)
        audit_qs = audit_qs.filter(created_at__date__lte=end_date)

    recorded_order_totals = Decimal(
        orders_qs.exclude(payment_status=OrderPaymentStatus.CANCELLED).aggregate(
            total=Coalesce(Sum("total_amount"), Decimal("0.00"))
        )["total"]
    ).quantize(Decimal("0.01"))

    paid_gmv = Decimal(
        orders_qs.filter(payment_status=OrderPaymentStatus.PAID).aggregate(
            total=Coalesce(Sum("total_amount"), Decimal("0.00"))
        )["total"]
    ).quantize(Decimal("0.01"))

    succeeded_payments_total = Decimal(
        payments_qs.filter(status=PaymentStatus.SUCCEEDED).aggregate(
            total=Coalesce(Sum("amount"), Decimal("0.00"))
        )["total"]
    ).quantize(Decimal("0.01"))

    pending_payments_total = Decimal(
        payments_qs.filter(status=PaymentStatus.PENDING).aggregate(
            total=Coalesce(Sum("amount"), Decimal("0.00"))
        )["total"]
    ).quantize(Decimal("0.01"))

    refunded_amount_total = Decimal(
        refunds_qs.filter(status=RefundStatus.COMPLETED).aggregate(
            total=Coalesce(Sum("amount"), Decimal("0.00"))
        )["total"]
    ).quantize(Decimal("0.01"))

    commission_earned_total = Decimal(
        commissions_qs.filter(
            status__in=[CommissionStatus.EARNED, CommissionStatus.SETTLED]
        ).aggregate(total=Coalesce(Sum("commission_amount"), Decimal("0.00")))["total"]
    ).quantize(Decimal("0.01"))

    return {
        "currency": "ETB",
        "period": {
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
        },
        "users": {
            "total": User.objects.count(),
            "active": User.objects.filter(account_status=AccountStatus.ACTIVE).count(),
            "suspended": User.objects.filter(account_status=AccountStatus.SUSPENDED).count(),
        },
        "businesses": {
            "total_tenants": Tenant.objects.count(),
            "active_tenants": Tenant.objects.filter(status=TenantStatus.ACTIVE).count(),
            "inactive_tenants": Tenant.objects.exclude(status=TenantStatus.ACTIVE).count(),
            "pending_verification": BusinessProfile.objects.filter(
                verification_status__in=[
                    VerificationStatus.SUBMITTED,
                    VerificationStatus.UNDER_REVIEW,
                ]
            ).count(),
            "approved": BusinessProfile.objects.filter(
                verification_status=VerificationStatus.APPROVED
            ).count(),
            "suspended": BusinessProfile.objects.filter(
                verification_status=VerificationStatus.SUSPENDED
            ).count(),
        },
        "marketplace": {
            "published_products": Product.objects.filter(
                status=ProductStatus.PUBLISHED, is_visible=True, is_moderated_hidden=False
            ).count(),
            "total_orders": orders_qs.count(),
            "paid_orders": orders_qs.filter(payment_status=OrderPaymentStatus.PAID).count(),
            "pending_orders": orders_qs.filter(payment_status=OrderPaymentStatus.PENDING).count(),
            "recorded_order_totals": str(recorded_order_totals),
            "paid_gmv": str(paid_gmv),
            "succeeded_payments_total": str(succeeded_payments_total),
            "pending_payments_total": str(pending_payments_total),
            "refunded_amount_total": str(refunded_amount_total),
            "commission_earned_total": str(commission_earned_total),
        },
        "subscriptions": {
            "total_plans": SubscriptionPlan.objects.filter(is_active=True).count(),
            "active_subscriptions": BusinessSubscription.objects.filter(
                status__in=[SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIAL]
            ).count(),
        },
        "governance": {
            "open_disputes": disputes_qs.filter(
                status__in=[DisputeStatus.OPEN, DisputeStatus.UNDER_REVIEW]
            ).count(),
            "security_alerts_total": audit_qs.filter(
                outcome__in=[AuditOutcome.DENIED, AuditOutcome.FAILURE]
            ).count(),
        },
    }
