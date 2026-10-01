from django.urls import path

from .views import (
    RawMaterialListCreateView,
    RawMaterialDetailView,
    RawMaterialWarehouseStockListCreateView,
    RawMaterialWarehouseStockDetailView,
    RawMaterialStockMovementListCreateView,
    RawMaterialStockMovementDetailView,
)


urlpatterns = [
    path("", RawMaterialListCreateView.as_view(), name="raw-material-list-create"),
    path("<int:pk>/", RawMaterialDetailView.as_view(), name="raw-material-detail"),

    path("stocks/", RawMaterialWarehouseStockListCreateView.as_view(), name="raw-material-stock-list-create"),
    path("stocks/<int:pk>/", RawMaterialWarehouseStockDetailView.as_view(), name="raw-material-stock-detail"),

    path("movements/", RawMaterialStockMovementListCreateView.as_view(), name="raw-material-movement-list-create"),
    path("movements/<int:pk>/", RawMaterialStockMovementDetailView.as_view(), name="raw-material-movement-detail"),
]