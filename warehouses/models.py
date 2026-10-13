from django.core.exceptions import ValidationError
from django.db import models
import re
import unicodedata
from organizations.models import Company


# ==========================================================
#                       WAREHOUSE TYPE
# ==========================================================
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
        constraints = [models.UniqueConstraint(fields=["company", "name"], name="unique_company_warehouse_type")]

    def __str__(self):
        return self.name


# ==========================================================
#                       WAREHOUSE
# ==========================================================
class Warehouse(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"
        TEMPORARILY_CLOSED = "TEMPORARILY_CLOSED", "Temporarily Closed"

    class IssueMethod(models.TextChoices):
        FIFO = "FIFO", "FIFO"
        FEFO = "FEFO", "FEFO"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="warehouses")
    warehouse_type = models.ForeignKey(WarehouseType, on_delete=models.SET_NULL, null=True, blank=True, related_name="warehouses")
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.ACTIVE)
    business_unit = models.CharField(max_length=255, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    district = models.CharField(max_length=100, blank=True, null=True)
    state = models.CharField(max_length=100, blank=True, null=True)
    pin_code = models.CharField(max_length=20, blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True, default="India")
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    geofence_radius = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Geofence radius in meters")
    manager_name = models.CharField(max_length=255, blank=True, null=True)
    manager_employee_id = models.CharField(max_length=100, blank=True, null=True)
    manager_mobile = models.CharField(max_length=20, blank=True, null=True)
    manager_email = models.EmailField(blank=True, null=True)
    alternate_contact_name = models.CharField(max_length=255, blank=True, null=True)
    alternate_contact_mobile = models.CharField(max_length=20, blank=True, null=True)
    total_area = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    storage_capacity = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    current_utilization = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    number_of_racks = models.PositiveIntegerField(default=0)
    number_of_bins = models.PositiveIntegerField(default=0)
    inventory_categories_allowed = models.JSONField(default=list, blank=True)
    batch_tracking = models.BooleanField(default=False)
    serial_tracking = models.BooleanField(default=False)
    lot_tracking = models.BooleanField(default=False)
    issue_method = models.CharField(max_length=10, choices=IssueMethod.choices, default=IssueMethod.FIFO)
    minimum_stock_control = models.BooleanField(default=False)
    reorder_control = models.BooleanField(default=False)
    negative_stock_allowed = models.BooleanField(default=False)
    receiving_enabled = models.BooleanField(default=True)
    dispatch_enabled = models.BooleanField(default=True)
    warehouse_transfer_enabled = models.BooleanField(default=True)
    customer_dispatch_enabled = models.BooleanField(default=False)
    return_receiving_enabled = models.BooleanField(default=True)
    manufacturing_issue_enabled = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "warehouse"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["company", "name"], name="unique_warehouse_name_per_company"),
            models.UniqueConstraint(fields=["company", "code"], name="unique_warehouse_code_per_company"),
        ]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["status"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return self.name

    def generate_keyword(self):
        normalized_name = unicodedata.normalize("NFKD", self.name)
        normalized_name = normalized_name.encode("ascii", "ignore").decode("ascii")
        words = re.findall(r"[A-Za-z0-9]+", normalized_name)
        if not words:
            return "WH"
        ignored_words = {"warehouse", "store", "storage", "depot", "godown", "main"}
        useful_words = [word for word in words if word.lower() not in ignored_words]
        if useful_words:
            keyword = useful_words[0][:3]
        else:
            keyword = words[0][:3]
        return keyword.upper()

    def save(self, *args, **kwargs):
        if not self.code:
            keyword = self.generate_keyword()
            existing_codes = Warehouse.objects.filter(code__startswith=f"{keyword}-").values_list("code", flat=True)
            numbers = []
            for existing_code in existing_codes:
                try:
                    number = int(existing_code.split("-")[-1])
                    numbers.append(number)
                except (ValueError, IndexError):
                    continue
            next_number = max(numbers, default=0) + 1
            self.code = f"{keyword}-{next_number:03d}"
        super().save(*args, **kwargs)


# ==========================================================
#                  WAREHOUSE DOCUMENT
# ==========================================================
class WarehouseDocument(models.Model):
    class DocumentType(models.TextChoices):
        WAREHOUSE_PHOTO = "WAREHOUSE_PHOTO", "Warehouse Photo"
        LAYOUT_FLOOR_PLAN = "LAYOUT_FLOOR_PLAN", "Layout / Floor Plan"
        LEASE_OWNERSHIP = "LEASE_OWNERSHIP", "Lease / Ownership Document"
        OTHER = "OTHER", "Other Documents"

    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="documents")
    document_type = models.CharField(max_length=30, choices=DocumentType.choices)
    document = models.FileField(upload_to="warehouse_documents/")
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "warehouse_document"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.warehouse.name} - {self.get_document_type_display()}"


# =======================================================
#              WAREHOUSE DEPARTMENT / ZONE
# =======================================================
class WarehouseDepartment(models.Model):
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="departments")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True, null=True)
    photo = models.ImageField(upload_to="warehouse_departments/", blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "warehouse_department"
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["warehouse", "name"], name="unique_department_per_warehouse")]

    def __str__(self):
        return f"{self.warehouse.name} - {self.name}"

    def save(self, *args, **kwargs):
        if not self.code:
            warehouse_code = self.warehouse.code
            last_department = WarehouseDepartment.objects.filter(warehouse=self.warehouse).order_by("-id").first()
            if last_department and last_department.code:
                try:
                    last_number = int(last_department.code.split("-")[-1])
                    next_number = last_number + 1
                except (ValueError, IndexError):
                    next_number = 1
            else:
                next_number = 1
            self.code = f"{warehouse_code}-ZONE-{next_number:03d}"
        super().save(*args, **kwargs)


