from django.db import models
from django.core.exceptions import ValidationError
from organizations.models import Company
from warehouses.models import Warehouse, WarehouseDepartment, Rack, Shelf
import uuid


# class RawMaterial(models.Model):

#     class UnitOfMeasure(models.TextChoices):
#         KG = "KG", "Kilogram"
#         LITER = "LITER", "Liter"
#         METER = "METER", "Meter"
#         PIECE = "PIECE", "Piece"
#         BOX = "BOX", "Box"
#         TON = "TON", "Ton"

#     class MaterialType(models.TextChoices):
#         METAL = "METAL", "Metal"
#         PLASTIC = "PLASTIC", "Plastic"
#         RUBBER = "RUBBER", "Rubber"
#         CHEMICAL = "CHEMICAL", "Chemical"
#         ELECTRICAL = "ELECTRICAL", "Electrical"
#         MECHANICAL = "MECHANICAL", "Mechanical"
#         PACKAGING = "PACKAGING", "Packaging"
#         GLASS = "GLASS", "Glass"
#         WOOD = "WOOD", "Wood"
#         OTHER = "OTHER", "Other"

#     company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="raw_materials")
#     warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")
#     department = models.ForeignKey(WarehouseDepartment, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")
#     rack = models.ForeignKey(Rack, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")
#     shelf = models.ForeignKey(Shelf, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_materials")
#     name = models.CharField(max_length=150)
#     code = models.CharField(max_length=50, editable=False, null=True, blank=True)
#     material_type = models.CharField(max_length=30, choices=MaterialType.choices)
#     grade = models.CharField(max_length=100, blank=True, null=True)
#     specification = models.TextField(blank=True, null=True)
#     manufacturer = models.CharField(max_length=255, blank=True, null=True)
#     part_number = models.CharField(max_length=100, blank=True, null=True)
#     supplier = models.CharField(max_length=255, blank=True, null=True)
#     description = models.TextField(blank=True, null=True)
#     unit = models.CharField(max_length=20, choices=UnitOfMeasure.choices, default=UnitOfMeasure.PIECE)
#     storage_condition = models.CharField(max_length=255, blank=True, null=True)
#     shelf_life = models.PositiveIntegerField(null=True, blank=True)
#     batch_tracking = models.BooleanField(default=False)
#     expiry_tracking = models.BooleanField(default=False)
#     minimum_stock = models.PositiveIntegerField(default=0)
#     is_active = models.BooleanField(default=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     class Meta:
#         db_table = "raw_material"
#         ordering = ["-created_at"]
#         constraints = [
#             models.UniqueConstraint(fields=["company", "name"], name="unique_company_raw_material_name"),
#             models.UniqueConstraint(fields=["company", "code"], name="unique_company_raw_material_code"),
#         ]
#         indexes = [
#             models.Index(fields=["company"]),
#             models.Index(fields=["name"]),
#             models.Index(fields=["code"]),
#             models.Index(fields=["material_type"]),
#             models.Index(fields=["grade"]),
#             models.Index(fields=["part_number"]),
#             models.Index(fields=["manufacturer"]),
#             models.Index(fields=["supplier"]),
#             models.Index(fields=["warehouse"]),
#             models.Index(fields=["department"]),
#             models.Index(fields=["rack"]),
#             models.Index(fields=["shelf"]),
#             models.Index(fields=["unit"]),
#             models.Index(fields=["is_active"]),
#         ]

#     def __str__(self):
#         return f"{self.code} - {self.name}"

#     @property
#     def stock_quantity(self):
#         return self.warehouse_stocks.aggregate(total=models.Sum("quantity"))["total"] or 0

#     @property
#     def reserved_quantity(self):
#         return self.warehouse_stocks.aggregate(total=models.Sum("reserved_quantity"))["total"] or 0

#     @property
#     def available_quantity(self):
#         return self.stock_quantity - self.reserved_quantity

#     def clean(self):
#         if self.warehouse_id and self.company_id:
#             if self.warehouse.company_id != self.company_id:
#                 raise ValidationError({
#                     "warehouse": "Warehouse must belong to the selected company."
#                 })

#         if self.department_id:
#             if not self.warehouse_id:
#                 raise ValidationError({
#                     "warehouse": "Warehouse is required when department is selected."
#                 })

#             if self.department.warehouse_id != self.warehouse_id:
#                 raise ValidationError({
#                     "department": "Department must belong to the selected warehouse."
#                 })

#         if self.rack_id:
#             if not self.warehouse_id:
#                 raise ValidationError({
#                     "warehouse": "Warehouse is required when rack is selected."
#                 })

#             if self.rack.warehouse_id != self.warehouse_id:
#                 raise ValidationError({
#                     "rack": "Rack must belong to the selected warehouse."
#                 })

#         if self.shelf_id:
#             if not self.rack_id:
#                 raise ValidationError({
#                     "rack": "Rack is required when shelf is selected."
#                 })

#             if self.shelf.rack_id != self.rack_id:
#                 raise ValidationError({
#                     "shelf": "Shelf must belong to the selected rack."
#                 })

#         if self.shelf_life is not None and self.shelf_life <= 0:
#             raise ValidationError({
#                 "shelf_life": "Shelf life must be greater than zero."
#             })

