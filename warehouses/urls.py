from django.urls import path

from .views import (
    WarehouseCreateAPIView,
    WarehouseExportAPIView,
    WarehouseListAPIView,
    WarehouseDetailAPIView,
    WarehouseUpdateAPIView,
    WarehouseDeleteAPIView,
    RackCreateAPIView,
    RackListAPIView,
    RackRetrieveAPIView,
    RackUpdateAPIView,
    RackDeleteAPIView,
)


urlpatterns = [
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
    #                           RACKS
    # =======================================================
    path("rack/create/", RackCreateAPIView.as_view(), name="rack-create"),
    path("rack/list/", RackListAPIView.as_view(), name="rack-list"),
    path("rack/<int:pk>/", RackRetrieveAPIView.as_view(), name="rack-retrieve"),
    path("rack/update/<int:pk>/", RackUpdateAPIView.as_view(), name="rack-update"),
    path("rack/delete/<int:pk>/", RackDeleteAPIView.as_view(), name="rack-delete"),
]