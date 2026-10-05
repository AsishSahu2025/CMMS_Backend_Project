from django.urls import path
from .views import ProductBOMCreateView, ProductBOMDetailView

urlpatterns = [
    path("", ProductBOMCreateView.as_view(), name="product-bom-create"),
    path("edit/<int:pk>/", ProductBOMDetailView.as_view(), name="product-bom-detail"),

]