#     def save(self, *args, **kwargs):
#         if self.name:
#             self.name = self.name.strip()

#         if self.material_type:
#             self.material_type = self.material_type.strip()

#         if not self.code:
#             prefix = self.name.upper().replace(" ", "").replace("-", "").replace("_", "")[:4]

#             if not prefix:
#                 prefix = "RAW"

#             last_material = RawMaterial.objects.filter(
#                 company=self.company,
#                 code__startswith=f"{prefix}-"
#             ).order_by("-id").first()

#             if last_material:
#                 try:
#                     last_number = int(last_material.code.split("-")[-1])
#                 except (ValueError, IndexError):
#                     last_number = 0

#                 new_number = last_number + 1
#             else:
#                 new_number = 1

#             self.code = f"{prefix}-{new_number:04d}"

#         self.full_clean()
#         super().save(*args, **kwargs)


# class RawMaterialWarehouseStock(models.Model):

#     raw_material = models.ForeignKey(RawMaterial, on_delete=models.CASCADE, related_name="warehouse_stocks")
#     warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="raw_material_stocks")
#     department = models.ForeignKey(WarehouseDepartment, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_stocks")
#     rack = models.ForeignKey(Rack, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_stocks")
#     shelf = models.ForeignKey(Shelf, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_stocks")
#     quantity = models.PositiveIntegerField(default=0)
#     reserved_quantity = models.PositiveIntegerField(default=0)
#     reorder_level = models.PositiveIntegerField(default=0)
#     maximum_stock_level = models.PositiveIntegerField(default=0)
#     unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
#     total_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     class Meta:
#         db_table = "raw_material_warehouse_stock"
#         ordering = ["-created_at"]
#         constraints = [
#             models.UniqueConstraint(fields=["raw_material", "warehouse"], name="unique_raw_material_warehouse_stock")
#         ]
#         indexes = [
#             models.Index(fields=["raw_material"]),
#             models.Index(fields=["warehouse"]),
#             models.Index(fields=["department"]),
#             models.Index(fields=["rack"]),
#             models.Index(fields=["shelf"]),
#         ]

#     def __str__(self):
#         return f"{self.raw_material.name} - {self.warehouse.name}"

#     @property
#     def available_quantity(self):
#         return self.quantity - self.reserved_quantity

#     @property
#     def is_stock_low(self):
#         return self.available_quantity <= self.reorder_level

#     def clean(self):
#         if self.raw_material_id and self.warehouse_id:
#             if self.raw_material.company_id != self.warehouse.company_id:
#                 raise ValidationError({
#                     "warehouse": "Warehouse must belong to the same company as the raw material."
#                 })

#         if self.department_id:
#             if not self.warehouse_id:
#                 raise ValidationError({
#                     "warehouse": "Warehouse is required when department is selected."
#                 })

#             if self.department.warehouse_id != self.warehouse_id:
#                 raise ValidationError({
#                     "department": "Department must belong to the selected warehouse."
#                 })

#         if self.rack_id:
#             if not self.warehouse_id:
#                 raise ValidationError({
#                     "warehouse": "Warehouse is required when rack is selected."
#                 })

#             if self.rack.warehouse_id != self.warehouse_id:
#                 raise ValidationError({
#                     "rack": "Rack must belong to the selected warehouse."
#                 })

#         if self.shelf_id:
#             if not self.rack_id:
#                 raise ValidationError({
#                     "rack": "Rack is required when shelf is selected."
#                 })

#             if self.shelf.rack_id != self.rack_id:
#                 raise ValidationError({
#                     "shelf": "Shelf must belong to the selected rack."
#                 })

#         if self.reserved_quantity > self.quantity:
#             raise ValidationError({
#                 "reserved_quantity": "Reserved quantity cannot be greater than quantity."
#             })

#         if self.maximum_stock_level and self.reorder_level > self.maximum_stock_level:
#             raise ValidationError({
#                 "reorder_level": "Reorder level cannot be greater than maximum stock level."
#             })

#     def save(self, *args, **kwargs):
#         self.total_cost = self.quantity * self.unit_cost
#         self.full_clean()
#         super().save(*args, **kwargs)


import re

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

    company = models.ForeignKey(Company,on_delete=models.CASCADE,related_name="raw_materials")
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=50,editable=False,null=True,blank=True)
    material_type = models.CharField(max_length=30,choices=MaterialType.choices)
    grade = models.CharField(max_length=100,blank=True,null=True)
    specification = models.TextField(blank=True, null=True)
    manufacturer = models.CharField(max_length=255, blank=True, null=True)
    part_number = models.CharField(max_length=100, blank=True, null=True)
    supplier = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    unit = models.CharField(max_length=20,choices=UnitOfMeasure.choices,default=UnitOfMeasure.PIECE)
    storage_condition = models.CharField(max_length=255,blank=True,null=True)
    shelf_life = models.PositiveIntegerField(null=True, blank=True)
    batch_tracking = models.BooleanField(default=False)
    expiry_tracking = models.BooleanField(default=False)
    minimum_stock = models.PositiveIntegerField(default=0)
    photo = models.ImageField(upload_to="raw_materials/",blank=True,null=True)
    is_active = models.BooleanField(default=True)
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "raw_material"
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["company", "name"],
                name="unique_company_raw_material_name",
            ),
            models.UniqueConstraint(
                fields=["company", "code"],
                name="unique_company_raw_material_code",
            ),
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
            models.Index(fields=["unit"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"

    @property
    def stock_quantity(self):
        return (
            self.warehouse_stocks.aggregate(
                total=models.Sum("quantity")
            )["total"] or 0
        )

    @property
    def reserved_quantity(self):
        return (
            self.warehouse_stocks.aggregate(
                total=models.Sum("reserved_quantity")
            )["total"] or 0
        )

    @property
    def available_quantity(self):
        return self.stock_quantity - self.reserved_quantity

    
    def clean(self):
        super().clean()

        if self.name:
            self.name = self.name.strip()

            duplicate = RawMaterial.objects.filter(
                company=self.company,
                name__iexact=self.name,
            ).exclude(pk=self.pk)

            if duplicate.exists():
                raise ValidationError({
                    "name": "A raw material with this name already exists for this company."
                })

        if self.material_type:
            self.material_type = self.material_type.strip()

        if self.shelf_life is not None and self.shelf_life <= 0:
            raise ValidationError({
                "shelf_life": "Shelf life must be greater than zero."
            })


    def _generate_master_code(self):
        """
        Generate a master code ending in -0000.

        Example:
            AUTO-0000

        If the prefix is already used by another master material,
        use a different prefix to avoid conflicting unit-code series.

        Existing material codes are not changed by this method.
        """
        base_prefix = re.sub(
            r"[^A-Z0-9]",
            "",
            self.name.upper(),
        )[:4] or "RAW"

        prefix = base_prefix
        counter = 1

        # Check all companies because unit codes are globally unique.
        while RawMaterial.objects.filter(
            code__startswith=f"{prefix}-"
        ).exists():
            prefix = f"{base_prefix}{counter}"
            counter += 1

        return f"{prefix}-0000"

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()

        if self.material_type:
            self.material_type = self.material_type.strip()

        if not self.code:
            self.code = self._generate_master_code()

        self.full_clean()
        super().save(*args, **kwargs)



# class RawMaterialWarehouseStock(models.Model):

#     raw_material = models.ForeignKey(
#         RawMaterial,
#         on_delete=models.CASCADE,
#         related_name="warehouse_stocks",
#     )

#     warehouse = models.ForeignKey(
#         Warehouse,
#         on_delete=models.CASCADE,
#         related_name="raw_material_stocks",
#     )

#     department = models.ForeignKey(
#         WarehouseDepartment,
#         on_delete=models.SET_NULL,
#         null=True,
#         blank=True,
#         related_name="raw_material_stocks",
#     )

#     # Aggregate inventory fields. Do not create another stock
#     # record for the same material and warehouse.
#     quantity = models.PositiveIntegerField(default=0)
#     reserved_quantity = models.PositiveIntegerField(default=0)

#     reorder_level = models.PositiveIntegerField(default=0)
#     maximum_stock_level = models.PositiveIntegerField(default=0)

#     # Aggregate cost fields retained for existing API compatibility.
#     unit_cost = models.DecimalField(
#         max_digits=12,
#         decimal_places=2,
#         default=0,
#     )

#     total_cost = models.DecimalField(
#         max_digits=15,
#         decimal_places=2,
#         default=0,
#     )

#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     class Meta:
#         db_table = "raw_material_warehouse_stock"
#         ordering = ["-created_at"]

#         constraints = [
#             models.UniqueConstraint(
#                 fields=["raw_material", "warehouse"],
#                 name="unique_raw_material_warehouse_stock",
#             )
#         ]

#         indexes = [
#             models.Index(fields=["raw_material"]),
#             models.Index(fields=["warehouse"]),
#             models.Index(fields=["department"]),
#         ]

#     def __str__(self):
#         return f"{self.raw_material.name} - {self.warehouse.name}"

#     @property
#     def available_quantity(self):
#         return self.quantity - self.reserved_quantity

#     @property
#     def is_stock_low(self):
#         return self.available_quantity <= self.reorder_level

#     def clean(self):
#         super().clean()

#         if self.raw_material_id and self.warehouse_id:
#             if (
#                 self.raw_material.company_id
#                 != self.warehouse.company_id
#             ):
#                 raise ValidationError({
#                     "warehouse": (
#                         "Warehouse must belong to the same company "
#                         "as the raw material."
#                     )
#                 })

#         if self.department_id:
#             if not self.warehouse_id:
#                 raise ValidationError({
#                     "warehouse": (
#                         "Warehouse is required when department "
#                         "is selected."
#                     )
#                 })

#             if self.department.warehouse_id != self.warehouse_id:
#                 raise ValidationError({
#                     "department": (
#                         "Department must belong to the selected warehouse."
#                     )
#                 })

#         if self.reserved_quantity > self.quantity:
#             raise ValidationError({
#                 "reserved_quantity": (
#                     "Reserved quantity cannot be greater than quantity."
#                 )
#             })

#         if (
#             self.maximum_stock_level
#             and self.reorder_level > self.maximum_stock_level
#         ):
#             raise ValidationError({
#                 "reorder_level": (
#                     "Reorder level cannot be greater than "
#                     "maximum stock level."
#                 )
#             })

#         if self.unit_cost < 0:
#             raise ValidationError({
#                 "unit_cost": "Unit cost cannot be negative."
#             })

#     def save(self, *args, **kwargs):
#         self.total_cost = self.quantity * self.unit_cost
#         self.full_clean()
#         super().save(*args, **kwargs)




class RawMaterialWarehouseStock(models.Model):

    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.CASCADE,
        related_name="warehouse_stocks",
    )

    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.CASCADE,
        related_name="raw_material_stocks",
    )

    department = models.ForeignKey(
        WarehouseDepartment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="raw_material_stocks",
    )

    # Aggregate inventory quantities
    quantity = models.PositiveIntegerField(default=0)
    reserved_quantity = models.PositiveIntegerField(default=0)

    reorder_level = models.PositiveIntegerField(default=0)
    maximum_stock_level = models.PositiveIntegerField(default=0)

    # Aggregate cost fields
    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    total_cost = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "raw_material_warehouse_stock"
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["raw_material", "warehouse"],
                name="unique_raw_material_warehouse_stock",
            )
        ]

        indexes = [
            models.Index(fields=["raw_material"]),
            models.Index(fields=["warehouse"]),
            models.Index(fields=["department"]),
        ]

    def __str__(self):
        return (
            f"{self.raw_material.name} - "
            f"{self.warehouse.name}"
        )

    @property
    def available_quantity(self):
        return self.quantity - self.reserved_quantity

    @property
    def is_stock_low(self):
        return self.available_quantity <= self.reorder_level

    def clean(self):
        super().clean()

        if self.raw_material_id and self.warehouse_id:
            if (
                self.raw_material.company_id
                != self.warehouse.company_id
            ):
                raise ValidationError({
                    "warehouse": (
                        "Warehouse must belong to the same company "
                        "as the raw material."
                    )
                })

        if self.department_id:
            if not self.warehouse_id:
                raise ValidationError({
                    "warehouse": (
                        "Warehouse is required when department "
                        "is selected."
                    )
                })

            if self.department.warehouse_id != self.warehouse_id:
                raise ValidationError({
                    "department": (
                        "Department must belong to the selected warehouse."
                    )
                })

        if self.reserved_quantity > self.quantity:
            raise ValidationError({
                "reserved_quantity": (
                    "Reserved quantity cannot be greater than quantity."
                )
            })

        if (
            self.maximum_stock_level
            and self.reorder_level > self.maximum_stock_level
        ):
            raise ValidationError({
                "reorder_level": (
                    "Reorder level cannot be greater than "
                    "maximum stock level."
                )
            })

        if self.unit_cost < 0:
            raise ValidationError({
                "unit_cost": "Unit cost cannot be negative."
            })

    def save(self, *args, **kwargs):
        # self.total_cost = self.quantity * self.unit_cost
        self.full_clean()
        super().save(*args, **kwargs)






