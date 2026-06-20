from django.db import models
from organizations.models import Location

class AssetCategory(models.Model):
    name = models.CharField(max_length=100,unique=True)
    description = models.TextField(blank=True,null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "asset_categories"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return self.name
    

class Asset(models.Model):

    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("UNDER_MAINTENANCE", "Under Maintenance"),
        ("BREAKDOWN", "Breakdown"),
        ("RETIRED", "Retired"),
    ]

    asset_code = models.CharField(max_length=100,unique=True,db_index=True)
    name = models.CharField(max_length=255,db_index=True)
    category = models.ForeignKey(AssetCategory,on_delete=models.SET_NULL,null=True,related_name="assets")
    location = models.ForeignKey(Location,on_delete=models.CASCADE,related_name="assets")
    manufacturer = models.CharField(max_length=255,blank=True,null=True)
    model_number = models.CharField(max_length=255,blank=True,null=True)
    serial_number = models.CharField(max_length=255,blank=True,null=True,unique=True)
    installation_date = models.DateField(blank=True,null=True)
    purchase_date = models.DateField(blank=True,null=True)
    warranty_expiry = models.DateField(blank=True,null=True)
    criticality = models.CharField(
        max_length=20,
        choices=[
            ("LOW", "Low"),
            ("MEDIUM", "Medium"),
            ("HIGH", "High"),
            ("CRITICAL", "Critical"),
        ],
        default="MEDIUM"
    )

    status = models.CharField(max_length=50,choices=STATUS_CHOICES,default="ACTIVE")
    description = models.TextField(blank=True,null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "assets"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["asset_code"]),
            models.Index(fields=["name"]),
            models.Index(fields=["category"]),
            models.Index(fields=["location"]),
            models.Index(fields=["status"]),
            models.Index(fields=["criticality"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["category", "status"]),
            models.Index(fields=["location", "status"]),
        ]

    def __str__(self):
        return f"{self.asset_code} - {self.name}"
    
class AssetDocument(models.Model):

    asset = models.ForeignKey(Asset,on_delete=models.CASCADE,related_name="documents")
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to="assets/documents/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "asset_documents"
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["uploaded_at"]),
            models.Index(fields=["asset", "uploaded_at"]),
        ]

    def __str__(self):
        return self.title

class AssetImage(models.Model):

    asset = models.ForeignKey(Asset,on_delete=models.CASCADE,related_name="images")
    image = models.ImageField(upload_to="assets/images/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "asset_images"
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["uploaded_at"]),
            models.Index(fields=["asset", "uploaded_at"]),
        ]

    def __str__(self):
        return f"{self.asset.asset_code}"

class AssetStatusHistory(models.Model):

    asset = models.ForeignKey(Asset,on_delete=models.CASCADE,related_name="status_history")
    old_status = models.CharField(max_length=50)
    new_status = models.CharField(max_length=50)
    remarks = models.TextField(blank=True,null=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "asset_status_history"
        ordering = ["-changed_at"]
        indexes = [
            models.Index(fields=["asset"]),
            models.Index(fields=["old_status"]),
            models.Index(fields=["new_status"]),
            models.Index(fields=["changed_at"]),
            models.Index(fields=["asset", "changed_at"]),
            models.Index(fields=["asset", "new_status"]),
        ]

    def __str__(self):
        return (
            f"{self.asset.asset_code} : "
            f"{self.old_status} -> {self.new_status}"
        )
