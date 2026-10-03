from django.urls import path

from .views import (
    WarehouseDepartmentListView,
    WarehouseExportView,
    WarehouseTypeListCreateView,
    WarehouseTypeDetailView,
    WarehouseListCreateView,
    WarehouseDetailView,
    WarehouseDocumentListCreateView,
    WarehouseDocumentDetailView,
    WarehouseDepartmentListCreateView,
    WarehouseDepartmentDetailView,
    RackListCreateView,
    RackDetailView,
    ShelfListCreateView,
    ShelfDetailView,
    BinListCreateView,
    BinDetailView,
)


urlpatterns = [
    # =======================================================
    #                       WAREHOUSE TYPE
    # =======================================================
    path("type/", WarehouseTypeListCreateView.as_view(), name="warehouse-type-list"),
    path("type/<int:pk>/", WarehouseTypeDetailView.as_view(), name="warehouse-type-detail"),

    # =======================================================
    #                       WAREHOUSES
    # =======================================================
    path("", WarehouseListCreateView.as_view(), name="warehouse-list"),
    path("<int:pk>/", WarehouseDetailView.as_view(), name="warehouse-detail"),
    path("export/", WarehouseExportView.as_view(), name="warehouse-export"),

    # =======================================================
    #                  WAREHOUSE DOCUMENTS
    # =======================================================
    path("document/", WarehouseDocumentListCreateView.as_view(), name="warehouse-document-list"),
    path("document/<int:pk>/", WarehouseDocumentDetailView.as_view(), name="warehouse-document-detail"),

    # =======================================================
    #                WAREHOUSE DEPARTMENTS
    # =======================================================
    path("department/", WarehouseDepartmentListCreateView.as_view(), name="warehouse-department-list"),
    path("department/<int:pk>/", WarehouseDepartmentDetailView.as_view(), name="warehouse-department-detail"),
    path("<int:warehouse_id>/department/", WarehouseDepartmentListView.as_view(), name="warehouse-department-list-by-warehouse"),

    # =======================================================
    #                           RACKS
    # =======================================================
    path("rack/", RackListCreateView.as_view(), name="rack-list"),
    path("rack/<int:pk>/", RackDetailView.as_view(), name="rack-detail"),

    # =======================================================
    #                          SHELVES
    # =======================================================
    path("shelf/", ShelfListCreateView.as_view(), name="shelf-list"),
    path("shelf/<int:pk>/", ShelfDetailView.as_view(), name="shelf-detail"),

    # =======================================================
    #                            BINS
    # =======================================================
    path("bin/", BinListCreateView.as_view(), name="bin-list"),
    path("bin/<int:pk>/", BinDetailView.as_view(), name="bin-detail"),
]