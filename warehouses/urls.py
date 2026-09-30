from django.urls import path

from .views import (
    AllWarehouseTypeView,
    WarehouseCreateAPIView,
    WarehouseExportAPIView,
    WarehouseListAPIView,
    WarehouseDetailAPIView,
    WarehouseTypeAddAPIView,
    WarehouseTypeDeleteView,
    WarehouseTypeDetailView,
    WarehouseTypeUpdateView,
    WarehouseUpdateAPIView,
    WarehouseDeleteAPIView,
    WarehouseDepartmentCreateAPIView,
    WarehouseDepartmentListAPIView,
    WarehouseDepartmentDetailAPIView,
    WarehouseDepartmentUpdateAPIView,
    WarehouseDepartmentDeleteAPIView,
    RackCreateAPIView,
    RackListAPIView,
    RackRetrieveAPIView,
    RackUpdateAPIView,
    RackDeleteAPIView,
    ShelfCreateAPIView,
    ShelfListAPIView,
    ShelfRetrieveAPIView,
    ShelfUpdateAPIView,
    ShelfDeleteAPIView,
)


urlpatterns = [
    # =======================================================
    #                       WAREHOUSES TYPE
    # =======================================================
    path("type/",AllWarehouseTypeView.as_view(),name="warehouse-type-list",),
    path("type/add/",WarehouseTypeAddAPIView.as_view(),name="warehouse-type-add",),
    path("type/<int:pk>/",WarehouseTypeDetailView.as_view(),name="warehouse-type-detail",),
    path("type/<int:pk>/update/",WarehouseTypeUpdateView.as_view(),name="warehouse-type-update",),
    path("type/<int:pk>/delete/",WarehouseTypeDeleteView.as_view(),name="warehouse-type-delete",),
    # =======================================================
    #                       WAREHOUSES
    # =======================================================
    path("create/", WarehouseCreateAPIView.as_view(), name="warehouse-create"),
    path("", WarehouseListAPIView.as_view(), name="warehouse-list"),
    path("<int:pk>/", WarehouseDetailAPIView.as_view(), name="warehouse-detail"),
    path("<int:pk>/update/", WarehouseUpdateAPIView.as_view(), name="warehouse-update"),
    path("<int:pk>/delete/", WarehouseDeleteAPIView.as_view(), name="warehouse-delete"),
    path("export/", WarehouseExportAPIView.as_view(), name="warehouse-export"),

    # =======================================================
    #                WAREHOUSE DEPARTMENTS
    # =======================================================
    path("department/create/", WarehouseDepartmentCreateAPIView.as_view(), name="warehouse-department-create"),
    path("department/list/", WarehouseDepartmentListAPIView.as_view(), name="warehouse-department-list"),
    path("department/<int:pk>/", WarehouseDepartmentDetailAPIView.as_view(), name="warehouse-department-detail"),
    path("department/update/<int:pk>/", WarehouseDepartmentUpdateAPIView.as_view(), name="warehouse-department-update"),
    path("department/delete/<int:pk>/", WarehouseDepartmentDeleteAPIView.as_view(), name="warehouse-department-delete"),

    # =======================================================
    #                           RACKS
    # =======================================================
    path("rack/create/", RackCreateAPIView.as_view(), name="rack-create"),
    path("rack/list/", RackListAPIView.as_view(), name="rack-list"),
    path("rack/<int:pk>/", RackRetrieveAPIView.as_view(), name="rack-retrieve"),
    path("rack/update/<int:pk>/", RackUpdateAPIView.as_view(), name="rack-update"),
    path("rack/delete/<int:pk>/", RackDeleteAPIView.as_view(), name="rack-delete"),

    # =======================================================
    #                          SHELVES
    # =======================================================
    path("shelf/create/", ShelfCreateAPIView.as_view(), name="shelf-create"),
    path("shelf/list/", ShelfListAPIView.as_view(), name="shelf-list"),
    path("shelf/<int:pk>/", ShelfRetrieveAPIView.as_view(), name="shelf-retrieve"),
    path("shelf/update/<int:pk>/", ShelfUpdateAPIView.as_view(), name="shelf-update"),
    path("shelf/delete/<int:pk>/", ShelfDeleteAPIView.as_view(), name="shelf-delete"),
]