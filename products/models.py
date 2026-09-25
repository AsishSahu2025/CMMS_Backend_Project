from django.core.exceptions import ValidationError
from django.db import models
from organizations.models import Company
from warehouses.models import Warehouse

# Create your models here.
class ProductCategory(models.Model):
    company = models.ForeignKey(Company,on_delete=models.CASCADE,related_name="products_category")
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
    warehouse = models.ForeignKey(Warehouse, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")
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
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product"

    def __str__(self):
        return self.name

    def clean(self):
        if self.product_category and self.company_id:
            if self.product_category.company_id != self.company_id:
                raise ValidationError(
                    {"product_category": "Product category must belong to the selected company."}
                )

        if self.warehouse and self.company_id:
            if self.warehouse.company_id != self.company_id:
                raise ValidationError(
                    {"warehouse": "Warehouse must belong to the selected company."}
                )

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
    