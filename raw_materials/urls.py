from django.urls import path

from .views import (
    RawMaterialAddAPIView,
    AllRawMaterialView,
    RawMaterialDetailView,
    RawMaterialUpdateView,
    RawMaterialDeleteView,
    RawMaterialWarehouseStockListAPIView,
    RawMaterialWarehouseStockCreateAPIView,
    RawMaterialStockMovementListAPIView,
    RawMaterialStockTransferAPIView,
)


urlpatterns = [
    path("", AllRawMaterialView.as_view(), name="raw-material-list",),
    path("add/", RawMaterialAddAPIView.as_view(), name="raw-material-add",),
    path("<int:pk>/", RawMaterialDetailView.as_view(),name="raw-material-detail",),
    path("<int:pk>/update/", RawMaterialUpdateView.as_view(), name="raw-material-update",),
    path("<int:pk>/delete/", RawMaterialDeleteView.as_view(), name="raw-material-delete",),
    path("warehouse-stock/", RawMaterialWarehouseStockListAPIView.as_view(), name="raw-material-warehouse-stock-list",),
    path("warehouse-stock/add/", RawMaterialWarehouseStockCreateAPIView.as_view(), name="raw-material-warehouse-stock-add",),
    path("stock-movements/", RawMaterialStockMovementListAPIView.as_view(), name="raw-material-stock-movement-list",),
    path("stock-transfer/", RawMaterialStockTransferAPIView.as_view(), name="raw-material-stock-transfer",),
]