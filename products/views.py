import csv

from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Product,
    ProductCategory,
    ProductComponent,
    ProductRawMaterial,
    ProductWarehouseStock,
    ProductStockMovement,
    ProductDocument,
)

from .serializers import (
    ProductCreateSerializer,
    ProductUpdateSerializer,
    ProductListSerializer,
    ProductDetailSerializer,
    ProductDeleteSerializer,
    ProductCategorySerializer,
    ProductComponentSerializer,
    ProductRawMaterialSerializer,
    ProductWarehouseStockSerializer,
    ProductStockMovementSerializer,
    ProductStockTransferSerializer,
    ProductDocumentSerializer,
)

# =====================================================
#                     PRODUCT
# =====================================================


class ProductCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        products = (
            Product.objects.filter(
                company=request.user,
                is_active=True,
            )
            .select_related("product_category")
            .prefetch_related(
                "warehouse_stocks__warehouse",
                "warehouse_stocks__department",
                "warehouse_stocks__rack",
                "warehouse_stocks__shelf",
            )
            .order_by("-created_at")
        )

        is_active = request.query_params.get("is_active")
        status_value = request.query_params.get("status")
        product_status = request.query_params.get("product_status")
        search = request.query_params.get("search")

        if is_active is not None:
            products = products.filter(is_active=is_active.lower() == "true")

        if status_value:
            products = products.filter(status=status_value)

        if product_status:
            products = products.filter(product_status=product_status)

        if search:
            products = products.filter(
                Q(name__icontains=search)
                | Q(product_code__icontains=search)
                | Q(sku__icontains=search)
            )

        products = products.distinct()

        serializer = ProductListSerializer(
            products,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Products retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = ProductCreateSerializer(
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            product = serializer.save()

            response_serializer = ProductDetailSerializer(
                product,
                context={"request": request},
            )

            return Response(
                {
                    "success": True,
                    "message": "Product created successfully.",
                    "data": response_serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Product creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class ProductDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        return get_object_or_404(
            Product.objects.select_related(
                "company",
                "product_category",
            ),
            company=request.user,
            id=pk,
        )

    def get(self, request, pk):
        product = self.get_object(request, pk)

        serializer = ProductDetailSerializer(product, context={"request": request})

        return Response(
            {
                "success": True,
                "message": "Product fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        product = self.get_object(request, pk)

        serializer = ProductUpdateSerializer(
            product, data=request.data, context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()

            response_serializer = ProductDetailSerializer(
                product, context={"request": request}
            )

            return Response(
                {
                    "success": True,
                    "message": "Product updated successfully.",
                    "data": response_serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):
        product = self.get_object(request, pk)

        serializer = ProductUpdateSerializer(
            product, data=request.data, partial=True, context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()

            response_serializer = ProductDetailSerializer(
                product, context={"request": request}
            )

            return Response(
                {
                    "success": True,
                    "message": "Product updated successfully.",
                    "data": response_serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        product = self.get_object(request, pk)

        ProductWarehouseStock.objects.filter(product=product).delete()

        product.is_active = False
        product.save(update_fields=["is_active", "updated_at"])

        serializer = ProductDeleteSerializer(product)

        return Response(
            {
                "success": True,
                "message": "Product and warehouse stock deleted successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =====================================================
#                   PRODUCT EXPORT
# =====================================================


class ProductExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        products = (
            Product.objects.filter(company=request.user)
            .select_related("product_category")
            .prefetch_related(
                "warehouse_stocks__warehouse",
                "warehouse_stocks__department",
                "warehouse_stocks__rack",
                "warehouse_stocks__shelf",
            )
            .order_by("-created_at")
        )

        is_active = request.query_params.get("is_active")
        status_value = request.query_params.get("status")
        product_status = request.query_params.get("product_status")
        search = request.query_params.get("search")

        if is_active is not None:
            products = products.filter(is_active=is_active.lower() == "true")

        if status_value:
            products = products.filter(status=status_value)

        if product_status:
            products = products.filter(product_status=product_status)

        if search:
            products = products.filter(
                Q(name__icontains=search)
                | Q(product_code__icontains=search)
                | Q(sku__icontains=search)
            )

        products = products.distinct()

        response = HttpResponse(content_type="text/csv")

        response["Content-Disposition"] = 'attachment; filename="products.csv"'

        writer = csv.writer(response)

        writer.writerow(
            [
                "ID",
                "Product Code",
                "Name",
                "Category",
                "Description",
                "Serial Number",
                "Product Version",
                "BOM Version",
                "Lifecycle Stage",
                "Current TRL",
                "Target TRL",
                "Project Name",
                "Lead Engineer",
                "Design Owner",
                "Start Date",
                "Target Date",
                "Status",
                "Product Status",
                "Model Number",
                "Part Number",
                "Firmware Version",
                "Hardware Version",
                "Processor",
                "Memory",
                "Storage",
                "Power Supply",
                "Connectivity",
                "Interfaces",
                "Enclosure Type",
                "Dimensions",
                "SKU",
                "QR Code",
                "Expire Date",
                "Warehouse",
                "Department",
                "Rack",
                "Shelf",
                "Stock Quantity",
                "Reserved Quantity",
                "Available Quantity",
                "Is Active",
                "Created At",
                "Updated At",
            ]
        )

        for product in products:
            warehouse_stocks = product.warehouse_stocks.all()

            if warehouse_stocks:
                for stock in warehouse_stocks:
                    writer.writerow(
                        [
                            product.id,
                            product.product_code,
                            product.name,
                            (
                                product.product_category.category_name
                                if product.product_category
                                else ""
                            ),
                            product.description,
                            product.product_serial_num,
                            product.product_version,
                            product.bom_version,
                            product.lifecycle_stage,
                            product.current_trl,
                            product.target_trl,
                            product.project_name,
                            product.lead_engineer,
                            product.design_owner,
                            product.start_date,
                            product.target_date,
                            product.status,
                            product.product_status,
                            product.model_number,
                            product.part_number,
                            product.firmware_version,
                            product.hardware_version,
                            product.processor,
                            product.memory,
                            product.storage,
                            product.power_supply,
                            product.connectivity,
                            product.interfaces,
                            product.enclosure_type,
                            product.dimensions,
                            product.sku,
                            product.qr_code,
                            product.expire_date,
                            stock.warehouse.name if stock.warehouse else "",
                            stock.department.name if stock.department else "",
                            stock.rack.name if stock.rack else "",
                            stock.shelf.name if stock.shelf else "",
                            stock.quantity,
                            stock.reserved_quantity,
                            stock.available_quantity,
                            product.is_active,
                            product.created_at,
                            product.updated_at,
                        ]
                    )
            else:
                writer.writerow(
                    [
                        product.id,
                        product.product_code,
                        product.name,
                        (
                            product.product_category.category_name
                            if product.product_category
                            else ""
                        ),
                        product.description,
                        product.product_serial_num,
                        product.product_version,
                        product.bom_version,
                        product.lifecycle_stage,
                        product.current_trl,
                        product.target_trl,
                        product.project_name,
                        product.lead_engineer,
                        product.design_owner,
                        product.start_date,
                        product.target_date,
                        product.status,
                        product.product_status,
                        product.model_number,
                        product.part_number,
                        product.firmware_version,
                        product.hardware_version,
                        product.processor,
                        product.memory,
                        product.storage,
                        product.power_supply,
                        product.connectivity,
                        product.interfaces,
                        product.enclosure_type,
                        product.dimensions,
                        product.sku,
                        product.qr_code,
                        product.expire_date,
                        "",
                        "",
                        "",
                        "",
                        0,
                        0,
                        0,
                        product.is_active,
                        product.created_at,
                        product.updated_at,
                    ]
                )

        return response


# =====================================================
#                PRODUCT CATEGORY
# =====================================================


class ProductCategoryListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        categories = ProductCategory.objects.filter(company=request.user).order_by(
            "-created_at"
        )

        is_active = request.query_params.get("is_active")
        search = request.query_params.get("search")

        if is_active is not None:
            categories = categories.filter(is_active=is_active.lower() == "true")

        if search:
            categories = categories.filter(category_name__icontains=search)

        serializer = ProductCategorySerializer(
            categories, many=True, context={"request": request}
        )

        return Response(
            {
                "success": True,
                "message": "Product categories fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = ProductCategorySerializer(
            data=request.data, context={"request": request}
        )

        if serializer.is_valid():
            category = serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Product category created successfully.",
                    "data": ProductCategorySerializer(category).data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Product category creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class ProductCategoryDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, category_id):
        return get_object_or_404(
            ProductCategory,
            id=category_id,
            company=request.user,
        )

    def get(self, request, category_id):
        category = self.get_object(request, category_id)

        serializer = ProductCategorySerializer(category)

        return Response(
            {
                "success": True,
                "message": "Product category fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, category_id):
        category = self.get_object(request, category_id)

        serializer = ProductCategorySerializer(category, data=request.data)

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Product category updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product category update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, category_id):
        category = self.get_object(request, category_id)

        serializer = ProductCategorySerializer(
            category, data=request.data, partial=True
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Product category updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product category update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, category_id):
        category = self.get_object(request, category_id)

        category.is_active = False
        category.save(update_fields=["is_active", "updated_at"])

        return Response(
            {
                "success": True,
                "message": "Product category deleted successfully.",
                "data": None,
            },
            status=status.HTTP_200_OK,
        )


# =====================================================
#                 PRODUCT COMPONENT
# =====================================================


class ProductComponentListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        components = (
            ProductComponent.objects.filter(product__company=request.user)
            .select_related(
                "product",
                "component",
            )
            .order_by("-created_at")
        )

        product = request.query_params.get("product")
        component = request.query_params.get("component")
        is_active = request.query_params.get("is_active")

        if product:
            components = components.filter(product_id=product)

        if component:
            components = components.filter(component_id=component)

        if is_active is not None:
            components = components.filter(is_active=is_active.lower() == "true")

        serializer = ProductComponentSerializer(components, many=True)

        return Response(
            {
                "success": True,
                "message": "Product components fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = ProductComponentSerializer(data=request.data)

        if serializer.is_valid():
            product = serializer.validated_data["product"]

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "You do not have permission to add components to this product.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            component = serializer.validated_data["component"]

            if component.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Component does not belong to your company.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Product component added successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Product component creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class ProductComponentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, component_id):
        return get_object_or_404(
            ProductComponent,
            id=component_id,
            product__company=request.user,
        )

    def get(self, request, component_id):
        component = self.get_object(request, component_id)

        serializer = ProductComponentSerializer(component)

        return Response(
            {
                "success": True,
                "message": "Product component fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, component_id):
        component = self.get_object(request, component_id)

        serializer = ProductComponentSerializer(component, data=request.data)

        if serializer.is_valid():
            product = serializer.validated_data["product"]
            selected_component = serializer.validated_data["component"]

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Product does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if selected_component.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Component does not belong to your company.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Product component updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product component update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, component_id):
        component = self.get_object(request, component_id)

        serializer = ProductComponentSerializer(
            component, data=request.data, partial=True
        )

        if serializer.is_valid():
            product = serializer.validated_data.get("product", component.product)
            selected_component = serializer.validated_data.get(
                "component", component.component
            )

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Product does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if selected_component.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Component does not belong to your company.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Product component updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product component update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, component_id):
        component = self.get_object(request, component_id)

        component.is_active = False
        component.save(update_fields=["is_active", "updated_at"])

        return Response(
            {
                "success": True,
                "message": "Product component deleted successfully.",
                "data": None,
            },
            status=status.HTTP_200_OK,
        )


# =====================================================
#                PRODUCT RAW MATERIAL
# =====================================================


class ProductRawMaterialListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        raw_materials = (
            ProductRawMaterial.objects.filter(product__company=request.user)
            .select_related(
                "product",
                "raw_material",
            )
            .order_by("-created_at")
        )

        product = request.query_params.get("product")
        raw_material = request.query_params.get("raw_material")
        is_active = request.query_params.get("is_active")

        if product:
            raw_materials = raw_materials.filter(product_id=product)

        if raw_material:
            raw_materials = raw_materials.filter(raw_material_id=raw_material)

        if is_active is not None:
            raw_materials = raw_materials.filter(is_active=is_active.lower() == "true")

        serializer = ProductRawMaterialSerializer(raw_materials, many=True)

        return Response(
            {
                "success": True,
                "message": "Product raw materials fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = ProductRawMaterialSerializer(data=request.data)

        if serializer.is_valid():
            product = serializer.validated_data["product"]
            raw_material = serializer.validated_data["raw_material"]

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Product does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if raw_material.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Raw material does not belong to your company.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Product raw material added successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Product raw material creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class ProductRawMaterialDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, raw_material_id):
        return get_object_or_404(
            ProductRawMaterial,
            id=raw_material_id,
            product__company=request.user,
        )

    def get(self, request, raw_material_id):
        raw_material = self.get_object(request, raw_material_id)

        serializer = ProductRawMaterialSerializer(raw_material)

        return Response(
            {
                "success": True,
                "message": "Product raw material fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, raw_material_id):
        raw_material = self.get_object(request, raw_material_id)

        serializer = ProductRawMaterialSerializer(raw_material, data=request.data)

        if serializer.is_valid():
            product = serializer.validated_data["product"]
            selected_raw_material = serializer.validated_data["raw_material"]

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Product does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if selected_raw_material.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Raw material does not belong to your company.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Product raw material updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product raw material update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, raw_material_id):
        raw_material = self.get_object(request, raw_material_id)

        serializer = ProductRawMaterialSerializer(
            raw_material, data=request.data, partial=True
        )

        if serializer.is_valid():
            product = serializer.validated_data.get("product", raw_material.product)
            selected_raw_material = serializer.validated_data.get(
                "raw_material", raw_material.raw_material
            )

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Product does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if selected_raw_material.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Raw material does not belong to your company.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Product raw material updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product raw material update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, raw_material_id):
        raw_material = self.get_object(request, raw_material_id)

        raw_material.is_active = False
        raw_material.save(update_fields=["is_active", "updated_at"])

        return Response(
            {
                "success": True,
                "message": "Product raw material deleted successfully.",
                "data": None,
            },
            status=status.HTTP_200_OK,
        )


# =====================================================
#               PRODUCT WAREHOUSE STOCK
# =====================================================


class ProductWarehouseStockListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        stocks = (
            ProductWarehouseStock.objects.filter(product__company=request.user)
            .select_related(
                "product",
                "warehouse",
                "department",
                "rack",
                "shelf",
            )
            .order_by("-created_at")
        )

        product = request.query_params.get("product")
        warehouse = request.query_params.get("warehouse")
        department = request.query_params.get("department")
        rack = request.query_params.get("rack")
        shelf = request.query_params.get("shelf")

        if product:
            stocks = stocks.filter(product_id=product)

        if warehouse:
            stocks = stocks.filter(warehouse_id=warehouse)

        if department:
            stocks = stocks.filter(department_id=department)

        if rack:
            stocks = stocks.filter(rack_id=rack)

        if shelf:
            stocks = stocks.filter(shelf_id=shelf)

        serializer = ProductWarehouseStockSerializer(stocks, many=True)

        return Response(
            {
                "success": True,
                "message": "Product warehouse stocks fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = ProductWarehouseStockSerializer(data=request.data)

        if serializer.is_valid():
            product = serializer.validated_data["product"]
            warehouse = serializer.validated_data["warehouse"]

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Product does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if warehouse.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Warehouse does not belong to your company.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Product warehouse stock created successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Product warehouse stock creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class ProductWarehouseStockDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, stock_id):
        return get_object_or_404(
            ProductWarehouseStock,
            id=stock_id,
            product__company=request.user,
        )

    def get(self, request, stock_id):
        stock = self.get_object(request, stock_id)

        serializer = ProductWarehouseStockSerializer(stock)

        return Response(
            {
                "success": True,
                "message": "Product warehouse stock fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, stock_id):
        stock = self.get_object(request, stock_id)

        serializer = ProductWarehouseStockSerializer(stock, data=request.data)

        if serializer.is_valid():
            product = serializer.validated_data["product"]
            warehouse = serializer.validated_data["warehouse"]

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Product does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if warehouse.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Warehouse does not belong to your company.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Product warehouse stock updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product warehouse stock update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, stock_id):
        stock = self.get_object(request, stock_id)

        serializer = ProductWarehouseStockSerializer(
            stock, data=request.data, partial=True
        )

        if serializer.is_valid():
            product = serializer.validated_data.get("product", stock.product)
            warehouse = serializer.validated_data.get("warehouse", stock.warehouse)

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Product does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if warehouse.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Warehouse does not belong to your company.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Product warehouse stock updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product warehouse stock update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, stock_id):
        stock = self.get_object(request, stock_id)
        stock.delete()

        return Response(
            {
                "success": True,
                "message": "Product warehouse stock deleted successfully.",
                "data": None,
            },
            status=status.HTTP_200_OK,
        )


# =====================================================
#                 PRODUCT STOCK TRANSFER
# =====================================================


class ProductStockTransferView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = ProductStockTransferSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "message": "Product stock transfer failed.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        product = serializer.validated_data["product"]
        from_warehouse = serializer.validated_data["from_warehouse"]
        to_warehouse = serializer.validated_data["to_warehouse"]
        quantity = serializer.validated_data["quantity"]
        remarks = serializer.validated_data.get("remarks")

        if product.company_id != request.user.id:
            return Response(
                {
                    "success": False,
                    "message": "Product does not belong to your company.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        source_stock = (
            ProductWarehouseStock.objects.select_for_update()
            .filter(
                product=product,
                warehouse=from_warehouse,
            )
            .first()
        )

        if not source_stock:
            return Response(
                {
                    "success": False,
                    "message": "Source warehouse does not have stock for this product.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if source_stock.available_quantity < quantity:
            return Response(
                {
                    "success": False,
                    "message": "Insufficient available stock in source warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        destination_stock = (
            ProductWarehouseStock.objects.select_for_update()
            .filter(
                product=product,
                warehouse=to_warehouse,
            )
            .first()
        )

        if destination_stock:
            destination_stock.quantity += quantity
            destination_stock.save(
                update_fields=[
                    "quantity",
                    "updated_at",
                ]
            )
        else:
            destination_stock = ProductWarehouseStock.objects.create(
                product=product,
                warehouse=to_warehouse,
                quantity=quantity,
                reserved_quantity=0,
            )

        source_stock.quantity -= quantity
        source_stock.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )

        movement = ProductStockMovement.objects.create(
            company=request.user,
            product=product,
            movement_type="TRANSFER",
            from_warehouse=from_warehouse,
            to_warehouse=to_warehouse,
            quantity=quantity,
            remarks=remarks,
        )

        response_serializer = ProductStockMovementSerializer(movement)

        return Response(
            {
                "success": True,
                "message": "Product stock transferred successfully.",
                "data": response_serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =====================================================
#                 PRODUCT STOCK MOVEMENT
# =====================================================


class ProductStockMovementListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        movements = (
            ProductStockMovement.objects.filter(company=request.user)
            .select_related(
                "company",
                "product",
                "from_warehouse",
                "to_warehouse",
            )
            .order_by("-created_at")
        )

        product = request.query_params.get("product")
        movement_type = request.query_params.get("movement_type")

        if product:
            movements = movements.filter(product_id=product)

        if movement_type:
            movements = movements.filter(movement_type=movement_type)

        serializer = ProductStockMovementSerializer(movements, many=True)

        return Response(
            {
                "success": True,
                "message": "Product stock movements fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =====================================================
#                   PRODUCT DOCUMENT
# =====================================================


class ProductDocumentListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        documents = (
            ProductDocument.objects.filter(product__company=request.user)
            .select_related(
                "product",
            )
            .order_by("-created_at")
        )

        product = request.query_params.get("product")
        document_type = request.query_params.get("document_type")
        is_active = request.query_params.get("is_active")

        if product:
            documents = documents.filter(product_id=product)

        if document_type:
            documents = documents.filter(document_type=document_type)

        if is_active is not None:
            documents = documents.filter(is_active=is_active.lower() == "true")

        serializer = ProductDocumentSerializer(
            documents, many=True, context={"request": request}
        )

        return Response(
            {
                "success": True,
                "message": "Product documents fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = ProductDocumentSerializer(
            data=request.data, context={"request": request}
        )

        if serializer.is_valid():
            product = serializer.validated_data["product"]

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Product does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            document = serializer.save()

            response_serializer = ProductDocumentSerializer(
                document, context={"request": request}
            )

            return Response(
                {
                    "success": True,
                    "message": "Product document uploaded successfully.",
                    "data": response_serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Product document upload failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class ProductDocumentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, document_id):
        return get_object_or_404(
            ProductDocument,
            id=document_id,
            product__company=request.user,
        )

    def get(self, request, document_id):
        document = self.get_object(request, document_id)

        serializer = ProductDocumentSerializer(document, context={"request": request})

        return Response(
            {
                "success": True,
                "message": "Product document fetched successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, document_id):
        document = self.get_object(request, document_id)

        serializer = ProductDocumentSerializer(
            document, data=request.data, context={"request": request}
        )

        if serializer.is_valid():
            product = serializer.validated_data.get("product", document.product)

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Product does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            document = serializer.save()

            response_serializer = ProductDocumentSerializer(
                document, context={"request": request}
            )

            return Response(
                {
                    "success": True,
                    "message": "Product document updated successfully.",
                    "data": response_serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product document update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, document_id):
        document = self.get_object(request, document_id)

        serializer = ProductDocumentSerializer(
            document, data=request.data, partial=True, context={"request": request}
        )

        if serializer.is_valid():
            product = serializer.validated_data.get("product", document.product)

            if product.company_id != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Product does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            document = serializer.save()

            response_serializer = ProductDocumentSerializer(
                document, context={"request": request}
            )

            return Response(
                {
                    "success": True,
                    "message": "Product document updated successfully.",
                    "data": response_serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Product document update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, document_id):
        document = self.get_object(request, document_id)

        document.is_active = False
        document.save(update_fields=["is_active", "updated_at"])

        return Response(
            {
                "success": True,
                "message": "Product document deleted successfully.",
                "data": None,
            },
            status=status.HTTP_200_OK,
        )
