from django.urls import path

from .views import (
    ProductListCreateView,
    ProductDetailView,
    ProductExportView,
    ProductCategoryListCreateView,
    ProductCategoryDetailView,
    ProductComponentListCreateView,
    ProductComponentDetailView,
    ProductRawMaterialListCreateView,
    ProductRawMaterialDetailView,
    ProductWarehouseStockListCreateView,
    ProductWarehouseStockDetailView,
    ProductStockTransferView,
    ProductStockMovementListView,
    ProductDocumentListCreateView,
    ProductDocumentDetailView,
)


urlpatterns = [
    path("", ProductListCreateView.as_view(), name="product-list-create"),
    path("export/", ProductExportView.as_view(), name="product-export"),
    path("<str:product_code>/", ProductDetailView.as_view(), name="product-detail"),

    path("categories/", ProductCategoryListCreateView.as_view(), name="product-category-list-create"),
    path("categories/<int:category_id>/", ProductCategoryDetailView.as_view(), name="product-category-detail"),

    path("components/", ProductComponentListCreateView.as_view(), name="product-component-list-create"),
    path("components/<int:component_id>/", ProductComponentDetailView.as_view(), name="product-component-detail"),

    path("raw-materials/", ProductRawMaterialListCreateView.as_view(), name="product-raw-material-list-create"),
    path("raw-materials/<int:raw_material_id>/", ProductRawMaterialDetailView.as_view(), name="product-raw-material-detail"),

    path("warehouse-stocks/", ProductWarehouseStockListCreateView.as_view(), name="product-warehouse-stock-list-create"),
    path("warehouse-stocks/<int:stock_id>/", ProductWarehouseStockDetailView.as_view(), name="product-warehouse-stock-detail"),

    path("stock-transfer/", ProductStockTransferView.as_view(), name="product-stock-transfer"),
    path("stock-movements/", ProductStockMovementListView.as_view(), name="product-stock-movement-list"),

    path("documents/", ProductDocumentListCreateView.as_view(), name="product-document-list-create"),
    path("documents/<int:document_id>/", ProductDocumentDetailView.as_view(), name="product-document-detail"),
]