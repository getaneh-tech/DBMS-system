"""Provider-independent payment adapter interface and HMAC signature verification."""
import hashlib
import hmac
import json
from abc import ABC, abstractmethod

from django.conf import settings


class PaymentProviderAdapter(ABC):
    provider_code: str

    @abstractmethod
    def build_initiation_details(self, *, payment) -> dict:
        """Return safe non-sensitive initiation metadata/instructions."""

    def verify_webhook_signature(self, *, raw_body: bytes, signature_header: str) -> bool:
        secret = getattr(settings, "PAYMENT_WEBHOOK_SECRET", "") or settings.SECRET_KEY
        if not signature_header:
            return False
        expected = hmac.new(
            secret.encode("utf-8"),
            raw_body,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature_header.strip())


class CashOnDeliveryAdapter(PaymentProviderAdapter):
    provider_code = "cash_on_delivery"

    def build_initiation_details(self, *, payment) -> dict:
        return {
            "instructions": (
                f"Pay {payment.amount} {payment.currency} upon delivery. "
                "Order remains pending payment verification until confirmed."
            ),
            "provider_reference": f"COD-{str(payment.id)[:8].upper()}",
        }


class BankTransferAdapter(PaymentProviderAdapter):
    provider_code = "bank_transfer"

    def build_initiation_details(self, *, payment) -> dict:
        ref = f"BT-{str(payment.id)[:8].upper()}"
        return {
            "instructions": (
                f"Transfer {payment.amount} {payment.currency} using reference {ref}. "
                "An administrator will verify the transfer."
            ),
            "provider_reference": ref,
        }


class ExternalSandboxAdapter(PaymentProviderAdapter):
    provider_code = "provider_sandbox"

    def build_initiation_details(self, *, payment) -> dict:
        ref = f"GW-{str(payment.id)[:10].upper()}"
        return {
            "instructions": (
                "Awaiting verified payment provider webhook callback. "
                "Client-side redirects never mark orders as paid."
            ),
            "provider_reference": ref,
        }


_ADAPTERS: dict[str, PaymentProviderAdapter] = {
    "cash_on_delivery": CashOnDeliveryAdapter(),
    "bank_transfer": BankTransferAdapter(),
    "provider_sandbox": ExternalSandboxAdapter(),
}


def get_payment_adapter(provider: str) -> PaymentProviderAdapter:
    adapter = _ADAPTERS.get(provider)
    if adapter is None:
        raise ValueError(f"Unsupported payment provider: {provider}")
    return adapter


def sign_webhook_payload(payload: dict) -> str:
    """Helper for tests/internal tooling to generate valid HMAC-SHA256 webhook signatures."""
    secret = getattr(settings, "PAYMENT_WEBHOOK_SECRET", "") or settings.SECRET_KEY
    raw_body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
