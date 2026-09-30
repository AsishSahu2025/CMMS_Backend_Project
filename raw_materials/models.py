from django.db import models
from django.core.exceptions import ValidationError

from organizations.models import Company
from warehouses.models import Warehouse, WarehouseDepartment, Rack, Shelf


class RawMaterial(models.Model):

    UNIT_CHOICES = [
        ("KG", "Kilogram"),
        ("LITER", "Liter"),
        ("METER", "Meter"),
        ("PIECE", "Piece"),
        ("BOX", "Box"),
        ("TON", "Ton"),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="raw_materials")

    # ========== Location ==========
    warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")
    department = models.ForeignKey(WarehouseDepartment, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")
    rack = models.ForeignKey(Rack, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")
    shelf = models.ForeignKey(Shelf, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")

    # ========== Raw Material Information ==========
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=50, blank=True, null=True)
    description = models.TextField( blank=True,null=True)
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES, default="PIECE")
    minimum_stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "raw_material"
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["company", "name"],
                name="unique_company_raw_material_name"
            ),
            models.UniqueConstraint(
                fields=["company", "code"],
                condition=~models.Q(code=""),
                name="unique_company_raw_material_code_not_empty"
            ),
        ]

        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["name"]),
            models.Index(fields=["code"]),
            models.Index(fields=["warehouse"]),
            models.Index(fields=["department"]),
            models.Index(fields=["rack"]),
            models.Index(fields=["shelf"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return self.name

    @property
    def stock_quantity(self):
        return self.warehouse_stocks.aggregate(
            total=models.Sum("quantity")
        )["total"] or 0

    @property
    def reserved_quantity(self):
        return self.warehouse_stocks.aggregate(
            total=models.Sum("reserved_quantity")
        )["total"] or 0

    @property
    def available_quantity(self):
        return self.stock_quantity - self.reserved_quantity

    def clean(self):

        # Company validation
        if self.warehouse_id and self.company_id:
            if self.warehouse.company_id != self.company_id:
                raise ValidationError({
                    "warehouse": "Warehouse must belong to the selected company."
                })

        # Department validation
        if self.department_id:

            if not self.warehouse_id:
                raise ValidationError({
                    "warehouse": "Warehouse is required when department is selected."
                })

            if self.department.warehouse_id != self.warehouse_id:
                raise ValidationError({
                    "department": "Department must belong to the selected warehouse."
                })

        # Rack validation
        if self.rack_id:

            if not self.warehouse_id:
                raise ValidationError({
                    "warehouse": "Warehouse is required when rack is selected."
                })

            if self.rack.warehouse_id != self.warehouse_id:
                raise ValidationError({
                    "rack": "Rack must belong to the selected warehouse."
                })

        # Shelf validation
        if self.shelf_id:

            if not self.rack_id:
                raise ValidationError({
                    "rack": "Rack is required when shelf is selected."
                })

            if self.shelf.rack_id != self.rack_id:
                raise ValidationError({
                    "shelf": "Shelf must belong to the selected rack."
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class RawMaterialWarehouseStock(models.Model):

    raw_material = models.ForeignKey(RawMaterial,on_delete=models.CASCADE, related_name="warehouse_stocks")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="raw_material_stocks")
    department = models.ForeignKey(WarehouseDepartment, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_stocks")
    rack = models.ForeignKey(Rack, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_stocks")
    shelf = models.ForeignKey(Shelf, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_stocks")
    quantity = models.PositiveIntegerField(default=0)
    reserved_quantity = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "raw_material_warehouse_stock"
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["raw_material", "warehouse"],
                name="unique_raw_material_warehouse_stock"
            )
        ]

        indexes = [
            models.Index(fields=["raw_material"]),
            models.Index(fields=["warehouse"]),
            models.Index(fields=["department"]),
            models.Index(fields=["rack"]),
            models.Index(fields=["shelf"]),
        ]

    def __str__(self):
        return f"{self.raw_material.name} - {self.warehouse.name}"

    @property
    def available_quantity(self):
        return self.quantity - self.reserved_quantity

    def clean(self):

        if self.raw_material_id and self.warehouse_id:

            if self.raw_material.company_id != self.warehouse.company_id:
                raise ValidationError({
                    "warehouse": "Warehouse must belong to the same company as the raw material."
                })

        if self.department_id:

            if not self.warehouse_id:
                raise ValidationError({
                    "warehouse": "Warehouse is required when department is selected."
                })

            if self.department.warehouse_id != self.warehouse_id:
                raise ValidationError({
                    "department": "Department must belong to the selected warehouse."
                })

        if self.rack_id:

            if not self.warehouse_id:
                raise ValidationError({
                    "warehouse": "Warehouse is required when rack is selected."
                })

            if self.rack.warehouse_id != self.warehouse_id:
                raise ValidationError({
                    "rack": "Rack must belong to the selected warehouse."
                })

        if self.shelf_id:

            if not self.rack_id:
                raise ValidationError({
                    "rack": "Rack is required when shelf is selected."
                })

            if self.shelf.rack_id != self.rack_id:
                raise ValidationError({
                    "shelf": "Shelf must belong to the selected rack."
                })

        if self.reserved_quantity > self.quantity:
            raise ValidationError({
                "reserved_quantity": "Reserved quantity cannot be greater than quantity."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class RawMaterialStockMovement(models.Model):

    MOVEMENT_TYPE_CHOICES = [
        ("TRANSFER", "Transfer"),
        ("STOCK_IN", "Stock In"),
        ("STOCK_OUT", "Stock Out"),
        ("ADJUSTMENT", "Adjustment"),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="raw_material_stock_movements")
    raw_material = models.ForeignKey(RawMaterial, on_delete=models.CASCADE, related_name="stock_movements")
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPE_CHOICES, default="TRANSFER")
    from_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_stock_movements_from")
    to_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True,related_name="raw_material_stock_movements_to")
    quantity = models.PositiveIntegerField()
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "raw_material_stock_movement"
        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["raw_material"]),
            models.Index(fields=["movement_type"]),
            models.Index(fields=["from_warehouse"]),
            models.Index(fields=["to_warehouse"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return (
            f"{self.raw_material.name} - "
            f"{self.movement_type} - "
            f"{self.quantity}"
        )

    def clean(self):

        if self.raw_material_id and self.company_id:

            if self.raw_material.company_id != self.company_id:
                raise ValidationError({
                    "raw_material": "Raw material must belong to the selected company."
                })

        if self.from_warehouse_id and self.company_id:

            if self.from_warehouse.company_id != self.company_id:
                raise ValidationError({
                    "from_warehouse": "Source warehouse must belong to the selected company."
                })

        if self.to_warehouse_id and self.company_id:

            if self.to_warehouse.company_id != self.company_id:
                raise ValidationError({
                    "to_warehouse": "Destination warehouse must belong to the selected company."
                })

        if self.quantity <= 0:
            raise ValidationError({
                "quantity": "Quantity must be greater than zero."
            })

        if self.movement_type == "TRANSFER":

            if not self.from_warehouse_id:
                raise ValidationError({
                    "from_warehouse": "Source warehouse is required for transfer."
                })

            if not self.to_warehouse_id:
                raise ValidationError({
                    "to_warehouse": "Destination warehouse is required for transfer."
                })

            if self.from_warehouse_id == self.to_warehouse_id:
                raise ValidationError({
                    "to_warehouse": "Source and destination warehouses must be different."
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)