from django.core.exceptions import ValidationError
from django.db import models

from organizations.models import Company
from warehouses.models import Warehouse


class ProductCategory(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="products_category")
    category_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_category"
        constraints = [
            models.UniqueConstraint(fields=["company", "category_name"], name="unique_company_category")
        ]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["category_name"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return self.category_name


class LifecycleStageChoices(models.TextChoices):
    PROTOTYPE = "PROTOTYPE", "Prototype"


class TrlChoices(models.TextChoices):
    TRL_1 = "TRL 1", "TRL 1"
    TRL_2 = "TRL 2", "TRL 2"
    TRL_3 = "TRL 3", "TRL 3"
    TRL_4 = "TRL 4", "TRL 4"
    TRL_5 = "TRL 5", "TRL 5"
    TRL_6 = "TRL 6", "TRL 6"
    TRL_7 = "TRL 7", "TRL 7"
    TRL_8 = "TRL 8", "TRL 8"
    TRL_9 = "TRL 9", "TRL 9"


class StatusChoices(models.TextChoices):
    IN_DEVELOPMENT = "IN DEVELOPMENT", "In Development"
    RELEASED = "RELEASED", "Released"


class ProductStatusChoices(models.TextChoices):
    PROTOTYPE = "IN DESIGN", "In Design"
    LAB_TESTING = "LAB TESTING", "Lab Testing"
    MAINTENANCE = "MAINTENANCE", "Maintenance"


class Product(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="products")
    product_category = models.ForeignKey(ProductCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")

    product_code = models.CharField(max_length=50, editable=False, null=True, blank=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    product_serial_num = models.CharField(max_length=255, blank=True)
    product_version = models.CharField(max_length=255, blank=True)
    bom_version = models.CharField(max_length=50, blank=True)
    lifecycle_stage = models.CharField(max_length=20, choices=LifecycleStageChoices.choices, blank=True)
    current_trl = models.CharField(max_length=100, choices=TrlChoices.choices)
    target_trl = models.CharField(max_length=100, choices=TrlChoices.choices)
    project_name = models.CharField(max_length=50)
    lead_engineer = models.CharField(max_length=50)
    design_owner = models.CharField(max_length=50, blank=True)
    start_date = models.DateField(blank=True, null=True)
    target_date = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=StatusChoices.choices, default=StatusChoices.IN_DEVELOPMENT)
    product_status = models.CharField(max_length=20, choices=ProductStatusChoices.choices)

    model_number = models.CharField(max_length=50, blank=True)
    part_number = models.CharField(max_length=50, blank=True)
    firmware_version = models.CharField(max_length=20, blank=True)
    hardware_version = models.CharField(max_length=50, blank=True)
    processor = models.CharField(max_length=30, blank=True)
    memory = models.CharField(max_length=30, blank=True)
    storage = models.CharField(max_length=30, blank=True)
    power_supply = models.CharField(max_length=100, blank=True)
    connectivity = models.CharField(max_length=50, blank=True)
    interfaces = models.TextField(blank=True)
    enclosure_type = models.CharField(max_length=50, blank=True)
    dimensions = models.TextField(blank=True)

    sku = models.CharField(max_length=100, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    qr_code = models.CharField(max_length=255, blank=True)
    expire_date = models.DateField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product"
        constraints = [
            models.UniqueConstraint(fields=["company", "product_code"], name="unique_company_product_code"),
            models.UniqueConstraint(fields=["company", "sku"], condition=~models.Q(sku=""), name="unique_company_sku_not_empty"),
        ]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["product_code"]),
            models.Index(fields=["sku"]),
            models.Index(fields=["name"]),
            models.Index(fields=["product_category"]),
            models.Index(fields=["status"]),
            models.Index(fields=["product_status"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.product_code} - {self.name}"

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
        if self.product_category_id and self.company_id:
            if self.product_category.company_id != self.company_id:
                raise ValidationError({
                    "product_category": "Product category must belong to the selected company."
                })

        if self.start_date and self.target_date and self.target_date < self.start_date:
            raise ValidationError({
                "target_date": "Target date cannot be earlier than start date."
            })

        if self.price < 0:
            raise ValidationError({
                "price": "Price cannot be negative."
            })

        if self.cost_price < 0:
            raise ValidationError({
                "cost_price": "Cost price cannot be negative."
            })

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()

        if not self.product_code:
            prefix = self.name.upper().replace(" ", "").replace("-", "").replace("_", "")[:4]

            if not prefix:
                prefix = "PROD"

            last_product = Product.objects.filter(
                company=self.company,
                product_code__startswith=f"{prefix}-",
            ).order_by("-id").first()

            if last_product:
                try:
                    last_number = int(last_product.product_code.split("-")[-1])
                except (ValueError, IndexError):
                    last_number = 0

                new_number = last_number + 1
            else:
                new_number = 1

            self.product_code = f"{prefix}-{new_number:04d}"

        self.full_clean()
        super().save(*args, **kwargs)


class ProductComponent(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="required_components")
    component = models.ForeignKey("components.Component", on_delete=models.CASCADE, related_name="required_for_products")
    quantity = models.DecimalField(max_digits=12, decimal_places=2, default=1)
    unit = models.CharField(max_length=20, default="PCS")
    is_optional = models.BooleanField(default=False)
    remarks = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_component"
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["product", "component"], name="unique_product_component")
        ]
        indexes = [
            models.Index(fields=["product"]),
            models.Index(fields=["component"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.component.component_name}"

    def clean(self):
        if self.product_id and self.component_id:
            if self.product.company_id != self.component.company_id:
                raise ValidationError({
                    "component": "Component must belong to the same company as the product."
                })

        if self.quantity <= 0:
            raise ValidationError({
                "quantity": "Quantity must be greater than zero."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class ProductRawMaterial(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="required_raw_materials")
    raw_material = models.ForeignKey("raw_materials.RawMaterial", on_delete=models.CASCADE, related_name="required_for_products")
    quantity = models.DecimalField(max_digits=12, decimal_places=2, default=1)
    unit = models.CharField(max_length=20)
    is_optional = models.BooleanField(default=False)
    remarks = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_raw_material"
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["product", "raw_material"], name="unique_product_raw_material")
        ]
        indexes = [
            models.Index(fields=["product"]),
            models.Index(fields=["raw_material"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.raw_material.name}"

    def clean(self):
        if self.product_id and self.raw_material_id:
            if self.product.company_id != self.raw_material.company_id:
                raise ValidationError({
                    "raw_material": "Raw material must belong to the same company as the product."
                })

        if self.quantity <= 0:
            raise ValidationError({
                "quantity": "Quantity must be greater than zero."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class SequenceGenerator(models.Model):
    ENTITY_CHOICES = [
        ("PRODUCT", "Product"),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="sequences")
    entity_name = models.CharField(max_length=50, choices=ENTITY_CHOICES)
    next_sequence = models.PositiveBigIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "sequence_generator"
        constraints = [
            models.UniqueConstraint(fields=["company", "entity_name"], name="unique_company_entity_sequence")
        ]

    def __str__(self):
        return f"{self.company.company_name} - {self.entity_name}"


class ProductWarehouseStock(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="warehouse_stocks")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="product_stocks")
    department = models.ForeignKey("warehouses.WarehouseDepartment", on_delete=models.SET_NULL, null=True, blank=True, related_name="product_stocks")
    rack = models.ForeignKey("warehouses.Rack", on_delete=models.SET_NULL, null=True, blank=True, related_name="product_stocks")
    shelf = models.ForeignKey("warehouses.Shelf", on_delete=models.SET_NULL, null=True, blank=True, related_name="product_stocks")
    quantity = models.PositiveIntegerField(default=0)
    reserved_quantity = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_warehouse_stock"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["product", "warehouse"], name="unique_product_warehouse_stock")
        ]
        indexes = [
            models.Index(fields=["product"]),
            models.Index(fields=["warehouse"]),
            models.Index(fields=["department"]),
            models.Index(fields=["rack"]),
            models.Index(fields=["shelf"]),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.warehouse.name}"

    @property
    def available_quantity(self):
        return self.quantity - self.reserved_quantity

    def clean(self):
        if self.product_id and self.warehouse_id:
            if self.product.company_id != self.warehouse.company_id:
                raise ValidationError({
                    "warehouse": "Warehouse must belong to the same company as the product."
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


class ProductStockMovement(models.Model):
    MOVEMENT_TYPE_CHOICES = [
        ("TRANSFER", "Transfer"),
        ("STOCK_IN", "Stock In"),
        ("STOCK_OUT", "Stock Out"),
        ("ADJUSTMENT", "Adjustment"),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="product_stock_movements")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="stock_movements")
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPE_CHOICES, default="TRANSFER")
    from_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="product_stock_movements_from")
    to_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="product_stock_movements_to")
    quantity = models.PositiveIntegerField()
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "product_stock_movement"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["product"]),
            models.Index(fields=["movement_type"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.movement_type} - {self.quantity}"

    def clean(self):
        if self.company_id and self.product_id:
            if self.product.company_id != self.company_id:
                raise ValidationError({
                    "product": "Product must belong to the selected company."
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

        if self.from_warehouse_id and self.to_warehouse_id:
            if self.from_warehouse_id == self.to_warehouse_id:
                raise ValidationError({
                    "to_warehouse": "Source and destination warehouses cannot be the same."
                })

        if self.quantity <= 0:
            raise ValidationError({
                "quantity": "Quantity must be greater than zero."
            })

        if self.movement_type == "TRANSFER":
            if not self.from_warehouse_id or not self.to_warehouse_id:
                raise ValidationError({
                    "movement_type": "Transfer requires both source and destination warehouses."
                })

        if self.movement_type == "STOCK_IN":
            if not self.to_warehouse_id:
                raise ValidationError({
                    "to_warehouse": "Destination warehouse is required for stock in."
                })

        if self.movement_type == "STOCK_OUT":
            if not self.from_warehouse_id:
                raise ValidationError({
                    "from_warehouse": "Source warehouse is required for stock out."
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class ProductDocument(models.Model):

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

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="documents")
    document_type = models.CharField(max_length=30, choices=DocumentType.choices)
    document = models.FileField(upload_to="product_documents/")
    title = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_documents"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["product"]),
            models.Index(fields=["document_type"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.get_document_type_display()}"