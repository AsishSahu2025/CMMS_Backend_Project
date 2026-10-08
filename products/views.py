import csv

from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404

from rest_framework import request, status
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

        name = request.data.get("name")

        if name is None or not str(name).strip():
            return Response(
                {
                    "success": False,
                    "message": "Product name is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if Product.objects.filter(
            company=request.user,
            name__iexact=str(name).strip(),
            is_active=True,
        ).exists():
            return Response(
                {
                    "success": False,
                    "message": "A product with this name already exists.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        product_category = request.data.get("product_category")

        if product_category:
            if not ProductCategory.objects.filter(
                id=product_category,
                company=request.user,
                is_active=True,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid product category.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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


# ===========================================
#              PRODUCT DETAIL
# ===========================================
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

        if "name" in request.data:
            name = request.data.get("name")

            if name is None or not str(name).strip():
                return Response(
                    {
                        "success": False,
                        "message": "Product name is required.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if (
                Product.objects.filter(
                    company=request.user,
                    name__iexact=str(name).strip(),
                    is_active=True,
                )
                .exclude(id=product.id)
                .exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "A product with this name already exists.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if "product_category" in request.data:
            product_category = request.data.get("product_category")

            if (
                product_category
                and not ProductCategory.objects.filter(
                    id=product_category,
                    company=request.user,
                    is_active=True,
                ).exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "Invalid product category.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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

        # Product name validation
        if "name" in request.data:
            name = request.data.get("name")

            if name is None or not str(name).strip():
                return Response(
                    {
                        "success": False,
                        "message": "Product name is required.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Duplicate product name validation
            if (
                Product.objects.filter(
                    company=request.user,
                    name__iexact=str(name).strip(),
                    is_active=True,
                )
                .exclude(id=product.id)
                .exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "A product with this name already exists.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if "product_category" in request.data:
            product_category = request.data.get("product_category")

            if (
                product_category
                and not ProductCategory.objects.filter(
                    id=product_category,
                    company=request.user,
                    is_active=True,
                ).exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "Invalid product category.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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

        # is_active validation
        if is_active is not None:
            if is_active.lower() not in ["true", "false"]:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid is_active value. Use true or false.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            products = products.filter(is_active=is_active.lower() == "true")

        # status validation
        if status_value:
            valid_statuses = [choice[0] for choice in Product.STATUS_CHOICES]

            if status_value not in valid_statuses:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid status value.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            products = products.filter(status=status_value)

        # product_status validation
        if product_status:
            valid_product_statuses = [
                choice[0] for choice in Product.PRODUCT_STATUS_CHOICES
            ]

            if product_status not in valid_product_statuses:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid product_status value.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            products = products.filter(product_status=product_status)

        # search validation
        if search:
            search = search.strip()

            if len(search) > 100:
                return Response(
                    {
                        "success": False,
                        "message": "Search value cannot exceed 100 characters.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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

        # is_active validation
        if is_active is not None:
            if is_active.lower() not in ["true", "false"]:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid is_active value. Use true or false.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            categories = categories.filter(is_active=is_active.lower() == "true")

        # search validation
        if search:
            search = search.strip()

            if len(search) > 100:
                return Response(
                    {
                        "success": False,
                        "message": "Search value cannot exceed 100 characters.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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

        # Category name validation
        category_name = request.data.get("category_name")

        if category_name is None or not str(category_name).strip():
            return Response(
                {
                    "success": False,
                    "message": "Category name is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        category_name = str(category_name).strip()

        # Duplicate category validation
        if ProductCategory.objects.filter(
            company=request.user,
            category_name__iexact=category_name,
            is_active=True,
        ).exists():
            return Response(
                {
                    "success": False,
                    "message": "A category with this name already exists.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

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


# =========================================
#             PRODUCT CATEGORY DETAIL
# ========================================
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

        # Category name validation
        if "category_name" in request.data:
            category_name = request.data.get("category_name")

            if category_name is None or not str(category_name).strip():
                return Response(
                    {
                        "success": False,
                        "message": "Category name is required.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            category_name = str(category_name).strip()

            # Duplicate category validation
            if (
                ProductCategory.objects.filter(
                    company=request.user,
                    category_name__iexact=category_name,
                    is_active=True,
                )
                .exclude(id=category.id)
                .exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "A category with this name already exists.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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

        # Category name validation
        if "category_name" in request.data:
            category_name = request.data.get("category_name")

            if category_name is None or not str(category_name).strip():
                return Response(
                    {
                        "success": False,
                        "message": "Category name is required.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            category_name = str(category_name).strip()

            # Duplicate category validation
            if (
                ProductCategory.objects.filter(
                    company=request.user,
                    category_name__iexact=category_name,
                    is_active=True,
                )
                .exclude(id=category.id)
                .exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "A category with this name already exists.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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

        product_id = request.query_params.get("product")
        category_id = request.query_params.get("category")

        if not product_id:
            return Response(
                {
                    "success": False,
                    "message": "Product ID is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        product = get_object_or_404(
            Product,
            id=product_id,
            company=request.user,
        )

        components = (
            ProductComponent.objects.filter(
                product=product,
                is_active=True,
            )
            .select_related(
                "product",
                "component",
                "component__category",
            )
            .order_by("id")
        )

        if category_id:
            components = components.filter(
                component__category_id=category_id
            )

        serializer = ProductComponentSerializer(
            components,
            many=True,
        )

        return Response(
            {
                "success": True,
                "message": "Product components fetched successfully.",
                "data": {
                    "product": product.id,
                    "product_code": product.product_code,
                    "product_name": product.name,
                    "category": category_id,
                    "components": serializer.data,
                },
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

            # Duplicate component validation
            if ProductComponent.objects.filter(
                product=product,
                component=component,
                is_active=True,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "This component is already added to this product.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Component quantity validation
            quantity = serializer.validated_data.get("quantity")

            if quantity is not None and quantity <= 0:
                return Response(
                    {
                        "success": False,
                        "message": "Component quantity must be greater than zero.",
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


# =====================================================
#                 PRODUCT COMPONENT DETAIL
# =====================================================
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

            # Duplicate component validation
            if (
                ProductComponent.objects.filter(
                    product=product,
                    component=selected_component,
                    is_active=True,
                )
                .exclude(id=component.id)
                .exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "This component is already added to this product.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Component quantity validation
            quantity = serializer.validated_data.get("quantity")

            if quantity is not None and quantity <= 0:
                return Response(
                    {
                        "success": False,
                        "message": "Component quantity must be greater than zero.",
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

            # Duplicate component validation
            if (
                ProductComponent.objects.filter(
                    product=product,
                    component=selected_component,
                    is_active=True,
                )
                .exclude(id=component.id)
                .exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "This component is already added to this product.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Component quantity validation
            quantity = serializer.validated_data.get("quantity")

            if quantity is not None and quantity <= 0:
                return Response(
                    {
                        "success": False,
                        "message": "Component quantity must be greater than zero.",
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

        # Product filter validation
        if product:
            if not Product.objects.filter(
                id=product,
                company=request.user,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid product.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            raw_materials = raw_materials.filter(product_id=product)

        # Raw material filter validation
        if raw_material:
            if not RawMaterial.objects.filter(
                id=raw_material,
                company=request.user,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid raw material.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            raw_materials = raw_materials.filter(raw_material_id=raw_material)

        # is_active validation
        if is_active is not None:
            if is_active.lower() not in ["true", "false"]:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid is_active value. Use true or false.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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

            # Duplicate raw material validation
            if ProductRawMaterial.objects.filter(
                product=product,
                raw_material=raw_material,
                is_active=True,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "This raw material is already added to this product.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Quantity validation
            quantity = serializer.validated_data.get("quantity")

            if quantity is not None and quantity <= 0:
                return Response(
                    {
                        "success": False,
                        "message": "Raw material quantity must be greater than zero.",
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


# ===============================================
#            PRODUCT RAW MATERIAL DETAIL
# ===============================================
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

            # Duplicate raw material validation
            if (
                ProductRawMaterial.objects.filter(
                    product=product,
                    raw_material=selected_raw_material,
                    is_active=True,
                )
                .exclude(id=raw_material.id)
                .exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "This raw material is already added to this product.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Quantity validation
            quantity = serializer.validated_data.get("quantity")

            if quantity is not None and quantity <= 0:
                return Response(
                    {
                        "success": False,
                        "message": "Raw material quantity must be greater than zero.",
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

            # Duplicate raw material validation
            if (
                ProductRawMaterial.objects.filter(
                    product=product,
                    raw_material=selected_raw_material,
                    is_active=True,
                )
                .exclude(id=raw_material.id)
                .exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "This raw material is already added to this product.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Quantity validation
            quantity = serializer.validated_data.get("quantity")

            if quantity is not None and quantity <= 0:
                return Response(
                    {
                        "success": False,
                        "message": "Raw material quantity must be greater than zero.",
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

        # Product filter validation
        if product:
            if not Product.objects.filter(
                id=product,
                company=request.user,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid product.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            stocks = stocks.filter(product_id=product)

        # Warehouse filter validation
        if warehouse:
            if not Warehouse.objects.filter(
                id=warehouse,
                company=request.user,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid warehouse.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            stocks = stocks.filter(warehouse_id=warehouse)

        # Department filter validation
        if department:
            if not Department.objects.filter(
                id=department,
                company=request.user,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid department.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            stocks = stocks.filter(department_id=department)

        # Rack filter validation
        if rack:
            if not Rack.objects.filter(
                id=rack,
                company=request.user,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid rack.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            stocks = stocks.filter(rack_id=rack)

        # Shelf filter validation
        if shelf:
            if not Shelf.objects.filter(
                id=shelf,
                company=request.user,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid shelf.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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

            # Duplicate product and warehouse validation
            if ProductWarehouseStock.objects.filter(
                product=product,
                warehouse=warehouse,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Stock for this product already exists in this warehouse.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Quantity validation
            quantity = serializer.validated_data.get("quantity")

            if quantity is not None and quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Reserved quantity validation
            reserved_quantity = serializer.validated_data.get("reserved_quantity")

            if reserved_quantity is not None and reserved_quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if (
                quantity is not None
                and reserved_quantity is not None
                and reserved_quantity > quantity
            ):
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be greater than quantity.",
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


# =====================================================
#               PRODUCT WAREHOUSE STOCK DETAIL
# =====================================================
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

            # Duplicate product and warehouse validation
            if (
                ProductWarehouseStock.objects.filter(
                    product=product,
                    warehouse=warehouse,
                )
                .exclude(id=stock.id)
                .exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "Stock for this product already exists in this warehouse.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Quantity validation
            quantity = serializer.validated_data.get("quantity")

            if quantity is not None and quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Reserved quantity validation
            reserved_quantity = serializer.validated_data.get("reserved_quantity")

            if reserved_quantity is not None and reserved_quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if (
                quantity is not None
                and reserved_quantity is not None
                and reserved_quantity > quantity
            ):
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be greater than quantity.",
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

            # Duplicate product and warehouse validation
            if (
                ProductWarehouseStock.objects.filter(
                    product=product,
                    warehouse=warehouse,
                )
                .exclude(id=stock.id)
                .exists()
            ):
                return Response(
                    {
                        "success": False,
                        "message": "Stock for this product already exists in this warehouse.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Quantity validation
            quantity = serializer.validated_data.get("quantity")

            if quantity is not None and quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Reserved quantity validation
            reserved_quantity = serializer.validated_data.get("reserved_quantity")

            if reserved_quantity is not None and reserved_quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Use existing quantity when quantity is not being updated
            final_quantity = quantity if quantity is not None else stock.quantity

            # Use existing reserved quantity when not being updated
            final_reserved_quantity = (
                reserved_quantity
                if reserved_quantity is not None
                else stock.reserved_quantity
            )

            if final_reserved_quantity > final_quantity:
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be greater than quantity.",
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
