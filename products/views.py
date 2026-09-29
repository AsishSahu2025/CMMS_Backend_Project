from django.db import models, transaction

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404

from .models import Product, ProductCategory, ProductStockMovement, ProductWarehouseStock, StatusChoices
from .utils import generate_product_uid

from .serializers import (
    ProductCreateSerializer,
    ProductStockTransferSerializer,
    ProductUpdateSerializer,
    ProductListSerializer,
    ProductDetailSerializer,
    AddProductCategorySerializer,
    ListProductCategorySerializer,
)

# =============================================================
#                       ADD PRODUCT
# =============================================================


class ProductAddAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = ProductCreateSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        company = request.user

        product_uid = generate_product_uid(company)

        product = serializer.save(
            product_uid=product_uid,
            status=StatusChoices.IN_DEVELOPMENT,
        )

        return Response(
            {
                "success": True,
                "message": "Product created successfully.",
                "data": ProductCreateSerializer(
                    product,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =============================================================
#                       UPDATE PRODUCT
# =============================================================


class ProductUpdateView(APIView):

    permission_classes = [IsAuthenticated]

    def put(self, request, product_uid):

        product = get_object_or_404(
            Product,
            product_uid=product_uid,
            company=request.user,
        )

        serializer = ProductUpdateSerializer(
            product,
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        product = serializer.save()

        return Response(
            {
                "success": True,
                "message": "Product updated successfully.",
                "data": ProductUpdateSerializer(
                    product,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, product_uid):

        product = get_object_or_404(
            Product,
            product_uid=product_uid,
            company=request.user,
        )

        serializer = ProductUpdateSerializer(
            product,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        product = serializer.save()

        return Response(
            {
                "success": True,
                "message": "Product updated successfully.",
                "data": ProductUpdateSerializer(
                    product,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                    LIST ALL PRODUCTS
# =============================================================


class AllProductView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        products = Product.objects.filter(company=request.user).select_related(
            "product_category",
            "warehouse",
            "department",
            "rack",
            "shelf",
        )

        is_active = request.query_params.get("is_active")

        if is_active is not None:

            if is_active.lower() == "true":

                products = products.filter(is_active=True)

            elif is_active.lower() == "false":

                products = products.filter(is_active=False)

        product_lifecycle_status = request.query_params.get("status")

        if product_lifecycle_status:

            products = products.filter(status__iexact=product_lifecycle_status)

        product_status = request.query_params.get("product_status")

        if product_status:

            products = products.filter(product_status__iexact=product_status)

        warehouse = request.query_params.get("warehouse")

        if warehouse:

            products = products.filter(warehouse_id=warehouse)

        department = request.query_params.get("department")

        if department:

            products = products.filter(department_id=department)

        rack = request.query_params.get("rack")

        if rack:

            products = products.filter(rack_id=rack)

        shelf = request.query_params.get("shelf")

        if shelf:

            products = products.filter(shelf_id=shelf)

        product_category = request.query_params.get("product_category")

        if product_category:

            products = products.filter(product_category_id=product_category)

        lifecycle_stage = request.query_params.get("lifecycle_stage")

        if lifecycle_stage:

            products = products.filter(lifecycle_stage__iexact=lifecycle_stage)

        current_trl = request.query_params.get("current_trl")

        if current_trl:

            products = products.filter(current_trl__iexact=current_trl)

        search = request.query_params.get("search")

        if search:

            products = products.filter(
                models.Q(name__icontains=search)
                | models.Q(product_uid__icontains=search)
                | models.Q(sku__icontains=search)
                | models.Q(qr_code__icontains=search)
                | models.Q(lead_engineer__icontains=search)
                | models.Q(project_name__icontains=search)
            )

        ordering = request.query_params.get(
            "ordering",
            "-created_at",
        )

        allowed_ordering = [
            "name",
            "-name",
            "created_at",
            "-created_at",
            "price",
            "-price",
        ]

        if ordering in allowed_ordering:

            products = products.order_by(ordering)

        else:

            products = products.order_by("-created_at")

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


# =============================================================
#                       DELETE PRODUCT
# =============================================================


class ProductDeleteView(APIView):

    permission_classes = [IsAuthenticated]

    def delete(self, request, product_uid):

        product = get_object_or_404(
            Product,
            product_uid=product_uid,
            company=request.user,
        )

        product_name = product.name

        product.delete()

        return Response(
            {
                "success": True,
                "message": (f"Product '{product_name}' " "deleted successfully."),
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                       PRODUCT DETAIL
# =============================================================


class ProductDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, product_uid):

        product = get_object_or_404(
            Product.objects.select_related(
                "product_category",
                "warehouse",
                "department",
                "rack",
                "shelf",
            ),
            product_uid=product_uid,
            company=request.user,
        )

        serializer = ProductDetailSerializer(
            product,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": ("Product details retrieved successfully."),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                  ADD PRODUCT CATEGORY
# =============================================================


class ProductCategoryAddAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = AddProductCategorySerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        category = serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": ("Product category created successfully."),
                "data": AddProductCategorySerializer(
                    category,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =============================================================
#                 LIST PRODUCT CATEGORIES
# =============================================================


class ProductCategoryListView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        is_active = request.query_params.get(
            "is_active",
            "true",
        )

        if isinstance(is_active, str):

            is_active = is_active.lower() == "true"

        queryset = ProductCategory.objects.filter(
            company=request.user,
            is_active=is_active,
        )

        serializer = ListProductCategorySerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": ("Product categories retrieved successfully."),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                DELETE PRODUCT CATEGORY
# =============================================================


class ProductCategoryDeleteView(APIView):

    permission_classes = [IsAuthenticated]

    def delete(self, request, id):

        category = get_object_or_404(
            ProductCategory,
            id=id,
            company=request.user,
        )

        category_name = category.category_name

        category.delete()

        return Response(
            {
                "success": True,
                "message": (
                    f"Product Category '{category_name}' " "deleted successfully."
                ),
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                UPDATE PRODUCT CATEGORY
# =============================================================


class ProductCategoryUpdateView(APIView):

    permission_classes = [IsAuthenticated]

    def put(self, request, id):

        category = get_object_or_404(
            ProductCategory,
            id=id,
            company=request.user,
        )

        serializer = AddProductCategorySerializer(
            category,
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        category = serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": ("Product category updated successfully."),
                "data": AddProductCategorySerializer(
                    category,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, id):

        category = get_object_or_404(
            ProductCategory,
            id=id,
            company=request.user,
        )

        serializer = AddProductCategorySerializer(
            category,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        category = serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": ("Product category updated successfully."),
                "data": AddProductCategorySerializer(
                    category,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )

# ===========================================================
#        STOCK TRANSFER FROM ONE WAREHOUSE TO ANOTHER
# ===========================================================
class ProductStockTransferAPIView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        serializer = ProductStockTransferSerializer(
            data=request.data, context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        product = serializer.validated_data["product"]

        from_warehouse = serializer.validated_data["from_warehouse"]

        to_warehouse = serializer.validated_data["to_warehouse"]

        quantity = serializer.validated_data["quantity"]

        remarks = serializer.validated_data.get("remarks")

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
                    "message": (
                        "Product stock does not " "exist in the source warehouse."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if source_stock.available_quantity < quantity:

            return Response(
                {
                    "success": False,
                    "message": ("Insufficient available stock."),
                    "available_quantity": (source_stock.available_quantity),
                    "requested_quantity": quantity,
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

        if not destination_stock:

            destination_stock = ProductWarehouseStock.objects.create(
                product=product,
                warehouse=to_warehouse,
                quantity=0,
                reserved_quantity=0,
            )

        source_stock.quantity -= quantity

        source_stock.save()

        destination_stock.quantity += quantity

        destination_stock.save()

        movement = ProductStockMovement.objects.create(
            company=request.user,
            product=product,
            movement_type="TRANSFER",
            from_warehouse=from_warehouse,
            to_warehouse=to_warehouse,
            quantity=quantity,
            remarks=remarks,
        )

        return Response(
            {
                "success": True,
                "message": ("Stock transferred successfully."),
                "data": {
                    "movement_id": movement.id,
                    "product": product.id,
                    "from_warehouse": from_warehouse.id,
                    "to_warehouse": to_warehouse.id,
                    "quantity": quantity,
                    "source_available_quantity": (source_stock.available_quantity),
                    "destination_available_quantity": (
                        destination_stock.available_quantity
                    ),
                },
            },
            status=status.HTTP_200_OK,
        )
