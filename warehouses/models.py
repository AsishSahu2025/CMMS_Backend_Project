from django.db import models
from organizations.models import Company


class Warehouse(models.Model):
    TYPE_CHOICES = [
        ("MAIN", "Main Warehouse"),
        ("SECONDARY", "Secondary"),
        ("RETAIL", "Retail Store"),
        ("DISTRIBUTION", "Distribution Center"),
        ("STORAGE", "Storage"),
        ("OTHER", "Other"),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="warehouses")
    name = models.CharField(max_length=255)
    address = models.TextField(blank=True, null=True)
    warehouse_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="MAIN")
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "warehouse"
        unique_together = ("company", "name")
        ordering = ["-created_at"]

    def __str__(self):
        return self.name