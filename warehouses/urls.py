from django.urls import path

from .views import (
    WarehouseDepartmentListView,
    WarehouseExportView,
    WarehouseTypeListCreateView,
    WarehouseTypeDetailView,
    WarehouseTypeDeletedListView,
    WarehouseTypeRestoreView,
    WarehouseListCreateView,
    WarehouseDetailView,
    WarehouseDeletedListView,
    WarehouseRestoreView,
    WarehouseDocumentListCreateView,
    WarehouseDocumentDetailView,
    WarehouseDocumentDeletedListView,
    WarehouseDocumentRestoreView,
    WarehouseDepartmentListCreateView,
    WarehouseDepartmentDetailView,
    WarehouseDepartmentDeletedListView,
    WarehouseDepartmentRestoreView,
    RackListCreateView,
    RackDetailView,
    RackDeletedListView,
    RackRestoreView,
    ShelfListCreateView,
    ShelfDetailView,
    ShelfDeletedListView,
    ShelfRestoreView,
)


urlpatterns = [
    # =======================================================
    #                       WAREHOUSE TYPE
    # =======================================================
    path("type/", WarehouseTypeListCreateView.as_view(), name="warehouse-type-list"),
    path("type/<int:pk>/", WarehouseTypeDetailView.as_view(), name="warehouse-type-detail"),
    path("type/deleted/", WarehouseTypeDeletedListView.as_view(), name="warehouse-type-deleted-list"),
    path("type/<int:pk>/restore/", WarehouseTypeRestoreView.as_view(), name="warehouse-type-restore"),

    # =======================================================
    #                       WAREHOUSES
    # =======================================================
    path("", WarehouseListCreateView.as_view(), name="warehouse-list"),
    path("<int:pk>/", WarehouseDetailView.as_view(), name="warehouse-detail"),
    path("export/", WarehouseExportView.as_view(), name="warehouse-export"),
    path("deleted/", WarehouseDeletedListView.as_view(), name="warehouse-deleted-list"),
    path("<int:pk>/restore/", WarehouseRestoreView.as_view(), name="warehouse-restore"),

    # =======================================================
    #                  WAREHOUSE DOCUMENTS
    # =======================================================
    path("document/", WarehouseDocumentListCreateView.as_view(), name="warehouse-document-list"),
    path("document/<int:pk>/", WarehouseDocumentDetailView.as_view(), name="warehouse-document-detail"),
    path("document/deleted/", WarehouseDocumentDeletedListView.as_view(), name="warehouse-document-deleted-list"),
    path("document/<int:pk>/restore/", WarehouseDocumentRestoreView.as_view(), name="warehouse-document-restore"),

    # =======================================================
    #                WAREHOUSE DEPARTMENTS
    # =======================================================
    path("department/", WarehouseDepartmentListCreateView.as_view(), name="warehouse-department-list"),
    path("department/<int:pk>/", WarehouseDepartmentDetailView.as_view(), name="warehouse-department-detail"),
    path("<int:warehouse_id>/department/", WarehouseDepartmentListView.as_view(), name="warehouse-department-list-by-warehouse"),
    path("department/deleted/", WarehouseDepartmentDeletedListView.as_view(), name="warehouse-department-deleted-list"),
    path("department/<int:pk>/restore/", WarehouseDepartmentRestoreView.as_view(), name="warehouse-department-restore"),

    # =======================================================
    #                           RACKS
    # =======================================================
    path("rack/", RackListCreateView.as_view(), name="rack-list"),
    path("rack/<int:pk>/", RackDetailView.as_view(), name="rack-detail"),
    path("rack/deleted/", RackDeletedListView.as_view(), name="rack-deleted-list"),
    path("rack/<int:pk>/restore/", RackRestoreView.as_view(), name="rack-restore"),

    # =======================================================
    #                          SHELVES
    # =======================================================
    path("shelf/", ShelfListCreateView.as_view(), name="shelf-list"),
    path("shelf/<int:pk>/", ShelfDetailView.as_view(), name="shelf-detail"),
    path("shelf/deleted/", ShelfDeletedListView.as_view(), name="shelf-deleted-list"),
    path("shelf/<int:pk>/restore/", ShelfRestoreView.as_view(), name="shelf-restore"),
]