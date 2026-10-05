from django.core.exceptions import ValidationError
from django.db import models

from products.models import Product
from components.models import Component
from raw_materials.models import RawMaterial


class ProductRawMaterialBOM(models.Model):

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="raw_material_boms"
    )
    component = models.ForeignKey(
        Component, on_delete=models.CASCADE, related_name="raw_material_boms"
    )
    raw_material = models.ForeignKey(
        RawMaterial, on_delete=models.CASCADE, related_name="product_boms"
    )
    bom_name = models.CharField(max_length=255)
    part_number = models.CharField(max_length=100, blank=True, null=True)
    manufacturer = models.CharField(max_length=255, blank=True, null=True)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_price = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    supplier = models.CharField(max_length=255, blank=True, null=True)
    lead_time = models.CharField(max_length=100, blank=True, null=True)
    remarks = models.TextField(blank=True, null=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_raw_material_bom"

        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["product", "bom_name"],
                name="unique_bom_name_per_product",
            ),
        ]

        indexes = [
            models.Index(fields=["product"]),
            models.Index(fields=["component"]),
            models.Index(fields=["raw_material"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return (
            f"{self.product.name} - "
            f"{self.component.component_name} - "
            f"{self.raw_material.name} - "
            f"{self.bom_name}"
        )

    def clean(self):

        if self.product_id and self.component_id:
            if self.product.company_id != self.component.company_id:
                raise ValidationError(
                    {
                        "component": (
                            "Component must belong to the same company "
                            "as the product."
                        )
                    }
                )

        if self.product_id and self.raw_material_id:
            if self.product.company_id != self.raw_material.company_id:
                raise ValidationError(
                    {
                        "raw_material": (
                            "Raw material must belong to the same company "
                            "as the product."
                        )
                    }
                )

        if self.component_id and self.raw_material_id:
            if self.component.company_id != self.raw_material.company_id:
                raise ValidationError(
                    {
                        "raw_material": (
                            "Raw material must belong to the same company "
                            "as the component."
                        )
                    }
                )

        if self.bom_name:
            self.bom_name = self.bom_name.strip()

            duplicate_bom = (
                ProductRawMaterialBOM.objects.filter(
                    product=self.product,
                    bom_name__iexact=self.bom_name,
                )
                .exclude(id=self.id)
                .exists()
            )

            if duplicate_bom:
                raise ValidationError(
                    {"bom_name": ("BOM name already exists for this product.")}
                )

        if self.unit_cost < 0:
            raise ValidationError({"unit_cost": "Unit cost cannot be negative."})

        if self.total_price < 0:
            raise ValidationError({"total_price": "Total price cannot be negative."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