class RawMaterialReceipt(models.Model):
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="raw_material_receipts",
    )

    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        related_name="receipts",
    )

    warehouse_stock = models.ForeignKey(
        RawMaterialWarehouseStock,
        on_delete=models.PROTECT,
        related_name="receipts",
    )

    receipt_number = models.CharField(
        max_length=50,
        unique=True,
        editable=False,
    )

    supplier = models.CharField(
        max_length=255,
        blank=True,
        null=True,
    )

    po_number = models.CharField(
        max_length=100,
        blank=True,
        null=True,
    )

    invoice_number = models.CharField(
        max_length=100,
        blank=True,
        null=True,
    )

    batch_number = models.CharField(
        max_length=100,
        blank=True,
        null=True,
    )

    quantity_received = models.PositiveIntegerField()

    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    transaction_date = models.DateField()

    remarks = models.TextField(
        blank=True,
        null=True,
    )

    created_by = models.ForeignKey(
        Company,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_raw_material_receipts",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "raw_material_receipt"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["company", "transaction_date"]),
            models.Index(fields=["raw_material"]),
            models.Index(fields=["warehouse_stock"]),
            models.Index(fields=["batch_number"]),
        ]

    def clean(self):
        super().clean()

        if self.raw_material_id and self.company_id:
            if self.raw_material.company_id != self.company_id:
                raise ValidationError({
                    "raw_material": (
                        "Raw material must belong to this company."
                    )
                })

        if self.warehouse_stock_id and self.raw_material_id:
            if (
                self.warehouse_stock.raw_material_id
                != self.raw_material_id
            ):
                raise ValidationError({
                    "warehouse_stock": (
                        "Warehouse stock must belong to this material."
                    )
                })

        if self.warehouse_stock_id and self.company_id:
            if (
                self.warehouse_stock.warehouse.company_id
                != self.company_id
            ):
                raise ValidationError({
                    "warehouse_stock": (
                        "Warehouse must belong to this company."
                    )
                })

        if self.quantity_received <= 0:
            raise ValidationError({
                "quantity_received": (
                    "Received quantity must be greater than zero."
                )
            })

        if self.unit_cost < 0:
            raise ValidationError({
                "unit_cost": "Unit cost cannot be negative."
            })

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            self.receipt_number = (
                f"RCP-{uuid.uuid4().hex[:12].upper()}"
            )

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.receipt_number} - "
            f"{self.raw_material.name}"
        )




    


