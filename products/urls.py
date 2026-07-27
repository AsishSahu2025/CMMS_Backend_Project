from django.urls import path
from .models import ProductCategory


from .views import (
    ProductAddAPIView,
    ProductUpdateView,
    AllProductView,
    ProductDeleteView,
    ProductDetailView,
    ProductCategoryAddAPIView,
    ProductCategoryListView,
    ProductCategoryDeleteView,
    ProductCategoryUpdateView,
    
)

urlpatterns = [
    path("add_product/", ProductAddAPIView.as_view()),
    path("edit_product/<product_uid>/", ProductUpdateView.as_view()),
    path("all_products/", AllProductView.as_view()),
    path("delete_product/<product_uid>/", ProductDeleteView.as_view()),
    path("product_detail/<product_uid>/", ProductDetailView.as_view()),
    
    path("add_product_category/", ProductCategoryAddAPIView.as_view()),
    path("list_product_categories/", ProductCategoryListView.as_view()),
    path("delete_product_category/<id>/", ProductCategoryDeleteView.as_view()),
    path("update_product_category/<id>/", ProductCategoryUpdateView.as_view())
]