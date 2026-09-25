from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404

from .models import Product, ProductCategory, StatusChoices
from .utils import generate_product_uid

from .serializers import (
    ProductCreateSerializer,
    ProductDeleteSerializer,
    ProductUpdateSerializer,
    ProductListSerializer,
    ProductDetailSerializer,
    AddProductCategorySerializer,
    ProductCategoryDeleteSerializer,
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
            company=company,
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
        )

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
                "status": True,
                "message": f"Product '{product_name}' deleted successfully.",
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
                "message": "Product details retrieved successfully.",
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
                "message": "Product category created successfully.",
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
                "message": "Product categories retrieved successfully.",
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
                "status": True,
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
                "message": "Product category updated successfully.",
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
                "message": "Product category updated successfully.",
                "data": AddProductCategorySerializer(
                    category,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )
