from django.db import models
from django.core.exceptions import ValidationError
from organizations.models import Company
from warehouses.models import Warehouse, WarehouseDepartment, Rack, Shelf


class RawMaterial(models.Model):

    class UnitOfMeasure(models.TextChoices):
        KG = "KG", "Kilogram"
        LITER = "LITER", "Liter"
        METER = "METER", "Meter"
        PIECE = "PIECE", "Piece"
        BOX = "BOX", "Box"
        TON = "TON", "Ton"

    class MaterialType(models.TextChoices):
        METAL = "METAL", "Metal"
        PLASTIC = "PLASTIC", "Plastic"
        RUBBER = "RUBBER", "Rubber"
        CHEMICAL = "CHEMICAL", "Chemical"
        ELECTRICAL = "ELECTRICAL", "Electrical"
        MECHANICAL = "MECHANICAL", "Mechanical"
        PACKAGING = "PACKAGING", "Packaging"
        GLASS = "GLASS", "Glass"
        WOOD = "WOOD", "Wood"
        OTHER = "OTHER", "Other"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="raw_materials")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")
    department = models.ForeignKey(WarehouseDepartment, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")
    rack = models.ForeignKey(Rack, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")
    shelf = models.ForeignKey(Shelf, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=50, editable=False, null=True, blank=True)
    material_type = models.CharField(max_length=30, choices=MaterialType.choices)
    grade = models.CharField(max_length=100, blank=True, null=True)
    specification = models.TextField(blank=True, null=True)
    manufacturer = models.CharField(max_length=255, blank=True, null=True)
    part_number = models.CharField(max_length=100, blank=True, null=True)
    supplier = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    unit = models.CharField(max_length=20, choices=UnitOfMeasure.choices, default=UnitOfMeasure.PIECE)
    storage_condition = models.CharField(max_length=255, blank=True, null=True)
    shelf_life = models.PositiveIntegerField(null=True, blank=True)
    batch_tracking = models.BooleanField(default=False)
    expiry_tracking = models.BooleanField(default=False)
    minimum_stock = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "raw_material"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["company", "name"], name="unique_company_raw_material_name"),
            models.UniqueConstraint(fields=["company", "code"], name="unique_company_raw_material_code"),
        ]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["name"]),
            models.Index(fields=["code"]),
            models.Index(fields=["material_type"]),
            models.Index(fields=["grade"]),
            models.Index(fields=["part_number"]),
            models.Index(fields=["manufacturer"]),
            models.Index(fields=["supplier"]),
            models.Index(fields=["warehouse"]),
            models.Index(fields=["department"]),
            models.Index(fields=["rack"]),
            models.Index(fields=["shelf"]),
            models.Index(fields=["unit"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"

    @property
    def stock_quantity(self):
        return self.warehouse_stocks.aggregate(total=models.Sum("quantity"))["total"] or 0

    @property
    def reserved_quantity(self):
        return self.warehouse_stocks.aggregate(total=models.Sum("reserved_quantity"))["total"] or 0

    @property
    def available_quantity(self):
        return self.stock_quantity - self.reserved_quantity

    def clean(self):
        if self.warehouse_id and self.company_id:
            if self.warehouse.company_id != self.company_id:
                raise ValidationError({
                    "warehouse": "Warehouse must belong to the selected company."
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

        if self.shelf_life is not None and self.shelf_life <= 0:
            raise ValidationError({
                "shelf_life": "Shelf life must be greater than zero."
            })

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()

        if self.material_type:
            self.material_type = self.material_type.strip()

        if not self.code:
            prefix = self.name.upper().replace(" ", "").replace("-", "").replace("_", "")[:4]

            if not prefix:
                prefix = "RAW"

            last_material = RawMaterial.objects.filter(
                company=self.company,
                code__startswith=f"{prefix}-"
            ).order_by("-id").first()

            if last_material:
                try:
                    last_number = int(last_material.code.split("-")[-1])
                except (ValueError, IndexError):
                    last_number = 0

                new_number = last_number + 1
            else:
                new_number = 1

            self.code = f"{prefix}-{new_number:04d}"

        self.full_clean()
        super().save(*args, **kwargs)


class RawMaterialWarehouseStock(models.Model):

    raw_material = models.ForeignKey(RawMaterial, on_delete=models.CASCADE, related_name="warehouse_stocks")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="raw_material_stocks")
    department = models.ForeignKey(WarehouseDepartment, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_stocks")
    rack = models.ForeignKey(Rack, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_stocks")
    shelf = models.ForeignKey(Shelf, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_stocks")
    quantity = models.PositiveIntegerField(default=0)
    reserved_quantity = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=0)
    maximum_stock_level = models.PositiveIntegerField(default=0)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "raw_material_warehouse_stock"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["raw_material", "warehouse"], name="unique_raw_material_warehouse_stock")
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

    @property
    def is_stock_low(self):
        return self.available_quantity <= self.reorder_level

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

        if self.maximum_stock_level and self.reorder_level > self.maximum_stock_level:
            raise ValidationError({
                "reorder_level": "Reorder level cannot be greater than maximum stock level."
            })

    def save(self, *args, **kwargs):
        self.total_cost = self.quantity * self.unit_cost
        self.full_clean()
        super().save(*args, **kwargs)


class RawMaterialStockMovement(models.Model):

    class MovementType(models.TextChoices):
        TRANSFER = "TRANSFER", "Transfer"
        STOCK_IN = "STOCK_IN", "Stock In"
        STOCK_OUT = "STOCK_OUT", "Stock Out"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="raw_material_stock_movements")
    raw_material = models.ForeignKey(RawMaterial, on_delete=models.CASCADE, related_name="stock_movements")
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    from_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_movements_from")
    to_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_movements_to")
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
        return f"{self.raw_material.name} - {self.movement_type} - {self.quantity}"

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

        if self.movement_type == self.MovementType.TRANSFER:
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

        elif self.movement_type == self.MovementType.STOCK_IN:
            if not self.to_warehouse_id:
                raise ValidationError({
                    "to_warehouse": "Destination warehouse is required for stock in."
                })

            if self.from_warehouse_id:
                raise ValidationError({
                    "from_warehouse": "Source warehouse should not be provided for stock in."
                })

        elif self.movement_type == self.MovementType.STOCK_OUT:
            if not self.from_warehouse_id:
                raise ValidationError({
                    "from_warehouse": "Source warehouse is required for stock out."
                })

            if self.to_warehouse_id:
                raise ValidationError({
                    "to_warehouse": "Destination warehouse should not be provided for stock out."
                })

        elif self.movement_type == self.MovementType.ADJUSTMENT:
            if not self.from_warehouse_id and not self.to_warehouse_id:
                raise ValidationError({
                    "from_warehouse": "Source or destination warehouse is required for adjustment."
                })

            if self.from_warehouse_id and self.to_warehouse_id:
                raise ValidationError({
                    "to_warehouse": "Adjustment cannot have both source and destination warehouses."
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)