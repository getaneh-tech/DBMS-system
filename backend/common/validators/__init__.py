"""Reusable validators for phone numbers, safe images, and verification documents."""
import os
import re
import uuid

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

PHONE_REGEX = re.compile(r"^\+?[0-9]{7,15}$")
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_PROFILE_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_PRODUCT_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB

ALLOWED_DOCUMENT_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_DOCUMENT_CONTENT_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
}
MAX_DOCUMENT_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_phone_number(value: str) -> None:
    if not value:
        return
    normalized = value.replace(" ", "").replace("-", "")
    if not PHONE_REGEX.match(normalized):
        raise ValidationError("Enter a valid phone number (7–15 digits, optional leading '+').")


def validate_profile_image(file_obj) -> None:
    if file_obj is None:
        return
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError("Unsupported image format. Allowed: JPG, JPEG, PNG, WEBP.")
    content_type = getattr(file_obj, "content_type", None)
    if content_type and content_type.lower() not in ALLOWED_IMAGE_CONTENT_TYPES:
        raise ValidationError("Unsupported image MIME type.")
    if file_obj.size > MAX_PROFILE_IMAGE_BYTES:
        raise ValidationError("Profile image must be 2 MB or smaller.")


def validate_verification_document(file_obj) -> None:
    if file_obj is None:
        return
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValidationError("Unsupported document format. Allowed: PDF, JPG, JPEG, PNG, WEBP.")
    content_type = getattr(file_obj, "content_type", None)
    if content_type and content_type.lower() not in ALLOWED_DOCUMENT_CONTENT_TYPES:
        raise ValidationError("Unsupported document MIME type.")
    if file_obj.size > MAX_DOCUMENT_BYTES:
        raise ValidationError("Verification document must be 5 MB or smaller.")


def profile_image_upload_path(_instance, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    safe_ext = ext if ext in ALLOWED_IMAGE_EXTENSIONS else ".png"
    return f"profiles/{uuid.uuid4().hex}{safe_ext}"


def business_logo_upload_path(_instance, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    safe_ext = ext if ext in ALLOWED_IMAGE_EXTENSIONS else ".png"
    return f"business_logos/{uuid.uuid4().hex}{safe_ext}"


def verification_document_upload_path(instance, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    safe_ext = ext if ext in ALLOWED_DOCUMENT_EXTENSIONS else ".pdf"
    tenant_segment = str(getattr(instance, "tenant_id", "unknown"))
    return f"verification_docs/{tenant_segment}/{uuid.uuid4().hex}{safe_ext}"


def validate_product_image(file_obj) -> None:
    """Validate product/category image extension, MIME type, size, and actual image bytes."""
    if file_obj is None:
        return
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError("Unsupported image format. Allowed: JPG, JPEG, PNG, WEBP.")
    content_type = getattr(file_obj, "content_type", None)
    if content_type and content_type.lower() not in ALLOWED_IMAGE_CONTENT_TYPES:
        raise ValidationError("Unsupported image MIME type.")
    if file_obj.size > MAX_PRODUCT_IMAGE_BYTES:
        raise ValidationError("Product image must be 5 MB or smaller.")
    try:
        pos = file_obj.tell()
        img = Image.open(file_obj)
        img.verify()
        file_obj.seek(pos)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError("Uploaded file is not a valid image.") from exc


def product_image_upload_path(instance, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    safe_ext = ext if ext in ALLOWED_IMAGE_EXTENSIONS else ".png"
    tenant_segment = str(getattr(instance, "tenant_id", "unknown"))
    return f"product_images/{tenant_segment}/{uuid.uuid4().hex}{safe_ext}"


def category_image_upload_path(_instance, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    safe_ext = ext if ext in ALLOWED_IMAGE_EXTENSIONS else ".png"
    return f"category_images/{uuid.uuid4().hex}{safe_ext}"
