from django.db import models
from organizations.models import *

# Create your models here.
class ProductCategory(models.Model):
    category_name = models.CharField(max_length=255,unique=True)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    company = models.ForeignKey(Company,on_delete=models.CASCADE)

    class Meta:
        db_table = "product_category"
        unique_together = ("company","category_name")

    def __str__(self):
        return self.category_name