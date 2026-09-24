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

# --------------------- Add Product ---------------------


class ProductAddAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ProductCreateSerializer(data=request.data)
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
                "data": ProductCreateSerializer(product).data,
            },
            status=status.HTTP_201_CREATED,
        )


# --------------------- Update Product ---------------------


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
        )

        serializer.is_valid(raise_exception=True)
        product = serializer.save()

        return Response(
            {
                "success": True,
                "message": "Product updated successfully.",
                "data": ProductUpdateSerializer(product).data,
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
        )

        serializer.is_valid(raise_exception=True)
        product = serializer.save()

        return Response(
            {
                "success": True,
                "message": "Product updated successfully.",
                "data": ProductUpdateSerializer(product).data,
            },
            status=status.HTTP_200_OK,
        )


# --------------------- List All Products ---------------------


class AllProductView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        products = Product.objects.filter(company=request.user).select_related(
            "product_category"
        )

        serializer = ProductListSerializer(
            products,
            many=True,
        )

        return Response(
            {
                "success": True,
                "message": "Products retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# --------------------- Delete Product ---------------------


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


# --------------------- Product Detail ---------------------


class ProductDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, product_uid):
        product = get_object_or_404(
            Product.objects.select_related("product_category"),
            product_uid=product_uid,
            company=request.user,
        )

        serializer = ProductDetailSerializer(product)

        return Response(
            {
                "success": True,
                "message": "Product details retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# --------------------- Add Product Category ---------------------


class ProductCategoryAddAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AddProductCategorySerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        category = serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Product category created successfully.",
                "data": AddProductCategorySerializer(category).data,
            },
            status=status.HTTP_201_CREATED,
        )


# --------------------- List Product Categories ---------------------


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
        )

        return Response(
            {
                "success": True,
                "message": "Product categories retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# --------------------- Delete Product Category ---------------------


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


# --------------------- Update Product Category ---------------------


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
        )

        serializer.is_valid(raise_exception=True)

        category = serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Product category updated successfully.",
                "data": AddProductCategorySerializer(category).data,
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
        )

        serializer.is_valid(raise_exception=True)

        category = serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Product category updated successfully.",
                "data": AddProductCategorySerializer(category).data,
            },
            status=status.HTTP_200_OK,
        )
