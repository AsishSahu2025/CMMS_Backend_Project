from django.core.exceptions import ValidationError
from django.db import models
from organizations.models import Company
from products.models import Product
from warehouses.models import Warehouse


class ComponentCategory(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="component_categories")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=30, editable=False)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "component_categories"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "name"], name="unique_component_category_per_company"
            ),
            models.UniqueConstraint(
                fields=["company", "code"],
                name="unique_component_category_code_per_company",
            ),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.code:
            prefix = self.name.upper().replace(" ", "")[:4]
            last_category = (
                ComponentCategory.objects.filter(
                    company=self.company, code__startswith=prefix
                )
                .order_by("-id")
                .first()
            )
            if last_category:
                last_number = int(last_category.code.split("-")[-1])
                new_number = last_number + 1
            else:
                new_number = 1
            self.code = f"{prefix}-{new_number:03d}"
        super().save(*args, **kwargs)


class Component(models.Model):
    PRIORITY_CHOICES = [
        ("LOW", "Low"),
        ("MEDIUM", "Medium"),
        ("HIGH", "High"),
        ("CRITICAL", "Critical"),
    ]

    STATUS_CHOICES = [
        ("PLANNING", "Planning"),
        ("DESIGN", "Design"),
        ("IN PROGRESS", "In Progress"),
        ("PROTOTYPE READY", "Prototype Ready"),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="components")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="components")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="components")
    category = models.ForeignKey(ComponentCategory, on_delete=models.CASCADE, related_name="components")
    component_name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    target_spec_rating = models.CharField(max_length=255, blank=True, null=True)
    responsible_engineer = models.CharField(max_length=255, blank=True, null=True)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="MEDIUM")
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="PLANNING")
    target_completion = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "components"
        ordering = ["component_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "category", "component_name"],
                name="unique_component_per_product_category",
            )
        ]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["product"]),
            models.Index(fields=["warehouse"]),
            models.Index(fields=["category"]),
            models.Index(fields=["component_name"]),
            models.Index(fields=["status"]),
            models.Index(fields=["priority"]),
            models.Index(fields=["product", "status"]),
            models.Index(fields=["category", "status"]),
            models.Index(fields=["responsible_engineer"]),
            models.Index(fields=["target_completion"]),
        ]

    def __str__(self):
        return self.component_name

    def clean(self):
        if self.product and self.company_id:
            if self.product.company_id != self.company_id:
                raise ValidationError(
                    {"product": "Product must belong to the selected company."}
                )

        if self.warehouse and self.company_id:
            if self.warehouse.company_id != self.company_id:
                raise ValidationError(
                    {"warehouse": "Warehouse must belong to the selected company."}
                )

        if self.category and self.company_id:
            if self.category.company_id != self.company_id:
                raise ValidationError(
                    {"category": "Component category must belong to the selected company."}
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)