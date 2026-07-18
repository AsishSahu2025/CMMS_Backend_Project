from django.db import models
from organizations.models import Company
from products.models import Product
from components.models import Component
from decimal import Decimal

# ==========================================================
#                  BOM (Bill Of Materials)
# ==========================================================
class BOM(models.Model):

    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("ACTIVE", "Active"),
        ("INACTIVE", "Inactive"),
    ]

    company = models.ForeignKey(Company,on_delete=models.CASCADE,related_name="boms")
    product = models.ForeignKey(Product,on_delete=models.CASCADE,related_name="boms")
    bom_code = models.CharField(max_length=50,unique=True,editable=False)
    bom_name = models.CharField(max_length=255)
    version = models.CharField(max_length=20,default="1.0")
    description = models.TextField(blank=True,null=True)
    status = models.CharField(max_length=20,choices=STATUS_CHOICES,default="DRAFT")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "boms"
        ordering = ["bom_name"]

        constraints = [
            models.UniqueConstraint(
                fields=["product", "version"],
                name="unique_bom_version_per_product"
            )
        ]

        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["product"]),
            models.Index(fields=["bom_code"]),
            models.Index(fields=["status"]),
            models.Index(fields=["is_active"]),
        ]

    def save(self, *args, **kwargs):

        if not self.bom_code:

            prefix = "BOM"

            last = (
                BOM.objects.filter(
                    bom_code__startswith=prefix
                )
                .order_by("-id")
                .first()
            )

            if last:
                number = int(last.bom_code.replace(prefix, ""))
                number += 1
            else:
                number = 1

            self.bom_code = f"{prefix}{number:04d}"

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.bom_code} - {self.product.product_name}"


# ==========================================================
#                    BOM ITEM
# ==========================================================
class BOMItem(models.Model):

    UNIT_CHOICES = [
        ("NOS", "Nos"),
        ("PCS", "Pieces"),
        ("SET", "Set"),
        ("M", "Meter"),
        ("CM", "Centimeter"),
        ("MM", "Millimeter"),
        ("KG", "Kilogram"),
        ("GM", "Gram"),
        ("LTR", "Liter"),
    ]
    
    bom = models.ForeignKey(BOM,on_delete=models.CASCADE,related_name="items")
    component = models.ForeignKey(Component,on_delete=models.CASCADE,related_name="bom_items")
    sequence = models.PositiveIntegerField(default=1)
    part_number = models.CharField(max_length=100,blank=True,null=True)
    manufacturer = models.CharField(max_length=255,blank=True,null=True)
    description = models.TextField(blank=True,null=True)
    quantity = models.DecimalField(max_digits=10,decimal_places=2)
    unit = models.CharField(max_length=20,choices=UNIT_CHOICES,default="NOS")
    unit_cost = models.DecimalField(max_digits=12,decimal_places=2,default=0.00)
    supplier = models.CharField(max_length=255,blank=True,null=True)
    lead_time = models.CharField(max_length=100,blank=True,null=True,help_text="Example: 2 Weeks")
    remarks = models.TextField(blank=True,null=True)

    class Meta:

        db_table = "bom_items"

        ordering = ["sequence"]

        constraints = [
            models.UniqueConstraint(
                fields=["bom", "component"],
                name="unique_component_per_bom"
            )
        ]

        indexes = [
            models.Index(fields=["bom"]),
            models.Index(fields=["component"]),
            models.Index(fields=["sequence"]),
            models.Index(fields=["manufacturer"]),
            models.Index(fields=["supplier"]),
        ]

    @property
    def total_cost(self):
        quantity = self.quantity or Decimal("0.00")
        unit_cost = self.unit_cost or Decimal("0.00")
        return quantity * unit_cost

    def __str__(self):
        return f"{self.bom.bom_code} - {self.component.component_name}"