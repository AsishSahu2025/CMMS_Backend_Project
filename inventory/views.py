from django.db import models
from django.http import HttpResponse

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404

from openpyxl import Workbook, load_workbook

from organizations.authentication import CustomJWTAuthentication

from .models import InventoryProduct
from .serializers import (
    InventoryProductSerializer,
    InventoryProductListSerializer,
    InventoryProductCreateUpdateSerializer,
)

# =======================================================
#                    CREATE INVENTORY PRODUCT
# =======================================================


class InventoryProductCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = InventoryProductCreateUpdateSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Inventory product created successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


# =======================================================
#    GET INVENTORY PRODUCTS   SEARCH + FILTER + LIST
# =======================================================


class InventoryProductListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = (
            InventoryProduct.objects.filter(company=request.user)
            .select_related(
                "product",
                "category",
                "supplier",
            )
            .order_by("-created_at")
        )

        is_active = request.query_params.get("is_active")

        if is_active is not None:
            if is_active.lower() == "true":
                queryset = queryset.filter(is_active=True)
            elif is_active.lower() == "false":
                queryset = queryset.filter(is_active=False)

        product_status = request.query_params.get("status")

        if product_status:
            queryset = queryset.filter(status__iexact=product_status)

        category = request.query_params.get("category")

        if category:
            queryset = queryset.filter(category_id=category)

        supplier = request.query_params.get("supplier")

        if supplier:
            queryset = queryset.filter(supplier_id=supplier)

        product = request.query_params.get("product")

        if product:
            queryset = queryset.filter(product_id=product)

        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                models.Q(product__name__icontains=search)
                | models.Q(sku__icontains=search)
                | models.Q(description__icontains=search)
            )

        serializer = InventoryProductListSerializer(
            queryset,
            many=True,
        )

        return Response(
            {
                "success": True,
                "message": "Inventory products retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#                    GET SINGLE PRODUCT
# =======================================================


class InventoryProductDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        product = get_object_or_404(
            InventoryProduct.objects.select_related(
                "product",
                "category",
                "supplier",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = InventoryProductSerializer(
            product,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Inventory product retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#                    UPDATE INVENTORY PRODUCT
# =======================================================


class InventoryProductUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        product = get_object_or_404(
            InventoryProduct,
            pk=pk,
            company=request.user,
        )

        serializer = InventoryProductCreateUpdateSerializer(
            product,
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Inventory product updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):
        product = get_object_or_404(
            InventoryProduct,
            pk=pk,
            company=request.user,
        )

        serializer = InventoryProductCreateUpdateSerializer(
            product,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Inventory product updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#                    DELETE INVENTORY PRODUCT
# =======================================================


class InventoryProductDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        product = get_object_or_404(
            InventoryProduct,
            pk=pk,
            company=request.user,
        )

        product_name = product.product.name if product.product else product.sku

        product.delete()

        return Response(
            {
                "success": True,
                "message": (
                    f"Inventory product '{product_name}' " "deleted successfully."
                ),
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#                    INVENTORY SUMMARY
# =======================================================


class InventoryProductSummaryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        products = InventoryProduct.objects.filter(
            company=request.user,
            is_active=True,
        )

        total_products = products.count()

        available = products.filter(status="AVAILABLE").count()

        stock_low = products.filter(status="STOCK_LOW").count()

        stock_out = products.filter(status="STOCK_OUT").count()

        total_value = sum(
            product.price * product.stock_quantity for product in products
        )

        return Response(
            {
                "success": True,
                "message": "Inventory summary retrieved successfully.",
                "data": {
                    "total_products": total_products,
                    "available": available,
                    "stock_low": stock_low,
                    "stock_out": stock_out,
                    "total_value": total_value,
                },
            },
            status=status.HTTP_200_OK,
        )


# ======================================================
#               IMPORT INVENTORY PRODUCTS
# ======================================================


class InventoryProductImportAPIView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        file = request.FILES.get("file")

        if not file:
            return Response(
                {
                    "success": False,
                    "message": "Please upload an Excel file.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not file.name.endswith((".xlsx", ".xlsm")):
            return Response(
                {
                    "success": False,
                    "message": "Only Excel files are allowed.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            workbook = load_workbook(file)
            worksheet = workbook.active

            headers = [cell.value for cell in worksheet[1]]

            required_headers = [
                "product",
                "sku",
                "description",
                "price",
                "cost_price",
                "stock_quantity",
                "reserved_quantity",
                "status",
                "qr_code",
                "expire_date",
                "is_active",
            ]

            missing_headers = [
                header for header in required_headers if header not in headers
            ]

            if missing_headers:
                return Response(
                    {
                        "success": False,
                        "message": "Required columns are missing.",
                        "missing_columns": missing_headers,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            imported_products = []
            errors = []

            for row_number, row in enumerate(
                worksheet.iter_rows(
                    min_row=2,
                    values_only=True,
                ),
                start=2,
            ):
                row_data = dict(zip(headers, row))

                product_id = row_data.get("product")
                sku = row_data.get("sku")

                if not product_id or not sku:
                    errors.append(
                        {
                            "row": row_number,
                            "message": "Product and SKU are required.",
                        }
                    )
                    continue

                try:
                    product_id = int(product_id)
                except (ValueError, TypeError):
                    errors.append(
                        {
                            "row": row_number,
                            "message": "Product must be a valid product ID.",
                        }
                    )
                    continue

                if InventoryProduct.objects.filter(
                    company=request.user,
                    sku=sku,
                ).exists():
                    errors.append(
                        {
                            "row": row_number,
                            "sku": sku,
                            "message": "SKU already exists.",
                        }
                    )
                    continue

                if InventoryProduct.objects.filter(
                    product_id=product_id,
                ).exists():
                    errors.append(
                        {
                            "row": row_number,
                            "product": product_id,
                            "message": "This product already has an inventory record.",
                        }
                    )
                    continue

                try:
                    product = request.user.products.get(id=product_id)
                except Product.DoesNotExist:
                    errors.append(
                        {
                            "row": row_number,
                            "product": product_id,
                            "message": "Product does not belong to your company.",
                        }
                    )
                    continue

                try:
                    inventory_product = InventoryProduct.objects.create(
                        company=request.user,
                        product=product,
                        sku=sku,
                        description=row_data.get("description") or "",
                        price=row_data.get("price") or 0,
                        cost_price=row_data.get("cost_price") or 0,
                        stock_quantity=row_data.get("stock_quantity") or 0,
                        reserved_quantity=row_data.get("reserved_quantity") or 0,
                        status=row_data.get("status") or "AVAILABLE",
                        qr_code=row_data.get("qr_code") or "",
                        expire_date=row_data.get("expire_date"),
                        is_active=(
                            row_data.get("is_active")
                            if row_data.get("is_active") is not None
                            else True
                        ),
                    )

                    imported_products.append(inventory_product)

                except Exception as e:
                    errors.append(
                        {
                            "row": row_number,
                            "message": str(e),
                        }
                    )

            serializer = InventoryProductSerializer(
                imported_products,
                many=True,
                context={"request": request},
            )

            return Response(
                {
                    "success": True,
                    "message": (
                        f"{len(imported_products)} "
                        "inventory products imported successfully."
                    ),
                    "imported_count": len(imported_products),
                    "error_count": len(errors),
                    "data": serializer.data,
                    "errors": errors,
                },
                status=status.HTTP_201_CREATED,
            )

        except Exception as e:
            return Response(
                {
                    "success": False,
                    "message": "Failed to import Excel file.",
                    "error": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


# =======================================================
#           EXPORT INVENTORY PRODUCTS
# =======================================================


class InventoryProductExportAPIView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        products = (
            InventoryProduct.objects.filter(company=request.user)
            .select_related(
                "product",
                "category",
                "supplier",
            )
            .order_by("-created_at")
        )

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Inventory Products"

        headers = [
            "id",
            "product",
            "sku",
            "description",
            "price",
            "cost_price",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "status",
            "qr_code",
            "expire_date",
            "is_active",
            "category",
            "supplier",
            "created_at",
            "updated_at",
        ]

        worksheet.append(headers)

        for inventory_product in products:
            worksheet.append(
                [
                    inventory_product.id,
                    (
                        inventory_product.product.name
                        if inventory_product.product
                        else ""
                    ),
                    inventory_product.sku,
                    inventory_product.description,
                    inventory_product.price,
                    inventory_product.cost_price,
                    inventory_product.stock_quantity,
                    inventory_product.reserved_quantity,
                    inventory_product.available_quantity,
                    inventory_product.status,
                    inventory_product.qr_code,
                    inventory_product.expire_date,
                    inventory_product.is_active,
                    (
                        inventory_product.category.category_name
                        if inventory_product.category
                        else ""
                    ),
                    (
                        inventory_product.supplier.name
                        if inventory_product.supplier
                        else ""
                    ),
                    inventory_product.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                    inventory_product.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
                ]
            )

        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter

            for cell in column:
                if cell.value is not None:
                    max_length = max(
                        max_length,
                        len(str(cell.value)),
                    )

            worksheet.column_dimensions[column_letter].width = min(
                max_length + 2,
                40,
            )

        response = HttpResponse(
            content_type=(
                "application/vnd.openxmlformats-officedocument." "spreadsheetml.sheet"
            )
        )

        response["Content-Disposition"] = (
            'attachment; filename="inventory_products.xlsx"'
        )

        workbook.save(response)

        return response