# =============================================================
#                           RACK
# =============================================================
class Rack(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="racks")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="racks")
    department = models.ForeignKey(WarehouseDepartment, on_delete=models.SET_NULL, null=True, blank=True, related_name="racks")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True, null=True)
    photo = models.ImageField(upload_to="racks/", blank=True, null=True)
    capacity = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "rack"
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["warehouse", "code"], name="unique_rack_code_per_warehouse")]
        indexes = [models.Index(fields=["is_active"])]

    def __str__(self):
        return f"{self.warehouse.name} - {self.name}"

    def clean(self):
        if self.warehouse and self.company_id and self.warehouse.company_id != self.company_id:
            raise ValidationError({"warehouse": "Rack warehouse must belong to the selected company."})
        if self.department and self.department.warehouse_id != self.warehouse_id:
            raise ValidationError({"department": "Department must belong to the selected warehouse."})

    def save(self, *args, **kwargs):
        self.full_clean()
        if not self.code:
            warehouse_code = self.warehouse.code
            last_rack = Rack.objects.filter(warehouse=self.warehouse).order_by("-id").first()
            if last_rack and last_rack.code:
                try:
                    last_number = int(last_rack.code.split("-")[-1])
                    next_number = last_number + 1
                except (ValueError, IndexError):
                    next_number = 1
            else:
                next_number = 1
            self.code = f"{warehouse_code}-RACK-{next_number:03d}"
        super().save(*args, **kwargs)

    @property
    def occupied(self):
        from components.models import ComponentSerial
        return ComponentSerial.objects.filter(
            rack=self, is_active=True, status=ComponentSerial.Status.AVAILABLE
        ).count()

    @property
    def available_capacity(self):
        if self.capacity is None:
            return None
        return max(self.capacity - self.occupied, 0)

    @property
    def is_full(self):
        if self.capacity is None:
            return False
        return self.occupied >= self.capacity


# =============================================================
#                           SHELF
# =============================================================
class Shelf(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="shelves")
    rack = models.ForeignKey(Rack, on_delete=models.CASCADE, related_name="shelves")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True, null=True)
    photo = models.ImageField(upload_to="shelves/", blank=True, null=True)
    capacity = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "shelf"
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["rack", "code"], name="unique_shelf_code_per_rack")]
        indexes = [models.Index(fields=["is_active"])]

    def __str__(self):
        return f"{self.rack.name} - {self.name}"

    def clean(self):
        if self.rack and self.company_id and self.rack.company_id != self.company_id:
            raise ValidationError({"rack": "Shelf rack must belong to the selected company."})

    def save(self, *args, **kwargs):
        self.full_clean()
        if not self.code:
            warehouse_code = self.rack.warehouse.code
            last_shelf = Shelf.objects.filter(rack=self.rack).order_by("-id").first()
            if last_shelf and last_shelf.code:
                try:
                    last_number = int(last_shelf.code.split("-")[-1])
                    next_number = last_number + 1
                except (ValueError, IndexError):
                    next_number = 1
            else:
                next_number = 1
            self.code = f"{warehouse_code}-SHELF-{next_number:03d}"
        super().save(*args, **kwargs)

    @property
    def occupied(self):
        from components.models import ComponentSerial
        return ComponentSerial.objects.filter(
            shelf=self, is_active=True, status=ComponentSerial.Status.AVAILABLE
        ).count()

    @property
    def available_capacity(self):
        if self.capacity is None:
            return None
        return max(self.capacity - self.occupied, 0)

    @property
    def is_full(self):
        if self.capacity is None:
            return False
        return self.occupied >= self.capacity


# =============================================================
#                           BIN
# =============================================================
class Bin(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="bins")
    shelf = models.ForeignKey(Shelf, on_delete=models.CASCADE, related_name="bins")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True, null=True)
    photo = models.ImageField(upload_to="bins/", blank=True, null=True)
    capacity = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "bin"
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["shelf", "code"], name="unique_bin_code_per_shelf")]
        indexes = [models.Index(fields=["is_active"])]

    def __str__(self):
        return f"{self.shelf.name} - {self.name}"

    def clean(self):
        if self.shelf and self.company_id and self.shelf.company_id != self.company_id:
            raise ValidationError({"shelf": "Bin shelf must belong to the selected company."})

    def save(self, *args, **kwargs):
        self.full_clean()
        if not self.code:
            warehouse_code = self.shelf.rack.warehouse.code
            last_bin = Bin.objects.filter(shelf=self.shelf).order_by("-id").first()
            if last_bin and last_bin.code:
                try:
                    last_number = int(last_bin.code.split("-")[-1])
                    next_number = last_number + 1
                except (ValueError, IndexError):
                    next_number = 1
            else:
                next_number = 1
            self.code = f"{warehouse_code}-BIN-{next_number:03d}"
        super().save(*args, **kwargs)

    @property
    def occupied(self):
        from components.models import ComponentSerial
        return ComponentSerial.objects.filter(
            bin=self, is_active=True, status=ComponentSerial.Status.AVAILABLE
        ).count()

    @property
    def available_capacity(self):
        if self.capacity is None:
            return None
        return max(self.capacity - self.occupied, 0)

    @property
    def is_full(self):
        if self.capacity is None:
            return False
        return self.occupied >= self.capacity