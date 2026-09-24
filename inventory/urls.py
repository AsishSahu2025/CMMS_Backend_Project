from django.urls import path
from .views import (InventoryProductCreateAPIView, 
                    InventoryProductExportAPIView, 
                    InventoryProductImportAPIView, 
                    InventoryProductListAPIView, 
                    InventoryProductDetailAPIView, 
                    InventoryProductUpdateAPIView, 
                    InventoryProductDeleteAPIView, 
                    InventoryProductSummaryAPIView,
)

urlpatterns = [
    path("create/", InventoryProductCreateAPIView.as_view(), name="inventory-product-create"),
    path("", InventoryProductListAPIView.as_view(), name="inventory-product-list"),
    path("summary/", InventoryProductSummaryAPIView.as_view(), name="inventory-product-summary"),
    path("<int:pk>/", InventoryProductDetailAPIView.as_view(), name="inventory-product-detail"),
    path("<int:pk>/update/", InventoryProductUpdateAPIView.as_view(), name="inventory-product-update"),
    path("<int:pk>/delete/", InventoryProductDeleteAPIView.as_view(), name="inventory-product-delete"),
    path("import/", InventoryProductImportAPIView.as_view(), name="inventory-product-import",),
    path("export/", InventoryProductExportAPIView.as_view(), name="inventory-product-export"),
]