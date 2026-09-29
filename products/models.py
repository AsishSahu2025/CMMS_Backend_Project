from django.core.exceptions import ValidationError
from django.db import models
from organizations.models import Company
from warehouses.models import Warehouse, WarehouseDepartment, Rack, Shelf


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
            models.UniqueConstraint(
                fields=["company", "category_name"],
                name="unique_company_category"
            )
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

    # ========== Location ==========
    warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")
    department = models.ForeignKey(WarehouseDepartment, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")
    rack = models.ForeignKey(Rack, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")
    shelf = models.ForeignKey(Shelf, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")

    # ========== Product Info ==========
    product_uid = models.CharField(max_length=50)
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

    # ========== Technical Details ==========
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

    # ========== Inventory Information ==========
    sku = models.CharField(max_length=100, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    image = models.ImageField(upload_to="products/", blank=True, null=True)
    qr_code = models.CharField(max_length=255, blank=True)
    expire_date = models.DateField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product"
        constraints = [
            models.UniqueConstraint(fields=["company", "sku"], condition=~models.Q(sku=""), name="unique_company_sku_not_empty")
        ]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["product_uid"]),
            models.Index(fields=["sku"]),
            models.Index(fields=["name"]),
            models.Index(fields=["product_category"]),
            models.Index(fields=["warehouse"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return self.name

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
                raise ValidationError({"product_category": "Product category must belong to the selected company."})

        if self.warehouse_id and self.company_id:
            if self.warehouse.company_id != self.company_id:
                raise ValidationError({"warehouse": "Warehouse must belong to the selected company."})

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
            models.UniqueConstraint(
                fields=["company", "entity_name"],
                name="unique_company_entity_sequence"
            )
        ]

    def __str__(self):
        return f"{self.company.company_name} - {self.entity_name}"


class ProductWarehouseStock(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="warehouse_stocks")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="product_stocks")
    department = models.ForeignKey(WarehouseDepartment, on_delete=models.SET_NULL, null=True, blank=True, related_name="product_stocks")
    rack = models.ForeignKey(Rack, on_delete=models.SET_NULL, null=True, blank=True, related_name="product_stocks")
    shelf = models.ForeignKey(Shelf, on_delete=models.SET_NULL, null=True, blank=True, related_name="product_stocks")
    quantity = models.PositiveIntegerField(default=0)
    reserved_quantity = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_warehouse_stock"
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["product", "warehouse"],
                name="unique_product_warehouse_stock"
            )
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

        if self.product and self.warehouse:
            if self.product.company_id != self.warehouse.company_id:
                raise ValidationError(
                    {
                        "warehouse":
                        "Warehouse must belong to the same company as the product."
                    }
                )

        if self.department:
            if self.department.warehouse_id != self.warehouse_id:
                raise ValidationError(
                    {
                        "department":
                        "Department must belong to the selected warehouse."
                    }
                )

        if self.rack:
            if self.rack.warehouse_id != self.warehouse_id:
                raise ValidationError(
                    {
                        "rack":
                        "Rack must belong to the selected warehouse."
                    }
                )

        if self.shelf:
            if self.rack_id is None:
                raise ValidationError(
                    {
                        "shelf":
                        "Rack is required when shelf is selected."
                    }
                )

            if self.shelf.rack_id != self.rack_id:
                raise ValidationError(
                    {
                        "shelf":
                        "Shelf must belong to the selected rack."
                    }
                )

        if self.reserved_quantity > self.quantity:
            raise ValidationError(
                {
                    "reserved_quantity":
                    "Reserved quantity cannot be greater than quantity."
                }
            )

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
    to_warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True,blank=True, related_name="product_stock_movements_to")
    quantity = models.PositiveIntegerField()
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:

        db_table = "product_stock_movement"

        ordering = ["-created_at"]

    def __str__(self):

        return (
            f"{self.product.name} - "
            f"{self.movement_type} - "
            f"{self.quantity}"
        )