from django.db import models, transaction
from django.core.exceptions import ValidationError


class RawMaterialUnit(models.Model):

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        RESERVED = "RESERVED", "Reserved"
        ISSUED = "ISSUED", "Issued"
        DAMAGED = "DAMAGED", "Damaged"

    # Master material definition
    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        related_name="units",
    )

    # Aggregate stock record while this inventory is in the warehouse
    warehouse_stock = models.ForeignKey(
        RawMaterialWarehouseStock,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="material_units",
    )

    # Individual inventory record identifier
    unit_code = models.CharField(
        max_length=100,
        unique=True,
        editable=False,
    )

    # Quantity represented by this record
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        default=1,
    )

    # Optional: packet, box, roll, drum, etc.
    quantity_unit = models.CharField(
        max_length=50,
        null=True,
        blank=True,
    )

    # Individual storage location
    rack = models.ForeignKey(
        Rack,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="raw_material_units",
    )

    shelf = models.ForeignKey(
        Shelf,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="raw_material_units",
    )

    # Cost for this inventory record
    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
        db_index=True,
    )

    receipt = models.ForeignKey(
        RawMaterialReceipt,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="units",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "raw_material_unit"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["raw_material", "status"],
                name="raw_unit_material_status_idx",
            ),
            models.Index(
                fields=["warehouse_stock", "status"],
                name="raw_unit_stock_status_idx",
            ),
        ]

    @property
    def total_cost(self):
        return self.quantity * self.unit_cost

    def clean(self):
        super().clean()

        if self.quantity is not None and self.quantity <= 0:
            raise ValidationError({
                "quantity": "Quantity must be greater than zero."
            })

        if self.unit_cost is not None and self.unit_cost < 0:
            raise ValidationError({
                "unit_cost": "Unit cost cannot be negative."
            })

        # Ensure the aggregate stock belongs to this material.
        if (
            self.raw_material_id
            and self.warehouse_stock_id
            and self.warehouse_stock.raw_material_id
                != self.raw_material_id
        ):
            raise ValidationError({
                "warehouse_stock": (
                    "The selected warehouse stock must belong "
                    "to this raw material."
                )
            })

        # Validate individual storage locations.
        if self.rack_id:
            if not self.warehouse_stock_id:
                raise ValidationError({
                    "rack": (
                        "A warehouse-stock record is required "
                        "when assigning a rack."
                    )
                })

            if self.rack.warehouse_id != (
                self.warehouse_stock.warehouse_id
            ):
                raise ValidationError({
                    "rack": (
                        "The rack must belong to the warehouse "
                        "associated with the stock record."
                    )
                })

        if self.shelf_id:
            if not self.rack_id:
                raise ValidationError({
                    "shelf": "Select a rack before selecting a shelf."
                })

            if self.shelf.rack_id != self.rack_id:
                raise ValidationError({
                    "shelf": "The shelf must belong to the selected rack."
                })

        if self.receipt_id:
            if self.receipt.raw_material_id != self.raw_material_id:
                raise ValidationError({
                    "receipt": (
                        "Receipt must belong to the selected raw material."
                    )
                })

            if self.receipt.warehouse_stock_id != self.warehouse_stock_id:
                raise ValidationError({
                    "receipt": (
                        "Receipt must belong to the selected warehouse stock."
                    )
                })

    def save(self, *args, **kwargs):
        if self.unit_code:
            self.full_clean()
            return super().save(*args, **kwargs)

        if not self.raw_material_id:
            raise ValidationError(
                "A raw material must be selected before creating a unit."
            )

        with transaction.atomic():
            material = (
                RawMaterial.objects
                .select_for_update()
                .get(pk=self.raw_material_id)
            )

            if not material.code or "-" not in material.code:
                raise ValidationError(
                    "The master material must have a valid code "
                    "before its units can be created."
                )

            # Example: AUTO-0000 -> AUTO-0001, AUTO-0002, etc.
            prefix = material.code.rsplit("-", 1)[0]

            existing_codes = RawMaterialUnit.objects.filter(
                unit_code__startswith=f"{prefix}-"
            ).values_list("unit_code", flat=True)

            highest_number = 0

            for code in existing_codes:
                suffix = code.rsplit("-", 1)[-1]

                if suffix.isdigit():
                    highest_number = max(
                        highest_number,
                        int(suffix),
                    )

            self.unit_code = f"{prefix}-{highest_number + 1:04d}"

            self.full_clean()
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.unit_code} - {self.raw_material.name}"
    




# class RawMaterialStockMovement(models.Model):

#     class MovementType(models.TextChoices):
#         TRANSFER = "TRANSFER", "Transfer"
#         STOCK_IN = "STOCK_IN", "Stock In"
#         STOCK_OUT = "STOCK_OUT", "Stock Out"
#         ADJUSTMENT = "ADJUSTMENT", "Adjustment"

