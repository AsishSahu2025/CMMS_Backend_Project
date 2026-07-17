from django.urls import path
from .views import *

urlpatterns = [
    path("add_product/", ProductAddAPIView.as_view()),
    path("edit_product/<product_uid>/", ProductUpdateView.as_view()),
    path("all_products/", AllProductView.as_view()),
    path("delete_product/<product_uid>/", DeleteProductView.as_view()),
    path("product_detail/<product_uid>/", ProductDetailView.as_view())
]