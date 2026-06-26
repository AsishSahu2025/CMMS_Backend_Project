from django.db import models
from organizations.models import Company

# Create your models here.
class ProductCategory(models.Model):
    company = models.ForeignKey(Company,on_delete=models.CASCADE,related_name="products_category")
    category_name = models.CharField(max_length=255,unique=True)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_category"
        unique_together = ("company","category_name")

    def __str__(self):
        return self.category_name


class Product(models.Model):
    company = models.ForeignKey(Company,on_delete=models.CASCADE,related_name="products")
    product_category = models.ForeignKey(ProductCategory,on_delete=models.SET_NULL,null=True,blank=True,related_name="products")
    product_uid = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)

    class Meta:
        db_table = "product"
        unique_together = ("company", "name")

    def __str__(self):
        return self.name