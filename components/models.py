from django.db import models
from products.models import Product
from organizations.models import Company

# ======================================================
#           COMPONENT CATEGORY MODEL
# ======================================================
class ComponentCategory(models.Model):
    company = models.ForeignKey(Company,on_delete=models.CASCADE,related_name="component_categories")
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=30, unique=True, editable=False)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "component_categories"
        ordering = ["name"]

        constraints = [
            models.UniqueConstraint(
                fields=["company", "name"],
                name="unique_component_category_per_company"
            )
        ]
        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["name"]),
            models.Index(fields=["code"]),
            models.Index(fields=["is_active"]),
        ]

    def save(self, *args, **kwargs):
        if not self.code:
            prefix = self.name.upper().replace(" ", "")[:4]

            last_category = (
                ComponentCategory.objects.filter(code__startswith=prefix)
                .order_by("-code")
                .first()
            )

            if last_category:
                last_number = int(last_category.code[len(prefix):])
                new_number = last_number + 1
            else:
                new_number = 1

            self.code = f"{prefix}-{new_number:03d}"

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} - {self.name}"
    
    
# ======================================================
#                  COMPONENT MODEL
# ======================================================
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

        constraints = [
            models.UniqueConstraint(
                fields=["product", "category", "component_name"],
                name="unique_component_per_product_category"
            )
        ]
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


    def save(self, *args, **kwargs):
        if not self.component_code:

            if self.component_type == "ELECTRONIC":
                prefix = "ELEC"
            elif self.component_type == "MECHANICAL":
                prefix = "MECH"

            last_component = (
                Component.objects.filter(
                    component_code__startswith=prefix
                )
                .order_by("-id")
                .first()
            )

            if last_component:
                last_number = int(
                    last_component.component_code.replace(prefix, "")
                )
                new_number = last_number + 1
            else:
                new_number = 1

            self.component_code = f"{prefix}{new_number:03d}"

        super().save(*args, **kwargs)


    def __str__(self):
        return f"{self.component_code} - {self.component_name}"


# ======================================================
#           COMPONENT DOCUMENT MODEL
# ======================================================
class ComponentDocument(models.Model):

    DOCUMENT_TYPE_CHOICES = [
        ("DATASHEET", "Datasheet"),
        ("DRAWING", "Drawing"),
        ("MANUAL", "Manual"),
        ("CERTIFICATE", "Certificate"),
        ("IMAGE", "Image"),
        ("OTHER", "Other"),
    ]

    company = models.ForeignKey(Company,on_delete=models.CASCADE,related_name="component_documents")
    component = models.ForeignKey(Component,on_delete=models.CASCADE,related_name="documents")
    document_name = models.CharField(max_length=255)
    document_type = models.CharField(max_length=20,choices=DOCUMENT_TYPE_CHOICES,default="OTHER")
    file = models.FileField(upload_to="components/documents/")
    version = models.CharField(max_length=20,blank=True,null=True)
    description = models.TextField(blank=True,null=True)
    is_active = models.BooleanField(default=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "component_documents"
        ordering = ["-uploaded_at"]

        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["component"]),
            models.Index(fields=["document_type"]),
        ]

    def __str__(self):
        return f"{self.component.component_name} - {self.document_name}"