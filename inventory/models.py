from django.db import models
from organizations.models import Company
from products.models import Product, ProductCategory


class InventoryProduct(models.Model):
    STATUS_CHOICES = [
        ("AVAILABLE", "Available"),
        ("STOCK_LOW", "Stock Low"),
        ("STOCK_OUT", "Stock Out"),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="inventory_products")
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name="inventory", null=True, blank=True)
    category = models.ForeignKey(ProductCategory, on_delete=models.SET_NULL, null=True, blank=True)
    supplier = models.ForeignKey("suppliers.Supplier", on_delete=models.SET_NULL, null=True, blank=True)

    sku = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    stock_quantity = models.PositiveIntegerField(default=0)
    reserved_quantity = models.PositiveIntegerField(default=0)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="AVAILABLE")
    image = models.ImageField(upload_to="inventory/", blank=True, null=True)
    qr_code = models.CharField(max_length=255, blank=True)
    expire_date = models.DateField(blank=True, null=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "inventory_product"
        unique_together = ("company", "sku")

    def __str__(self):
        if self.product:
            return self.product.name
        return self.sku

    @property
    def available_quantity(self):
        return self.stock_quantity - self.reserved_quantity