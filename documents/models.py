from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from organizations.models import Company


class Document(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="documents",)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE,)
    object_id = models.PositiveBigIntegerField()
    content_object = GenericForeignKey("content_type", "object_id",)
    document_name = models.CharField(max_length=255)
    file = models.FileField(upload_to="documents/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "documents"
        ordering = ["-uploaded_at"]

        indexes = [
            models.Index(fields=["company"]),
            models.Index(fields=["content_type", "object_id"]),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            try:
                old_document = Document.objects.get(pk=self.pk)
                if old_document.file and old_document.file != self.file:
                    old_document.file.delete(save=False)
            except Document.DoesNotExist:
                pass

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.file:
            self.file.delete(save=False)

        super().delete(*args, **kwargs)

    def __str__(self):
        return self.document_name