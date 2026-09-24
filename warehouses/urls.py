from django.urls import path

from .views import (
    WarehouseCreateAPIView,
    WarehouseExportAPIView,
    WarehouseListAPIView,
    WarehouseDetailAPIView,
    WarehouseUpdateAPIView,
    WarehouseDeleteAPIView,
)


urlpatterns = [
    path("create/", WarehouseCreateAPIView.as_view(), name="warehouse-create"),
    path("", WarehouseListAPIView.as_view(), name="warehouse-list"),
    path("<int:pk>/", WarehouseDetailAPIView.as_view(), name="warehouse-detail"),
    path("<int:pk>/update/", WarehouseUpdateAPIView.as_view(), name="warehouse-update"),
    path("<int:pk>/delete/", WarehouseDeleteAPIView.as_view(), name="warehouse-delete"),
    path("export/", WarehouseExportAPIView.as_view(), name="warehouse-export",),
]