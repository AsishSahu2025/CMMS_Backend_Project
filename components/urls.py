from django.urls import path
from .views import (
    ComponentCategoryCreateAPIView,
    ComponentCategoryListAPIView,
    ComponentCategoryRetrieveAPIView,
    ComponentCategoryUpdateAPIView,
    ComponentCategoryDeleteAPIView,
    ComponentCreateAPIView,
    ComponentDocumentCreateAPIView,
    ComponentDocumentDeleteAPIView,
    ComponentDocumentListAPIView,
    ComponentDocumentRetrieveAPIView,
    ComponentDocumentUpdateAPIView,
    ComponentListAPIView,
    ComponentRetrieveAPIView,
    ComponentUpdateAPIView,
    ComponentDeleteAPIView,
)

urlpatterns = [
    # =============================================================
    #                      COMPONENT CATEGORIES
    # =============================================================
    path("category/create/",ComponentCategoryCreateAPIView.as_view()),
    path("category/list/",ComponentCategoryListAPIView.as_view()),
    path("category/<int:pk>/",ComponentCategoryRetrieveAPIView.as_view()),
    path("category/update/<int:pk>/",ComponentCategoryUpdateAPIView.as_view()),
    path("category/delete/<int:pk>/",ComponentCategoryDeleteAPIView.as_view()),
    # =============================================================
    #                           COMPONENTS
    # =============================================================
    path("create/",ComponentCreateAPIView.as_view()),
    path("list/",ComponentListAPIView.as_view()),
    path("<int:pk>/",ComponentRetrieveAPIView.as_view()),
    path("update/<int:pk>/",ComponentUpdateAPIView.as_view()),
    path("delete/<int:pk>/",ComponentDeleteAPIView.as_view()),
    # ===========================================================
    #                      COMPONENT DOCUMENTS
    # ===========================================================
    path("document/create/",ComponentDocumentCreateAPIView.as_view()),
    path("document/list/",ComponentDocumentListAPIView.as_view()),
    path("document/<int:pk>/",ComponentDocumentRetrieveAPIView.as_view()),
    path("document/update/<int:pk>/",ComponentDocumentUpdateAPIView.as_view()),
    path("document/delete/<int:pk>/",ComponentDocumentDeleteAPIView.as_view()),
]