#     company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="raw_material_stock_movements")
#     raw_material = models.ForeignKey(RawMaterial, on_delete=models.CASCADE, related_name="stock_movements")
#     movement_type = models.CharField(max_length=20, choices=MovementType.choices)
#     from_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_movements_from")
#     to_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="raw_material_movements_to")
#     quantity = models.PositiveIntegerField()
#     remarks = models.TextField(blank=True, null=True)
#     created_at = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         db_table = "raw_material_stock_movement"
#         ordering = ["-created_at"]
#         indexes = [
#             models.Index(fields=["company"]),
#             models.Index(fields=["raw_material"]),
#             models.Index(fields=["movement_type"]),
#             models.Index(fields=["from_warehouse"]),
#             models.Index(fields=["to_warehouse"]),
#             models.Index(fields=["created_at"]),
#         ]

#     def __str__(self):
#         return f"{self.raw_material.name} - {self.movement_type} - {self.quantity}"

#     def clean(self):
#         if self.raw_material_id and self.company_id:
#             if self.raw_material.company_id != self.company_id:
#                 raise ValidationError({
#                     "raw_material": "Raw material must belong to the selected company."
#                 })

#         if self.from_warehouse_id and self.company_id:
#             if self.from_warehouse.company_id != self.company_id:
#                 raise ValidationError({
#                     "from_warehouse": "Source warehouse must belong to the selected company."
#                 })

#         if self.to_warehouse_id and self.company_id:
#             if self.to_warehouse.company_id != self.company_id:
#                 raise ValidationError({
#                     "to_warehouse": "Destination warehouse must belong to the selected company."
#                 })

#         if self.quantity <= 0:
#             raise ValidationError({
#                 "quantity": "Quantity must be greater than zero."
#             })

#         if self.movement_type == self.MovementType.TRANSFER:
#             if not self.from_warehouse_id:
#                 raise ValidationError({
#                     "from_warehouse": "Source warehouse is required for transfer."
#                 })

#             if not self.to_warehouse_id:
#                 raise ValidationError({
#                     "to_warehouse": "Destination warehouse is required for transfer."
#                 })

#             if self.from_warehouse_id == self.to_warehouse_id:
#                 raise ValidationError({
#                     "to_warehouse": "Source and destination warehouses must be different."
#                 })

#         elif self.movement_type == self.MovementType.STOCK_IN:
#             if not self.to_warehouse_id:
#                 raise ValidationError({
#                     "to_warehouse": "Destination warehouse is required for stock in."
#                 })

#             if self.from_warehouse_id:
#                 raise ValidationError({
#                     "from_warehouse": "Source warehouse should not be provided for stock in."
#                 })

#         elif self.movement_type == self.MovementType.STOCK_OUT:
#             if not self.from_warehouse_id:
#                 raise ValidationError({
#                     "from_warehouse": "Source warehouse is required for stock out."
#                 })

#             if self.to_warehouse_id:
#                 raise ValidationError({
#                     "to_warehouse": "Destination warehouse should not be provided for stock out."
#                 })

#         elif self.movement_type == self.MovementType.ADJUSTMENT:
#             if not self.from_warehouse_id and not self.to_warehouse_id:
#                 raise ValidationError({
#                     "from_warehouse": "Source or destination warehouse is required for adjustment."
#                 })

#             if self.from_warehouse_id and self.to_warehouse_id:
#                 raise ValidationError({
#                     "to_warehouse": "Adjustment cannot have both source and destination warehouses."
#                 })

#     def save(self, *args, **kwargs):
#         self.full_clean()
#         super().save(*args, **kwargs)






# class RawMaterialStockMovement(models.Model):

#     class MovementType(models.TextChoices):
#         TRANSFER = "TRANSFER", "Transfer"
#         STOCK_IN = "STOCK_IN", "Stock In"
#         STOCK_OUT = "STOCK_OUT", "Stock Out"
#         ADJUSTMENT = "ADJUSTMENT", "Adjustment"

#     company = models.ForeignKey(
#         Company,
#         on_delete=models.CASCADE,
#         related_name="raw_material_stock_movements",
#     )
#     raw_material = models.ForeignKey(
#         RawMaterial,
#         on_delete=models.CASCADE,
#         related_name="stock_movements",
#     )
#     unit = models.ForeignKey(
#         "RawMaterialUnit",
#         on_delete=models.PROTECT,
#         null=True,
#         blank=True,
#         related_name="stock_movements",
#     )

#     movement_type = models.CharField(
#         max_length=20,
#         choices=MovementType.choices,
#     )
#     from_warehouse = models.ForeignKey(
#         Warehouse,
#         on_delete=models.SET_NULL,
#         null=True,
#         blank=True,
#         related_name="raw_material_movements_from",
#     )
#     to_warehouse = models.ForeignKey(
#         Warehouse,
#         on_delete=models.SET_NULL,
#         null=True,
#         blank=True,
#         related_name="raw_material_movements_to",
#     )
#     supplier = models.CharField(
#         max_length=255,
#         null=True,
#         blank=True,
#     )
#     quantity = models.PositiveIntegerField()
#     remarks = models.TextField(blank=True, null=True)
#     created_at = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         db_table = "raw_material_stock_movement"
#         ordering = ["-created_at"]
#         indexes = [
#             models.Index(fields=["company"]),
#             models.Index(fields=["raw_material"]),
#             models.Index(fields=["movement_type"]),
#             models.Index(fields=["from_warehouse"]),
#             models.Index(fields=["to_warehouse"]),
#             models.Index(fields=["created_at"]),
#         ]

