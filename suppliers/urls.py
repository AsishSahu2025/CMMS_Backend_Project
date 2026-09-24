from django.urls import path
from .views import (SupplierCreateAPIView, 
                    SupplierListAPIView, 
                    SupplierDetailAPIView, 
                    SupplierUpdateAPIView, 
                    SupplierDeleteAPIView
)

urlpatterns = [
    path("create/", SupplierCreateAPIView.as_view(), name="supplier-create"),
    path("", SupplierListAPIView.as_view(), name="supplier-list"),
    path("<int:pk>/", SupplierDetailAPIView.as_view(), name="supplier-detail"),
    path("<int:pk>/update/", SupplierUpdateAPIView.as_view(), name="supplier-update"),
    path("<int:pk>/delete/", SupplierDeleteAPIView.as_view(), name="supplier-delete"),
]