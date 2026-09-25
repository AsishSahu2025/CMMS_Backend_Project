from django.core.exceptions import ValidationError
from django.db import models
from organizations.models import Company


class WarehouseType(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="warehouse_types")
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "warehouse_type"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "name"],
                name="unique_company_warehouse_type"
            )
        ]

    def __str__(self):
        return self.name


class Warehouse(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="warehouses")
    warehouse_type = models.ForeignKey(WarehouseType, on_delete=models.SET_NULL, null=True, blank=True, related_name="warehouses")
    name = models.CharField(max_length=255)
    address = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "warehouse"
        unique_together = ("company", "name")
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

# =======================================================
#              WAREHOUSE DEPARTMENT
# =======================================================
class WarehouseDepartment(models.Model):
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE,related_name="departments",)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True,)
    is_active = models.BooleanField(default=True,)
    created_at = models.DateTimeField(auto_now_add=True,)
    updated_at = models.DateTimeField(auto_now=True,)

    class Meta:
        db_table = "warehouse_department"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["warehouse", "name"],
                name="unique_department_per_warehouse",
            )
        ]

    def __str__(self):
        return f"{self.warehouse.name} - {self.name}"
    
# =============================================================
#                           RACK
# =============================================================

class Rack(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="racks",)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="racks",)
    name = models.CharField(max_length=100,)
    code = models.CharField(max_length=50,)
    description = models.TextField(blank=True, null=True,)

    is_active = models.BooleanField(default=True,)
    created_at = models.DateTimeField(auto_now_add=True,)
    updated_at = models.DateTimeField(auto_now=True,)

    class Meta:
        db_table = "rack"

        ordering = ["name"]

        constraints = [
            models.UniqueConstraint(
                fields=["warehouse", "code"],
                name="unique_rack_code_per_warehouse",
            )
        ]

    def __str__(self):
        return f"{self.warehouse.name} - {self.name}"

    def clean(self):

        if (
            self.warehouse
            and self.company_id
            and self.warehouse.company_id != self.company_id
        ):
            raise ValidationError(
                {
                    "warehouse": (
                        "Rack warehouse must belong to "
                        "the selected company."
                    )
                }
            )

    def save(self, *args, **kwargs):

        self.full_clean()

        super().save(*args, **kwargs)