"""Centralized DRF exception handler producing consistent error envelopes."""
import logging

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    NotAuthenticated,
    PermissionDenied,
    Throttled,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class ConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Resource conflict."
    default_code = "conflict"


class ServiceUnavailableError(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Service temporarily unavailable."
    default_code = "service_unavailable"


def _default_message_for_exception(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return "Validation failed."
    if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        return str(exc.detail) if isinstance(getattr(exc, "detail", None), str) else "Authentication required."
    if isinstance(exc, PermissionDenied):
        return str(exc.detail) if isinstance(getattr(exc, "detail", None), str) else "You do not have permission to perform this action."
    if isinstance(exc, Throttled):
        return "Too many requests. Please try again later."
    detail = getattr(exc, "detail", None)
    if isinstance(detail, str):
        return detail
    return "Request failed."


def custom_exception_handler(exc: Exception, context: dict) -> Response:
    if isinstance(exc, DjangoValidationError):
        exc = ValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages)
    elif isinstance(exc, DjangoPermissionDenied):
        exc = PermissionDenied(str(exc) or "Permission denied.")

    response = exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled API exception in view %s", context.get("view"))
        return Response(
            {
                "success": False,
                "message": "An unexpected error occurred.",
                "errors": {},
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    errors = response.data
    if isinstance(errors, dict) and "detail" in errors and len(errors) == 1:
        errors = {"detail": [str(errors["detail"])]}
    elif isinstance(errors, list):
        errors = {"non_field_errors": [str(item) for item in errors]}

    response.data = {
        "success": False,
        "message": _default_message_for_exception(exc),
        "errors": errors,
    }
    return response
