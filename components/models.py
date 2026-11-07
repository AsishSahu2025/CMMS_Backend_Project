from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from organizations.models import Company
from warehouses.models import Rack, Shelf, Warehouse, WarehouseDepartment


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
            models.UniqueConstraint(fields=["company", "name"], name="unique_component_category_per_company"),
            models.UniqueConstraint(fields=["company", "code"], name="unique_component_category_code_per_company"),
        ]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["name"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.code:
            prefix = self.name.upper().replace(" ", "").replace("-", "").replace("_", "")[:4]
            if not prefix:
                prefix = "CAT"

            last_category = ComponentCategory.objects.filter(
                company=self.company,
                code__startswith=f"{prefix}-"
            ).order_by("-id").first()

            if last_category:
                try:
                    last_number = int(last_category.code.split("-")[-1])
                except (ValueError, IndexError):
                    last_number = 0
                new_number = last_number + 1
            else:
                new_number = 1

            self.code = f"{prefix}-{new_number:03d}"

        super().save(*args, **kwargs)


class Component(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"
        UNDER_DEVELOPMENT = "UNDER_DEVELOPMENT", "Under Development"
        OBSOLETE = "OBSOLETE", "Obsolete"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="components")
    category = models.ForeignKey(ComponentCategory, on_delete=models.CASCADE, related_name="components")
    component_name = models.CharField(max_length=255)
    component_code = models.CharField(max_length=50, editable=False, null=True, blank=True)
    part_number = models.CharField(max_length=100, blank=True, null=True)
    manufacturer = models.CharField(max_length=255, blank=True, null=True)
    model_number = models.CharField(max_length=100, blank=True, null=True)
    device = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    target_spec_rating = models.CharField(max_length=255, blank=True, null=True)
    responsible_engineer = models.CharField(max_length=255, blank=True, null=True)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.ACTIVE)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "components"
        ordering = ["component_name"]
        constraints = [
            models.UniqueConstraint(fields=["company", "component_name"], name="unique_component_name_per_company"),
            models.UniqueConstraint(fields=["company", "component_code"], name="unique_component_code_per_company"),
        ]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["category"]),
            models.Index(fields=["component_name"]),
            models.Index(fields=["component_code"]),
            models.Index(fields=["part_number"]),
            models.Index(fields=["manufacturer"]),
            models.Index(fields=["status"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.component_code} - {self.component_name}"

    def clean(self):
        if self.category_id and self.company_id:
            if self.category.company_id != self.company_id:
                raise ValidationError({
                    "category": "Component category must belong to the selected company."
                })

    def save(self, *args, **kwargs):
        self.full_clean()

        if not self.component_code:
            prefix = self.component_name.upper().replace(" ", "").replace("-", "").replace("_", "")[:4]
            if not prefix:
                prefix = "CMP"

            last_component = Component.objects.filter(
                company=self.company,
                component_code__startswith=f"{prefix}-"
            ).order_by("-id").first()

            if last_component:
                try:
                    last_number = int(last_component.component_code.split("-")[-1])
                except (ValueError, IndexError):
                    last_number = 0
                new_number = last_number + 1
            else:
                new_number = 1

            self.component_code = f"{prefix}-{new_number:04d}"

        super().save(*args, **kwargs)


class ComponentDocument(models.Model):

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

    component = models.ForeignKey(Component, on_delete=models.CASCADE, related_name="documents")
    document_type = models.CharField(max_length=30, choices=DocumentType.choices)
    document = models.FileField(upload_to="component_documents/")
    title = models.CharField(max_length=255, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "component_documents"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["component"]),
            models.Index(fields=["document_type"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.component.component_name} - {self.get_document_type_display()}"


class ComponentWarehouseStock(models.Model):

    class UnitOfMeasure(models.TextChoices):
        PCS = "PCS", "Pieces"
        KG = "KG", "Kilogram"
        GRAM = "GRAM", "Gram"
        LITER = "LITER", "Liter"
        METER = "METER", "Meter"
        SET = "SET", "Set"
        BOX = "BOX", "Box"
        PACK = "PACK", "Pack"

    component = models.ForeignKey(Component, on_delete=models.CASCADE, related_name="warehouse_stocks")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="component_stocks")
    department = models.ForeignKey(
        WarehouseDepartment, on_delete=models.SET_NULL, null=True, blank=True, related_name="component_stocks"
    )
    rack = models.ForeignKey(Rack, on_delete=models.SET_NULL, null=True, blank=True, related_name="component_stocks")
    shelf = models.ForeignKey(Shelf, on_delete=models.SET_NULL, null=True, blank=True, related_name="component_stocks")
    quantity = models.PositiveIntegerField(default=0)
    unit_of_measure = models.CharField(max_length=20, choices=UnitOfMeasure.choices, default=UnitOfMeasure.PCS)
    reserved_quantity = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=0)
    maximum_stock_level = models.PositiveIntegerField(default=0)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "component_warehouse_stock"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["component", "warehouse"],
                name="unique_component_warehouse_stock"
            ),
        ]
        indexes = [
            models.Index(fields=["component"]),
            models.Index(fields=["warehouse"]),
            models.Index(fields=["department"]),
            models.Index(fields=["rack"]),
            models.Index(fields=["shelf"]),
            models.Index(fields=["unit_of_measure"]),
        ]

    def __str__(self):
        return f"{self.component.component_name} - {self.warehouse.name}"

    @property
    def available_quantity(self):
        return self.quantity - self.reserved_quantity

    @property
    def is_stock_low(self):
        return self.available_quantity <= self.reorder_level

    def clean(self):
        if self.component_id and self.warehouse_id:
            if self.component.company_id != self.warehouse.company_id:
                raise ValidationError({
                    "warehouse": "Warehouse must belong to the same company as the component."
                })

        if self.department_id:
            if not self.warehouse_id:
                raise ValidationError({"warehouse": "Warehouse is required when department is selected."})
            if self.department.warehouse_id != self.warehouse_id:
                raise ValidationError({"department": "Department must belong to the selected warehouse."})

        if self.rack_id:
            if not self.warehouse_id:
                raise ValidationError({"warehouse": "Warehouse is required when rack is selected."})
            if self.rack.warehouse_id != self.warehouse_id:
                raise ValidationError({"rack": "Rack must belong to the selected warehouse."})

        if self.shelf_id:
            if not self.rack_id:
                raise ValidationError({"rack": "Rack is required when shelf is selected."})
            if self.shelf.rack_id != self.rack_id:
                raise ValidationError({"shelf": "Shelf must belong to the selected rack."})

        if self.reserved_quantity > self.quantity:
            raise ValidationError({
                "reserved_quantity": "Reserved quantity cannot be greater than quantity."
            })

        if self.maximum_stock_level and self.reorder_level > self.maximum_stock_level:
            raise ValidationError({
                "reorder_level": "Reorder level cannot be greater than maximum stock level."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class ComponentSerial(models.Model):

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        RESERVED = "RESERVED", "Reserved"
        ISSUED = "ISSUED", "Issued"
        DAMAGED = "DAMAGED", "Damaged"
        SCRAPPED = "SCRAPPED", "Scrapped"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="component_serials")
    component = models.ForeignKey(Component, on_delete=models.CASCADE, related_name="serials")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="component_serials")
    department = models.ForeignKey(
        WarehouseDepartment, on_delete=models.SET_NULL, null=True, blank=True, related_name="component_serials"
    )
    rack = models.ForeignKey(Rack, on_delete=models.SET_NULL, null=True, blank=True, related_name="component_serials")
    shelf = models.ForeignKey(Shelf, on_delete=models.SET_NULL, null=True, blank=True, related_name="component_serials")
    stock_movement = models.ForeignKey(
        "ComponentStockMovement", on_delete=models.SET_NULL, null=True, blank=True, related_name="serials"
    )
    serial_number = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    batch_number = models.CharField(max_length=100, blank=True, null=True)
    received_date = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "component_serials"
        constraints = [
            models.UniqueConstraint(
                fields=["company", "serial_number"],
                name="unique_component_serial_per_company"
            ),
        ]
        indexes = [
            models.Index(fields=["component"]),
            models.Index(fields=["warehouse"]),
            models.Index(fields=["serial_number"]),
            models.Index(fields=["status"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.component.component_code} - {self.serial_number}"


class ComponentStockMovement(models.Model):

    class MovementType(models.TextChoices):
        TRANSFER = "TRANSFER", "Transfer"
        STOCK_IN = "STOCK_IN", "Stock In"
        STOCK_OUT = "STOCK_OUT", "Stock Out"
        RETURN = "RETURN", "Return"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="component_stock_movements")
    component = models.ForeignKey(Component, on_delete=models.CASCADE, related_name="stock_movements")
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    from_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="component_movements_from")
    to_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="component_movements_to")

    supplier = models.ForeignKey("suppliers.Supplier", on_delete=models.SET_NULL, null=True, blank=True, related_name="component_stock_movements")
    po_number = models.CharField(max_length=100, blank=True, null=True)
    invoice_number = models.CharField(max_length=100, blank=True, null=True)
    transaction_no = models.CharField(max_length=100,  editable=False,  null=True,  blank=True)
    quantity = models.PositiveIntegerField()
    batch_number = models.CharField(max_length=100, editable=False, null=True, blank=True)
    transaction_date = models.DateTimeField(default=timezone.now)
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "component_stock_movement"
        ordering = ["-transaction_date"]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["component"]),
            models.Index(fields=["movement_type"]),
            models.Index(fields=["from_warehouse"]),
            models.Index(fields=["to_warehouse"]),
            models.Index(fields=["supplier"]),
            models.Index(fields=["transaction_date"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["batch_number"]),
            models.Index(fields=["po_number"]),
            models.Index(fields=["invoice_number"]),
            models.Index(fields=["transaction_no"])
        ]

    def __str__(self):
            return f"{self.component.component_name} - {self.movement_type} - {self.quantity}"

    def clean(self):
        if self.component_id and self.company_id:
            if self.component.company_id != self.company_id:
                raise ValidationError(
                    {"component": "Component must belong to the selected company."}
                )

        if self.from_warehouse_id and self.company_id:
            if self.from_warehouse.company_id != self.company_id:
                raise ValidationError(
                    {
                        "from_warehouse": "Source warehouse must belong to the selected company."
                    }
                )

        if self.to_warehouse_id and self.company_id:
            if self.to_warehouse.company_id != self.company_id:
                raise ValidationError(
                    {
                        "to_warehouse": "Destination warehouse must belong to the selected company."
                    }
                )

        if self.quantity <= 0:
            raise ValidationError({"quantity": "Quantity must be greater than zero."})

        if self.movement_type == self.MovementType.TRANSFER:
            if not self.from_warehouse_id:
                raise ValidationError(
                    {"from_warehouse": "Source warehouse is required for transfer."}
                )
            if not self.to_warehouse_id:
                raise ValidationError(
                    {"to_warehouse": "Destination warehouse is required for transfer."}
                )
            if self.from_warehouse_id == self.to_warehouse_id:
                raise ValidationError(
                    {
                        "to_warehouse": "Source and destination warehouse cannot be the same."
                    }
                )

        elif self.movement_type == self.MovementType.STOCK_IN:
            if not self.to_warehouse:
                raise ValidationError({
                    "to_warehouse": "Destination warehouse is required."
                })

            if self.supplier and self.from_warehouse:
                raise ValidationError({
                    "from_warehouse": "Source warehouse cannot be provided when supplier is selected."
                })

        elif self.movement_type == self.MovementType.STOCK_OUT:
            if not self.from_warehouse_id:
                raise ValidationError(
                    {"from_warehouse": "Source warehouse is required for stock out."}
                )
            if self.to_warehouse_id:
                raise ValidationError(
                    {
                        "to_warehouse": "Destination warehouse should not be provided for stock out."
                    }
                )

        elif self.movement_type == self.MovementType.RETURN:
            if not self.to_warehouse_id:
                raise ValidationError(
                    {"to_warehouse": "Destination warehouse is required for return."}
                )

        elif self.movement_type == self.MovementType.ADJUSTMENT:
            if not self.to_warehouse_id and not self.from_warehouse_id:
                raise ValidationError(
                    {"warehouse": "Warehouse is required for adjustment."}
                )
            if self.from_warehouse_id and self.to_warehouse_id:
                raise ValidationError(
                    {
                        "to_warehouse": "Adjustment cannot have both source and destination warehouses."
                    }
                )

    def _generate_serial_numbers(self, quantity):
        prefix = self.component.component_code or "CMP"

        last_serial = (
            ComponentSerial.objects.filter(
                company=self.company,
                component=self.component,
                serial_number__startswith=f"{prefix}-",
            )
            .order_by("-id")
            .first()
        )

        start = 1
        if last_serial:
            try:
                start = int(last_serial.serial_number.rsplit("-", 1)[-1]) + 1
            except (ValueError, IndexError):
                start = 1

        return [f"{prefix}-{start + i:06d}" for i in range(quantity)]

    def _update_warehouse_stock(self):
        qty = self.quantity

        if self.movement_type == self.MovementType.STOCK_IN:
            stock, _ = ComponentWarehouseStock.objects.get_or_create(
                component=self.component,
                warehouse=self.to_warehouse,
                defaults={"quantity": 0},
            )
            stock.quantity += qty
            stock.save(update_fields=["quantity", "updated_at"])

        elif self.movement_type == self.MovementType.RETURN:
            stock, _ = ComponentWarehouseStock.objects.get_or_create(
                component=self.component,
                warehouse=self.to_warehouse,
                defaults={"quantity": 0},
            )
            stock.quantity += qty
            stock.save(update_fields=["quantity", "updated_at"])

            serial_numbers = getattr(self, "_return_serial_numbers", None)
            if serial_numbers is not None:
                if serial_numbers:
                    serials = list(
                        ComponentSerial.objects.select_for_update().filter(
                            company=self.company,
                            component=self.component,
                            serial_number__in=serial_numbers,
                            status=ComponentSerial.Status.ISSUED,
                            is_active=True,
                        )
                    )
                else:
                    serials = list(
                        ComponentSerial.objects.select_for_update()
                        .filter(
                            company=self.company,
                            component=self.component,
                            status=ComponentSerial.Status.ISSUED,
                            is_active=True,
                        )
                        .order_by("id")[:qty]
                    )

                if len(serials) < qty:
                    raise ValidationError(
                        {
                            "quantity": (
                                f"Not enough ISSUED serials to return. "
                                f"Found: {len(serials)}, requested: {qty}."
                            )
                        }
                    )

                for serial in serials:
                    serial.status = ComponentSerial.Status.AVAILABLE
                    serial.warehouse = self.to_warehouse
                    serial.stock_movement = self
                    if getattr(self, "_return_department_id", None):
                        serial.department_id = self._return_department_id
                    if getattr(self, "_return_rack_id", None):
                        serial.rack_id = self._return_rack_id
                    if getattr(self, "_return_shelf_id", None):
                        serial.shelf_id = self._return_shelf_id

                ComponentSerial.objects.bulk_update(
                    serials,
                    [
                        "status",
                        "warehouse",
                        "stock_movement",
                        "department",
                        "rack",
                        "shelf",
                        "updated_at",
                    ],
                )

        elif self.movement_type == self.MovementType.STOCK_OUT:
            stock = (
                ComponentWarehouseStock.objects.select_for_update()
                .filter(
                    component=self.component,
                    warehouse=self.from_warehouse,
                )
                .first()
            )

            available = stock.available_quantity if stock else 0
            if not stock or available < qty:
                raise ValidationError(
                    {
                        "quantity": (
                            f"Insufficient stock. Available: {available}, "
                            f"requested: {qty}."
                        )
                    }
                )

            stock.quantity -= qty
            if stock.reserved_quantity > stock.quantity:
                stock.reserved_quantity = stock.quantity
            stock.save(update_fields=["quantity", "reserved_quantity", "updated_at"])

            serials = list(
                ComponentSerial.objects.select_for_update()
                .filter(
                    company=self.company,
                    component=self.component,
                    warehouse=self.from_warehouse,
                    status=ComponentSerial.Status.AVAILABLE,
                    is_active=True,
                )
                .order_by("id")[:qty]
            )

            for serial in serials:
                serial.status = ComponentSerial.Status.ISSUED
                serial.stock_movement = self

            if serials:
                ComponentSerial.objects.bulk_update(
                    serials, ["status", "stock_movement", "updated_at"]
                )

        elif self.movement_type == self.MovementType.TRANSFER:
            transfer_serials = getattr(self, "_transfer_serial_numbers", None)

            if transfer_serials:
                serials = list(
                    ComponentSerial.objects.select_for_update().filter(
                        company=self.company,
                        component=self.component,
                        warehouse=self.from_warehouse,
                        serial_number__in=list(transfer_serials),
                        status=ComponentSerial.Status.AVAILABLE,
                        is_active=True,
                    )
                )
                found = {s.serial_number for s in serials}
                missing = [s for s in transfer_serials if s not in found]
                if missing:
                    raise ValidationError(
                        {
                            "serial_numbers": (
                                "Serials not available in source warehouse: "
                                + ", ".join(missing)
                            )
                        }
                    )
                if len(serials) != qty:
                    raise ValidationError(
                        {
                            "serial_numbers": (
                                f"Expected {qty} serials, found {len(serials)} "
                                "available in source warehouse."
                            )
                        }
                    )
            else:
                serials = list(
                    ComponentSerial.objects.select_for_update()
                    .filter(
                        company=self.company,
                        component=self.component,
                        warehouse=self.from_warehouse,
                        status=ComponentSerial.Status.AVAILABLE,
                        is_active=True,
                    )
                    .order_by("id")[:qty]
                )
                if len(serials) < qty:
                    raise ValidationError(
                        {
                            "quantity": (
                                f"Not enough AVAILABLE serials in source warehouse. "
                                f"Found: {len(serials)}, requested: {qty}."
                            )
                        }
                    )

            from_stock = (
                ComponentWarehouseStock.objects.select_for_update()
                .filter(
                    component=self.component,
                    warehouse=self.from_warehouse,
                )
                .first()
            )
            available = from_stock.available_quantity if from_stock else 0
            if not from_stock or available < qty:
                raise ValidationError(
                    {
                        "quantity": (
                            f"Insufficient stock in source warehouse. "
                            f"Available: {available}, requested: {qty}."
                        )
                    }
                )

            from_stock.quantity -= qty
            if from_stock.reserved_quantity > from_stock.quantity:
                from_stock.reserved_quantity = from_stock.quantity
            from_stock.save(
                update_fields=["quantity", "reserved_quantity", "updated_at"]
            )

            to_stock, _ = ComponentWarehouseStock.objects.get_or_create(
                component=self.component,
                warehouse=self.to_warehouse,
                defaults={"quantity": 0},
            )
            to_stock.quantity += qty
            to_stock.save(update_fields=["quantity", "updated_at"])

            for serial in serials:
                serial.warehouse = self.to_warehouse
                serial.stock_movement = self

            ComponentSerial.objects.bulk_update(
                serials, ["warehouse", "stock_movement", "updated_at"]
            )

        elif self.movement_type == self.MovementType.ADJUSTMENT:
            warehouse = self.to_warehouse or self.from_warehouse
            stock, _ = ComponentWarehouseStock.objects.get_or_create(
                component=self.component,
                warehouse=warehouse,
                defaults={"quantity": 0},
            )

            if self.to_warehouse and not self.from_warehouse:
                stock.quantity += qty
            elif self.from_warehouse and not self.to_warehouse:
                if stock.available_quantity < qty:
                    raise ValidationError(
                        {
                            "quantity": (
                                f"Insufficient stock. Available: {stock.available_quantity}, "
                                f"requested decrease: {qty}."
                            )
                        }
                    )
                stock.quantity -= qty
                if stock.reserved_quantity > stock.quantity:
                    stock.reserved_quantity = stock.quantity
            else:
                raise ValidationError(
                    {
                        "warehouse": (
                            "Adjustment needs exactly one of "
                            "to_warehouse or from_warehouse."
                        )
                    }
                )

            stock.save(update_fields=["quantity", "reserved_quantity", "updated_at"])

    def _create_serials(self):
        if self.movement_type != self.MovementType.STOCK_IN:
            return
        if getattr(self, "_skip_create_serials", False):
            return
        if not self.to_warehouse:
            return

        serial_numbers = self._generate_serial_numbers(self.quantity)
        serials = [
            ComponentSerial(
                company=self.company,
                component=self.component,
                warehouse=self.to_warehouse,
                stock_movement=self,
                serial_number=sn,
                status=ComponentSerial.Status.AVAILABLE,
                batch_number=self.batch_number,
                received_date=self.transaction_date,
            )
            for sn in serial_numbers
        ]
        ComponentSerial.objects.bulk_create(serials)

    def save(self, *args, **kwargs):
        self.full_clean()

        date_prefix = timezone.now().strftime("%Y%m%d")

        if not self.batch_number:
            last_batch = (
                ComponentStockMovement.objects.filter(
                    company=self.company,
                    batch_number__startswith=f"BATCH-{date_prefix}-",
                )
                .order_by("-id")
                .first()
            )
            if last_batch:
                try:
                    last_batch_number = int(last_batch.batch_number.split("-")[-1])
                except (ValueError, IndexError):
                    last_batch_number = 0
            else:
                last_batch_number = 0
            self.batch_number = f"BATCH-{date_prefix}-{last_batch_number + 1:04d}"

        if not self.transaction_no:
            prefix_map = {
                self.MovementType.STOCK_IN: "INW",
                self.MovementType.STOCK_OUT: "ISS",
                self.MovementType.TRANSFER: "TRF",
                self.MovementType.RETURN: "RET",
                self.MovementType.ADJUSTMENT: "ADJ",
            }
            prefix = prefix_map.get(self.movement_type, "MOV")

            last_txn = (
                ComponentStockMovement.objects.filter(
                    company=self.company,
                    movement_type=self.movement_type,
                    transaction_no__startswith=f"{prefix}-",
                )
                .order_by("-id")
                .first()
            )
            if last_txn:
                try:
                    last_number = int(last_txn.transaction_no.split("-")[-1])
                except (ValueError, IndexError):
                    last_number = 0
            else:
                last_number = 0
            self.transaction_no = f"{prefix}-{date_prefix}-{last_number + 1:04d}"

        with transaction.atomic():
            super().save(*args, **kwargs)
            self._update_warehouse_stock()
            self._create_serials()