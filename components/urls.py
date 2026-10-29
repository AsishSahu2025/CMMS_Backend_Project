from django.urls import path

from .views import (
    # Category
    ComponentCategoryCreateAPIView,
    ComponentCategoryListAPIView,
    ComponentCategoryRetrieveAPIView,
    ComponentCategoryUpdateAPIView,
    ComponentCategoryDeleteAPIView,
    ComponentCategoryDeletedListAPIView,
    ComponentCategoryRestoreAPIView,

    # Component
    ComponentCreateAPIView,
    ComponentDetailAPIView,
    ComponentExportView,
    ComponentGoodsIssueAPIView,
    ComponentImportView,
    ComponentInternalTransferAPIView,
    ComponentListAPIView,
    ComponentReceiptAPIView,
    ComponentRetrieveAPIView,
    ComponentReturnAPIView,
    ComponentSerialListAPIView,
    ComponentStockAdjustmentAPIView,
    ComponentStockInAPIView,
    ComponentTransferAPIView,
    ComponentUpdateAPIView,
    ComponentDeleteAPIView,
    ComponentDeletedListAPIView,
    ComponentRestoreAPIView,

    # Document
    ComponentDocumentCreateAPIView,
    ComponentDocumentListAPIView,
    ComponentDocumentRetrieveAPIView,
    ComponentDocumentUpdateAPIView,
    ComponentDocumentDeleteAPIView,
    ComponentDocumentDeletedListAPIView,
    ComponentDocumentRestoreAPIView,

    # Warehouse Stock
    ComponentWarehouseStockCreateAPIView,
    ComponentWarehouseStockExportAPIView,
    ComponentWarehouseStockListAPIView,
    ComponentWarehouseStockRetrieveAPIView,
    ComponentWarehouseStockUpdateAPIView,
    ComponentWarehouseStockDeleteAPIView,
    ComponentWarehouseStockDeletedListAPIView,
    ComponentWarehouseStockRestoreAPIView,

    # Stock Movement
    ComponentStockOutAPIView,
    ComponentStockMovementListAPIView,
    ComponentStockMovementRetrieveAPIView,
)


urlpatterns = [

    # =========================================================
    # Component Category
    # =========================================================
    path("category/create/", ComponentCategoryCreateAPIView.as_view()),
    path("category/list/", ComponentCategoryListAPIView.as_view()),
    path("category/deleted/", ComponentCategoryDeletedListAPIView.as_view()),
    path("category/<int:pk>/", ComponentCategoryRetrieveAPIView.as_view()),
    path("category/update/<int:pk>/", ComponentCategoryUpdateAPIView.as_view()),
    path("category/delete/<int:pk>/", ComponentCategoryDeleteAPIView.as_view()),
    path("category/restore/<int:pk>/", ComponentCategoryRestoreAPIView.as_view()),

    # =========================================================
    # Component
    # =========================================================
    path("create/", ComponentCreateAPIView.as_view()),
    path("list/", ComponentListAPIView.as_view()),
    path("deleted/", ComponentDeletedListAPIView.as_view()),
    path("<int:pk>/", ComponentRetrieveAPIView.as_view()),
    path("detail/<int:pk>/", ComponentDetailAPIView.as_view()),
    path("update/<int:pk>/", ComponentUpdateAPIView.as_view()),
    path("delete/<int:pk>/", ComponentDeleteAPIView.as_view()),
    path("restore/<int:pk>/", ComponentRestoreAPIView.as_view()),
    path("import/", ComponentImportView.as_view()),
    path("export/", ComponentExportView.as_view()),

    # =========================================================
    # Component Documents
    # =========================================================
    path("document/create/", ComponentDocumentCreateAPIView.as_view()),
    path("document/list/", ComponentDocumentListAPIView.as_view()),
    path("document/deleted/", ComponentDocumentDeletedListAPIView.as_view()),
    path("document/<int:pk>/", ComponentDocumentRetrieveAPIView.as_view()),
    path("document/update/<int:pk>/", ComponentDocumentUpdateAPIView.as_view()),
    path("document/delete/<int:pk>/", ComponentDocumentDeleteAPIView.as_view()),
    path("document/restore/<int:pk>/", ComponentDocumentRestoreAPIView.as_view()),

    # =========================================================
    #               Component Warehouse Stock
    # =========================================================
    path("stock/create/", ComponentWarehouseStockCreateAPIView.as_view()),
    path("stock/list/", ComponentWarehouseStockListAPIView.as_view()),
    path("stock/deleted/", ComponentWarehouseStockDeletedListAPIView.as_view()),
    path("stock/", ComponentWarehouseStockRetrieveAPIView.as_view()),
    path("stock/update/<int:pk>/", ComponentWarehouseStockUpdateAPIView.as_view()),
    path("stock/delete/<int:pk>/", ComponentWarehouseStockDeleteAPIView.as_view()),
    path("stock/restore/<int:pk>/", ComponentWarehouseStockRestoreAPIView.as_view()),
    path("warehouse-stock/export/<int:component_id>/", ComponentWarehouseStockExportAPIView.as_view()),
    path("transfer/", ComponentTransferAPIView.as_view()),

    path("stock-in/", ComponentStockInAPIView.as_view()),
    path("stock-out/", ComponentStockOutAPIView.as_view()),

    # =========================================================
    #               Stock Movement Audit
    # =========================================================
    path("stock-movement/list/", ComponentStockMovementListAPIView.as_view()),
    path("stock-movement/<int:pk>/", ComponentStockMovementRetrieveAPIView.as_view()),

    # ===============================================================
    #               WAREHOUSE TRANSACTIONS
    # ===============================================================
    path("goods-receipt/", ComponentReceiptAPIView.as_view()),
    path("internal-transfer/", ComponentInternalTransferAPIView.as_view()),
    path("return/", ComponentReturnAPIView.as_view()),
    path("issue/", ComponentGoodsIssueAPIView.as_view()),
    path("stock-adjustment/", ComponentStockAdjustmentAPIView.as_view(),),
    path("serials/", ComponentSerialListAPIView.as_view()),
]