from django.urls import path
from .views import (
    ComponentCategoryCreateAPIView,
    ComponentCategoryListAPIView,
    ComponentCategoryRetrieveAPIView,
    ComponentCategoryUpdateAPIView,
    ComponentCategoryDeleteAPIView,

    ComponentCreateAPIView,
    ComponentListAPIView,
    ComponentRetrieveAPIView,
    ComponentUpdateAPIView,
    ComponentDeleteAPIView,
)

urlpatterns = [
    path("component-category/create/",ComponentCategoryCreateAPIView.as_view()),
    path("component-category/list/",ComponentCategoryListAPIView.as_view()),
    path("component-category/<int:pk>/",ComponentCategoryRetrieveAPIView.as_view()),
    path("component-category/update/<int:pk>/",ComponentCategoryUpdateAPIView.as_view()),
    path("component-category/delete/<int:pk>/",ComponentCategoryDeleteAPIView.as_view()),
    # Component
    path("create/",ComponentCreateAPIView.as_view()),
    path("list/",ComponentListAPIView.as_view()),
    path("<int:pk>/",ComponentRetrieveAPIView.as_view()),
    path("update/<int:pk>/",ComponentUpdateAPIView.as_view()),
    path("delete/<int:pk>/",ComponentDeleteAPIView.as_view()),
]