from django.urls import path

from .views import (
    DocumentCreateAPIView,
    DocumentListAPIView,
    DocumentRetrieveAPIView,
    DocumentUpdateAPIView,
    DocumentDeleteAPIView,
)

urlpatterns = [
    # ==========================================================
    #                     DOCUMENT 
    # ==========================================================
    path("create/",DocumentCreateAPIView.as_view(),name="document-create",),
    path("list/",DocumentListAPIView.as_view(),name="document-list",),
    path("<int:pk>/",DocumentRetrieveAPIView.as_view(),name="document-detail",),
    path("update/<int:pk>/",DocumentUpdateAPIView.as_view(),name="document-update",),
    path("delete/<int:pk>/",DocumentDeleteAPIView.as_view(),name="document-delete",),
    ]