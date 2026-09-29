from django.urls import path

from .views import (
    ProductAddAPIView,
    ProductStockTransferAPIView,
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
    # =======================================================
    #                       PRODUCTS
    # =======================================================
    path("add_product/", ProductAddAPIView.as_view(), name="product-add"),
    path("edit_product/<str:product_uid>/", ProductUpdateView.as_view(), name="product-edit"),
    path("all_products/", AllProductView.as_view(), name="product-list"),
    path("delete_product/<str:product_uid>/", ProductDeleteView.as_view(), name="product-delete"),
    path("product_detail/<str:product_uid>/", ProductDetailView.as_view(), name="product-detail"),

    # =======================================================
    #                  PRODUCT CATEGORIES
    # =======================================================
    path("add_product_category/", ProductCategoryAddAPIView.as_view(), name="product-category-add"),
    path("list_product_categories/", ProductCategoryListView.as_view(), name="product-category-list"),
    path("delete_product_category/<int:id>/", ProductCategoryDeleteView.as_view(), name="product-category-delete"),
    path("update_product_category/<int:id>/", ProductCategoryUpdateView.as_view(), name="product-category-update"),

    # =======================================================
    #               STOCK TRANSFER
    # =======================================================
    path("stock-transfer/", ProductStockTransferAPIView.as_view(), name="product-stock-transfer",),
]