#     def __str__(self):
#         return (
#             f"{self.raw_material.name} - "
#             f"{self.movement_type} - {self.quantity}"
#         )

#     def clean(self):
#         super().clean()

#         if self.raw_material_id and self.company_id:
#             if self.raw_material.company_id != self.company_id:
#                 raise ValidationError({
#                     "raw_material":
#                         "Raw material must belong to the selected company."
#                 })

#         if self.unit_id and self.raw_material_id:
#             if self.unit.raw_material_id != self.raw_material_id:
#                 raise ValidationError({
#                     "unit": "Unit must belong to the selected raw material."
#                 })

#         if self.unit_id and self.company_id:
#             if self.unit.raw_material.company_id != self.company_id:
#                 raise ValidationError({
#                     "unit": "Unit must belong to the selected company."
#                 })

#         if self.from_warehouse_id and self.company_id:
#             if self.from_warehouse.company_id != self.company_id:
#                 raise ValidationError({
#                     "from_warehouse":
#                         "Source warehouse must belong to the selected company."
#                 })

#         if self.to_warehouse_id and self.company_id:
#             if self.to_warehouse.company_id != self.company_id:
#                 raise ValidationError({
#                     "to_warehouse":
#                         "Destination warehouse must belong to the selected company."
#                 })

#         if self.quantity <= 0:
#             raise ValidationError({
#                 "quantity": "Quantity must be greater than zero."
#             })

#         if self.movement_type == self.MovementType.TRANSFER:
#             if not self.from_warehouse_id:
#                 raise ValidationError({
#                     "from_warehouse":
#                         "Source warehouse is required for transfer."
#                 })

#             if not self.to_warehouse_id:
#                 raise ValidationError({
#                     "to_warehouse":
#                         "Destination warehouse is required for transfer."
#                 })

#             if self.from_warehouse_id == self.to_warehouse_id:
#                 raise ValidationError({
#                     "to_warehouse":
#                         "Source and destination warehouses must be different."
#                 })

#             if self.supplier:
#                 raise ValidationError({
#                     "supplier":
#                         "Supplier should not be provided for internal transfers."
#                 })

#         elif self.movement_type == self.MovementType.STOCK_IN:
#             if not self.to_warehouse_id:
#                 raise ValidationError({
#                     "to_warehouse":
#                         "Destination warehouse is required for stock in."
#                 })

#             if self.from_warehouse_id:
#                 raise ValidationError({
#                     "from_warehouse":
#                         "Source warehouse should not be provided for stock in."
#                 })

#         elif self.movement_type == self.MovementType.STOCK_OUT:
#             if not self.from_warehouse_id:
#                 raise ValidationError({
#                     "from_warehouse":
#                         "Source warehouse is required for stock out."
#                 })

#             if self.to_warehouse_id:
#                 raise ValidationError({
#                     "to_warehouse":
#                         "Destination warehouse should not be provided for stock out."
#                 })

#             if self.supplier:
#                 raise ValidationError({
#                     "supplier":
#                         "Supplier should not be provided for stock out."
#                 })

#         elif self.movement_type == self.MovementType.ADJUSTMENT:
#             if not self.from_warehouse_id and not self.to_warehouse_id:
#                 raise ValidationError({
#                     "from_warehouse":
#                         "Source or destination warehouse is required for adjustment."
#                 })

#             if self.from_warehouse_id and self.to_warehouse_id:
#                 raise ValidationError({
#                     "to_warehouse":
#                         "Adjustment cannot have both source and destination warehouses."
#                 })

#     def save(self, *args, **kwargs):
#         self.full_clean()
#         super().save(*args, **kwargs)




