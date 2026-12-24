"""Marketplace ProductCategory model (distinct from Phase 2 BusinessCategory)."""
import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify

from common.validators import category_image_upload_path, validate_product_image


class ProductCategory(models.Model):
    """Hierarchical marketplace product category."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120, db_index=True)
    slug = models.SlugField(max_length=140, unique=True, db_index=True)
    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="children",
    )
    description = models.TextField(blank=True)
    image = models.ImageField(
        upload_to=category_image_upload_path,
        blank=True,
        null=True,
        validators=[validate_product_image],
    )
    sort_order = models.PositiveIntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    is_visible = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "categories_product_category"
        ordering = ["sort_order", "name"]
        verbose_name_plural = "Product categories"
        indexes = [
            models.Index(fields=["parent", "is_active", "is_visible"], name="idx_pcat_parent_vis"),
        ]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        super().clean()
        if self.parent_id and self.parent_id == self.id:
            raise ValidationError({"parent": ["A category cannot be its own parent."]})
        # Prevent hierarchy cycles
        ancestor = self.parent
        visited = {self.id}
        while ancestor is not None:
            if ancestor.id in visited:
                raise ValidationError({"parent": ["Category hierarchy cannot contain cycles."]})
            visited.add(ancestor.id)
            ancestor = ancestor.parent

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "category"
            candidate = base
            idx = 1
            while ProductCategory.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                idx += 1
                candidate = f"{base}-{idx}"
            self.slug = candidate
        self.full_clean()
        super().save(*args, **kwargs)
