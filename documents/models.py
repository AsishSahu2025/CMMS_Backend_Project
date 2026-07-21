from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

from organizations.models import Company


# ==========================================================
#                  DOCUMENT MODEL
# ==========================================================
class Document(models.Model):

    DOCUMENT_TYPE_CHOICES = [
        ("DATASHEET", "Datasheet"),
        ("DRAWING", "Drawing"),
        ("MANUAL", "Manual"),
        ("CERTIFICATE", "Certificate"),
        ("IMAGE", "Image"),
        ("REPORT", "Report"),
        ("SPECIFICATION", "Specification"),
        ("INVOICE", "Invoice"),
        ("OTHER", "Other"),
    ]

    company = models.ForeignKey(Company,on_delete=models.CASCADE,related_name="documents",)
    content_type = models.ForeignKey(ContentType,on_delete=models.CASCADE,related_name="documents",)
    object_id = models.PositiveBigIntegerField()
    content_object = GenericForeignKey("content_type","object_id",)
    document_name = models.CharField(max_length=255)
    document_type = models.CharField(max_length=30,choices=DOCUMENT_TYPE_CHOICES,default="OTHER",)
    file = models.FileField(upload_to="documents/")
    version = models.CharField(max_length=20,blank=True,null=True,)
    description = models.TextField(blank=True,null=True,)
    is_active = models.BooleanField(default=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "documents"

        ordering = [
            "-uploaded_at"
        ]

        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["content_type", "object_id"]),
            models.Index(fields=["document_type"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.document_name} ({self.document_type})"