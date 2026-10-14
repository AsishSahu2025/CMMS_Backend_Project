from django.urls import path
from .views import (
    ProductCreateView, ProductDetailView, ProductExportView,
    ProductDeletedListView, ProductRestoreView,
    ProductCategoryListCreateView, ProductCategoryDetailView,
    ProductCategoryDeletedListView, ProductCategoryRestoreView,
    ProductComponentListCreateView, ProductComponentDetailView,
    ProductComponentDeletedListView, ProductComponentRestoreView,
    ProductRawMaterialListCreateView, ProductRawMaterialDetailView,
    ProductRawMaterialDeletedListView, ProductRawMaterialRestoreView,
    ProductWarehouseStockListCreateView, ProductWarehouseStockDetailView,
    ProductWarehouseStockDeletedListView, ProductWarehouseStockRestoreView,
    ProductStockMovementListView,
    ProductDocumentListCreateView, ProductDocumentDetailView,
    ProductDocumentDeletedListView, ProductDocumentRestoreView,
)

urlpatterns = [
    # =======================================================
    #                       PRODUCTS
    # =======================================================
    path("", ProductCreateView.as_view(), name="product-list-create"),
    path("export/", ProductExportView.as_view(), name="product-export"),
    path("deleted/", ProductDeletedListView.as_view(), name="product-deleted-list"),
    path("<int:pk>/", ProductDetailView.as_view(), name="product-detail"),
    path("<int:pk>/restore/", ProductRestoreView.as_view(), name="product-restore"),

    # =======================================================
    #                   PRODUCT CATEGORIES
    # =======================================================
    path("categories/", ProductCategoryListCreateView.as_view(), name="product-category-list-create"),
    path("categories/deleted/", ProductCategoryDeletedListView.as_view(), name="product-category-deleted-list"),
    path("categories/<int:category_id>/", ProductCategoryDetailView.as_view(), name="product-category-detail"),
    path("categories/<int:category_id>/restore/", ProductCategoryRestoreView.as_view(), name="product-category-restore"),

    # =======================================================
    #                   PRODUCT COMPONENTS
    # =======================================================
    path("components/", ProductComponentListCreateView.as_view(), name="product-component-list-create"),
    path("components/deleted/", ProductComponentDeletedListView.as_view(), name="product-component-deleted-list"),
    path("components/<int:component_id>/", ProductComponentDetailView.as_view(), name="product-component-detail"),
    path("components/<int:component_id>/restore/", ProductComponentRestoreView.as_view(), name="product-component-restore"),

    # =======================================================
    #                 PRODUCT RAW MATERIALS
    # =======================================================
    path("raw-materials/", ProductRawMaterialListCreateView.as_view(), name="product-raw-material-list-create"),
    path("raw-materials/deleted/", ProductRawMaterialDeletedListView.as_view(), name="product-raw-material-deleted-list"),
    path("raw-materials/<int:raw_material_id>/", ProductRawMaterialDetailView.as_view(), name="product-raw-material-detail"),
    path("raw-materials/<int:raw_material_id>/restore/", ProductRawMaterialRestoreView.as_view(), name="product-raw-material-restore"),

    # =======================================================
    #               PRODUCT WAREHOUSE STOCKS
    # =======================================================
    path("warehouse-stocks/", ProductWarehouseStockListCreateView.as_view(), name="product-warehouse-stock-list-create"),
    path("warehouse-stocks/deleted/", ProductWarehouseStockDeletedListView.as_view(), name="product-warehouse-stock-deleted-list"),
    path("warehouse-stocks/<int:stock_id>/", ProductWarehouseStockDetailView.as_view(), name="product-warehouse-stock-detail"),
    path("warehouse-stocks/<int:stock_id>/restore/", ProductWarehouseStockRestoreView.as_view(), name="product-warehouse-stock-restore"),

    # =======================================================
    #                 PRODUCT STOCK MOVEMENTS
    # =======================================================
    path("stock-movements/", ProductStockMovementListView.as_view(), name="product-stock-movement-list"),

    # =======================================================
    #                   PRODUCT DOCUMENTS
    # =======================================================
    path("documents/", ProductDocumentListCreateView.as_view(), name="product-document-list-create"),
    path("documents/deleted/", ProductDocumentDeletedListView.as_view(), name="product-document-deleted-list"),
    path("documents/<int:document_id>/", ProductDocumentDetailView.as_view(), name="product-document-detail"),
    path("documents/<int:document_id>/restore/", ProductDocumentRestoreView.as_view(), name="product-document-restore"),
]