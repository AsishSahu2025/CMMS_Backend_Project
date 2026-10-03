from django.urls import path
from .views import ProductBOMCreateView

urlpatterns = [
    path(" ", ProductBOMCreateView.as_view(), name="product-bom-create"),
]