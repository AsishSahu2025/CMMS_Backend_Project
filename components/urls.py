from django.urls import path

from .views import (
    ComponentCategoryCreateAPIView,
    ComponentCategoryListAPIView,
    ComponentCategoryRetrieveAPIView,
    ComponentCategoryUpdateAPIView,
    ComponentCategoryDeleteAPIView,

    ComponentCreateAPIView,
    ComponentExportView,
    ComponentImportView,
    ComponentListAPIView,
    ComponentRetrieveAPIView,
    ComponentSerialListAPIView,
    ComponentStockInAPIView,
    ComponentUpdateAPIView,
    ComponentDeleteAPIView,

    ComponentDocumentCreateAPIView,
    ComponentDocumentListAPIView,
    ComponentDocumentRetrieveAPIView,
    ComponentDocumentUpdateAPIView,
    ComponentDocumentDeleteAPIView,

    ComponentWarehouseStockCreateAPIView,
    ComponentWarehouseStockListAPIView,
    ComponentWarehouseStockRetrieveAPIView,
    ComponentWarehouseStockUpdateAPIView,
    ComponentWarehouseStockDeleteAPIView,

    ComponentStockOutAPIView,
    ComponentStockMovementListAPIView,
    ComponentStockMovementRetrieveAPIView,
)


urlpatterns = [

    # Component Category
    path("category/create/", ComponentCategoryCreateAPIView.as_view()),
    path("category/list/", ComponentCategoryListAPIView.as_view()),
    path("category/<int:pk>/", ComponentCategoryRetrieveAPIView.as_view()),
    path("category/update/<int:pk>/", ComponentCategoryUpdateAPIView.as_view()),
    path("category/delete/<int:pk>/", ComponentCategoryDeleteAPIView.as_view()),

    # Component
    path("create/", ComponentCreateAPIView.as_view()),
    path("list/", ComponentListAPIView.as_view()),
    path("<int:pk>/", ComponentRetrieveAPIView.as_view()),
    path("update/<int:pk>/", ComponentUpdateAPIView.as_view()),
    path("delete/<int:pk>/", ComponentDeleteAPIView.as_view()),
    path("import/", ComponentImportView.as_view(),),
    path("export/", ComponentExportView.as_view(),),
    path("serials/", ComponentSerialListAPIView.as_view(),),

    # Component Documents
    path("document/create/", ComponentDocumentCreateAPIView.as_view()),
    path("document/list/", ComponentDocumentListAPIView.as_view()),
    path("document/<int:pk>/", ComponentDocumentRetrieveAPIView.as_view()),
    path("document/update/<int:pk>/", ComponentDocumentUpdateAPIView.as_view()),
    path("document/delete/<int:pk>/", ComponentDocumentDeleteAPIView.as_view()),

    # Component Warehouse Stock
    path("stock/create/", ComponentWarehouseStockCreateAPIView.as_view()),
    path("stock/list/", ComponentWarehouseStockListAPIView.as_view()),
    path("stock/<int:pk>/", ComponentWarehouseStockRetrieveAPIView.as_view()),
    path("stock/update/<int:pk>/", ComponentWarehouseStockUpdateAPIView.as_view()),
    path("stock/delete/<int:pk>/", ComponentWarehouseStockDeleteAPIView.as_view()),

    path("stock-in/", ComponentStockInAPIView.as_view()),
    path("stock-out/", ComponentStockOutAPIView.as_view()),

    # Stock Movement Audit
    path("stock-movement/list/", ComponentStockMovementListAPIView.as_view()),
    path("stock-movement/<int:pk>/", ComponentStockMovementRetrieveAPIView.as_view()),
]