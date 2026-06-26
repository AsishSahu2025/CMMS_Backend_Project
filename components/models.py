from django.db import models
from products.models import Product
from organizations.models import Company

class ComponentCategory(models.Model):
    company = models.ForeignKey(Company,on_delete=models.CASCADE,related_name="component_categories")
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=30, unique=True)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "component_categories"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["name"]),
            models.Index(fields=["code"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return self.name
    

class Component(models.Model):

    COMPONENT_TYPE_CHOICES = [
        ("ELECTRONIC", "Electronic"),
        ("MECHANICAL", "Mechanical"),
    ]

    PRIORITY_CHOICES = [
        ("LOW", "Low"),
        ("MEDIUM", "Medium"),
        ("HIGH", "High"),
        ("CRITICAL", "Critical"),
    ]

    STATUS_CHOICES = [
        ("PLANNED", "Planned"),
        ("IN_DESIGN", "In Design"),
        ("IN_PROGRESS", "In Progress"),
        ("UNDER_TESTING", "Under Testing"),
        ("COMPLETED", "Completed"),
    ]
    company = models.ForeignKey(Company,on_delete=models.CASCADE,related_name="components")
    product = models.ForeignKey(Product,on_delete=models.CASCADE,related_name="components")
    category = models.ForeignKey(ComponentCategory,on_delete=models.SET_NULL,null=True,blank=True,related_name="components")
    component_name = models.CharField(max_length=255)
    component_code = models.CharField(max_length=100, unique=True)
    component_type = models.CharField(max_length=20,choices=COMPONENT_TYPE_CHOICES)
    description = models.TextField(blank=True, null=True)
    target_spec_rating = models.CharField(max_length=255,blank=True,null=True)
    manufacturer = models.CharField(max_length=255, blank=True, null=True)
    part_number = models.CharField(max_length=100, blank=True, null=True)
    quantity = models.PositiveIntegerField(default=1)
    # responsible_engineer = models.ForeignKey(User,on_delete=models.SET_NULL,null=True,blank=True,related_name="assigned_components")
    priority = models.CharField(max_length=20,choices=PRIORITY_CHOICES,default="MEDIUM")
    status = models.CharField(max_length=30,choices=STATUS_CHOICES,default="PLANNED")
    remarks = models.TextField(blank=True, null=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "components"
        ordering = ["component_name"]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["component_name"]),
            models.Index(fields=["component_code"]),
            models.Index(fields=["product"]),
            models.Index(fields=["category"]),
            models.Index(fields=["status"]),
            models.Index(fields=["priority"]),
            models.Index(fields=["component_type"]),
            models.Index(fields=["product", "status"]),
            models.Index(fields=["category", "status"]),
        ]

    def __str__(self):
        return f"{self.component_code} - {self.component_name}"