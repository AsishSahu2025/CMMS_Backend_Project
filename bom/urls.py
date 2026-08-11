from django.urls import path

from .views import (
    BOMCreateAPIView,
    BOMDownloadPDFAPIView,
    BOMListAPIView,
    BOMRetrieveAPIView,
    BOMUpdateAPIView,
    BOMDeleteAPIView,
)


urlpatterns = [
    path("create/",BOMCreateAPIView.as_view(),name="bom-create",),
    path("list/",BOMListAPIView.as_view(),name="bom-list",),
    path("<int:pk>/",BOMRetrieveAPIView.as_view(),name="bom-retrieve",),
    path("update/<int:pk>/",BOMUpdateAPIView.as_view(),name="bom-update",),
    path("delete/<int:pk>/", BOMDeleteAPIView.as_view(), name="bom-delete",),
    path("download/<int:pk>/",BOMDownloadPDFAPIView.as_view(),name="bom-download",),
]