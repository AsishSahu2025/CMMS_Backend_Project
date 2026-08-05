from django.urls import path
from .views import (
    BOMCreateAPIView,
    BOMDownloadPDFAPIView,
    BOMListAPIView,
    BOMRetrieveAPIView,
    BOMUpdateAPIView,
    BOMDeleteAPIView,
    BOMItemCreateAPIView,
    BOMItemListAPIView,
    BOMItemRetrieveAPIView,
    BOMItemUpdateAPIView,
    BOMItemDeleteAPIView,
)

urlpatterns = [
    # ============================================================
    #                           BOM
    # ============================================================
    path("create/", BOMCreateAPIView.as_view()),
    path("list/", BOMListAPIView.as_view()),
    path("<int:pk>/", BOMRetrieveAPIView.as_view()),
    path("update/<int:pk>/", BOMUpdateAPIView.as_view()),
    path("delete/<int:pk>/", BOMDeleteAPIView.as_view()),
    # ============================================================
    #                        BOM ITEMS
    # ============================================================
    path("item/create/", BOMItemCreateAPIView.as_view()),
    path("item/list/", BOMItemListAPIView.as_view()),
    path("item/<int:pk>/", BOMItemRetrieveAPIView.as_view()),
    path("item/update/<int:pk>/", BOMItemUpdateAPIView.as_view()),
    path("item/delete/<int:pk>/", BOMItemDeleteAPIView.as_view()),
    # ============================================================
    #                        BOM DOWNLOAD PDF
    # ============================================================
    path("<int:pk>/download/", BOMDownloadPDFAPIView.as_view()),
]