class RawMaterialDocument(models.Model):

    class DocumentType(models.TextChoices):
        DATASHEET = "DATASHEET", "Datasheet"
        SPECIFICATION = "SPECIFICATION", "Specification"
        TECHNICAL_DRAWING = "TECHNICAL_DRAWING", "Technical Drawing"
        MANUAL = "MANUAL", "Manual"
        CERTIFICATE = "CERTIFICATE", "Certificate"
        TEST_REPORT = "TEST_REPORT", "Test Report"
        WARRANTY = "WARRANTY", "Warranty"
        IMAGE = "IMAGE", "Image"
        OTHER = "OTHER", "Other"

    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.CASCADE,
        related_name="documents"
    )

    document_type = models.CharField(
        max_length=30,
        choices=DocumentType.choices
    )

    document = models.FileField(
        upload_to="raw_material_documents/"
    )

    title = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "raw_material_documents"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["raw_material"]),
            models.Index(fields=["document_type"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return (
            f"{self.raw_material.name} - "
            f"{self.get_document_type_display()}"
        )



import uuid

from django.core.exceptions import ValidationError
from django.db import models
from suppliers.models import Supplier


class RawMaterialStockMovement(models.Model):

    class MovementType(models.TextChoices):
        TRANSFER = "TRANSFER", "Transfer"
        STOCK_IN = "STOCK_IN", "Stock In"
        STOCK_OUT = "STOCK_OUT", "Stock Out"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    # Unique business transaction identifier
    transaction_number = models.CharField(
        max_length=40,
        unique=True,
        editable=False,
    )

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="raw_material_stock_movements",
    )

    raw_material = models.ForeignKey(
        RawMaterial,
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )

    # One transaction can contain multiple individual units.
    units = models.ManyToManyField(
        "RawMaterialUnit",
        blank=True,
        related_name="movements",
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MovementType.choices,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    # Supplier is required for supplier inward transactions.
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="raw_material_stock_movements",
    )

    from_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="raw_material_movements_from",
    )

    to_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="raw_material_movements_to",
    )

    # Transaction and purchasing details
    po_number = models.CharField(
        max_length=100,
        blank=True,
        null=True,
    )

    invoice_number = models.CharField(
        max_length=100,
        blank=True,
        null=True,
    )

    batch_number = models.CharField(
        max_length=100,
        blank=True,
        null=True,
    )

    transaction_date = models.DateField()

    quantity = models.PositiveIntegerField()

    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    remarks = models.TextField(
        blank=True,
        null=True,
    )

    document = models.ForeignKey(
        RawMaterialDocument,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "raw_material_stock_movement"
        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["raw_material"]),
            models.Index(fields=["movement_type"]),
            models.Index(fields=["status"]),
            models.Index(fields=["from_warehouse"]),
            models.Index(fields=["to_warehouse"]),
            models.Index(fields=["supplier"]),
            models.Index(fields=["transaction_date"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return (
            f"{self.transaction_number} - "
            f"{self.raw_material.name} - "
            f"{self.movement_type}"
        )

    def clean(self):
        super().clean()

        if self.raw_material_id and self.company_id:
            if self.raw_material.company_id != self.company_id:
                raise ValidationError({
                    "raw_material": (
                        "Raw material must belong to the selected company."
                    )
                })

        if self.supplier_id and self.company_id:
            if self.supplier.company_id != self.company_id:
                raise ValidationError({
                    "supplier": (
                        "Supplier must belong to the selected company."
                    )
                })

        if self.from_warehouse_id and self.company_id:
            if self.from_warehouse.company_id != self.company_id:
                raise ValidationError({
                    "from_warehouse": (
                        "Source warehouse must belong to the selected company."
                    )
                })

        if self.to_warehouse_id and self.company_id:
            if self.to_warehouse.company_id != self.company_id:
                raise ValidationError({
                    "to_warehouse": (
                        "Destination warehouse must belong to the selected company."
                    )
                })

        if self.quantity <= 0:
            raise ValidationError({
                "quantity": "Quantity must be greater than zero."
            })

        if self.unit_cost < 0:
            raise ValidationError({
                "unit_cost": "Unit cost cannot be negative."
            })

        if self.movement_type == self.MovementType.STOCK_IN:
            if not self.to_warehouse_id:
                raise ValidationError({
                    "to_warehouse": (
                        "Destination warehouse is required for stock in."
                    )
                })

            if self.from_warehouse_id:
                raise ValidationError({
                    "from_warehouse": (
                        "Source warehouse must be empty for stock in."
                    )
                })

            # if not self.supplier_id:
            #     raise ValidationError({
            #         "supplier": (
            #             "Supplier is required for inward stock."
            #         )
            #     })

        elif self.movement_type == self.MovementType.TRANSFER:
            if not self.from_warehouse_id:
                raise ValidationError({
                    "from_warehouse": (
                        "Source warehouse is required for transfer."
                    )
                })

            if not self.to_warehouse_id:
                raise ValidationError({
                    "to_warehouse": (
                        "Destination warehouse is required for transfer."
                    )
                })

            if self.from_warehouse_id == self.to_warehouse_id:
                raise ValidationError({
                    "to_warehouse": (
                        "Source and destination warehouses must differ."
                    )
                })

            if self.supplier_id:
                raise ValidationError({
                    "supplier": (
                        "Supplier must be empty for internal transfers."
                    )
                })

        elif self.movement_type == self.MovementType.STOCK_OUT:
            if not self.from_warehouse_id:
                raise ValidationError({
                    "from_warehouse": (
                        "Source warehouse is required for stock out."
                    )
                })

            if self.to_warehouse_id:
                raise ValidationError({
                    "to_warehouse": (
                        "Destination warehouse must be empty for stock out."
                    )
                })

            if self.supplier_id:
                raise ValidationError({
                    "supplier": (
                        "Supplier must be empty for stock out."
                    )
                })

        elif self.movement_type == self.MovementType.ADJUSTMENT:
            if bool(self.from_warehouse_id) == bool(self.to_warehouse_id):
                raise ValidationError({
                    "to_warehouse": (
                        "Adjustment requires exactly one warehouse: "
                        "source or destination."
                    )
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
