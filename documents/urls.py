from django.urls import path

from .views import (
    DocumentCreateAPIView,
    DocumentListAPIView,
    DocumentRetrieveAPIView,
    DocumentUpdateAPIView,
    DocumentDeleteAPIView,
)


urlpatterns = [
    path("create/", DocumentCreateAPIView.as_view(), name="document-create"),
    path("", DocumentListAPIView.as_view(), name="document-list"),
    path("<int:pk>/", DocumentRetrieveAPIView.as_view(), name="document-retrieve"),
    path("<int:pk>/update/", DocumentUpdateAPIView.as_view(), name="document-update"),
    path("<int:pk>/delete/", DocumentDeleteAPIView.as_view(), name="document-delete"),
]