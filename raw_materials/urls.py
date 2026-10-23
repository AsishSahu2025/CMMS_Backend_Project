from django.urls import path

from .views import (
    RawMaterialListCreateView,
    RawMaterialDetailView,
    RawMaterialStockInListCreateView,
    RawMaterialStockOutListCreateView,
    RawMaterialWarehouseStockExportView,
    RawMaterialWarehouseStockImportView,
    RawMaterialWarehouseStockListCreateView,
    RawMaterialWarehouseStockDetailView,
    RawMaterialStockMovementListCreateView,
    RawMaterialRestoreView, RawMaterialUnitListView,
    GoodsReceiptCreateView, RawMaterialMovementListView, RawMaterialStockMovementDetailView, RawMaterialInternalTransferView, WarehouseRawMaterialStockListView,
    RawMaterialStockOutView
)


urlpatterns = [
    path("", RawMaterialListCreateView.as_view(), name="raw-material-list-create"),
    path("<int:pk>/", RawMaterialDetailView.as_view(), name="raw-material-detail"),

    path("stocks/", RawMaterialWarehouseStockListCreateView.as_view(), name="raw-material-stock-list-create"),
    path("stocks/<int:pk>/", RawMaterialWarehouseStockDetailView.as_view(), name="raw-material-stock-detail"),

    path("movements/", RawMaterialStockMovementListCreateView.as_view(), name="raw-material-movement-list-create"),
    path("movements/<int:pk>/", RawMaterialMovementListView.as_view(), name="raw-material-movement-detail"),

    path("stock-in/", RawMaterialStockInListCreateView.as_view(), name="raw-material-stock-in",),
    path("stock-out/", RawMaterialStockOutListCreateView.as_view(), name="raw-material-stock-out",),

    path("import/", RawMaterialWarehouseStockImportView.as_view(),),
    path("export/", RawMaterialWarehouseStockExportView.as_view(),),

    path("<int:pk>/restore/", RawMaterialRestoreView.as_view()),
    path("raw-material-units/",RawMaterialUnitListView.as_view(),name="raw-material-unit-list"),
    path("warehouse-transactions/goods-receipt/",GoodsReceiptCreateView.as_view(),name="goods-receipt-create"),
    path("movements-transaction/<int:transaction_id>/",RawMaterialStockMovementDetailView.as_view(),name="raw-material-movement-detail"),
    path("warehouse-transactions/internal-transfer/",RawMaterialInternalTransferView.as_view(),name="raw-material-internal-transfer"),
    path("warehouse-stocks/",WarehouseRawMaterialStockListView.as_view(),name="warehouse-raw-material-stocks"),
    path("warehouse-transactions/goods-issued/",RawMaterialStockOutView.as_view(),name="raw-material-stock-out")
]