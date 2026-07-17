from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Product
from .serializers import (
    ProductCreateSerializer,
    ProductDeleteSerializer,
    ProductUpdateSerializer,
    ProductListSerializer,
    ProductDetailSerializer,
)
from .utils import generate_product_uid

# Create your views here.
class ProductAddAPIView(generics.CreateAPIView):
    permission_classes = [IsAuthenticated]
    queryset = Product.objects.all()
    serializer_class = ProductCreateSerializer

    def perform_create(self, serializer):
        company = self.request.user
        product_uid = generate_product_uid(company)
        serializer.save(company=company, product_uid=product_uid)

                                                                                                             
class ProductUpdateView(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProductUpdateSerializer
    lookup_field = "product_uid"

    def get_queryset(self):
        print("User:", self.request.user)
        print("Authenticated:", self.request.user.is_authenticated)
        print("Products:", Product.objects.filter(company=self.request.user))
        return Product.objects.filter(company = self.request.user)
    

class AllProductView(generics.ListAPIView): # fetch all products for the authenticated company
    permission_classes = [IsAuthenticated]
    serializer_class = ProductListSerializer

    # def get_queryset(self):
    #    company = self.request.user
    #    return Product.objects.filter(company=company)
    def get_queryset(self):
        return (
            Product.objects
            .filter(company=self.request.user)
            .select_related("product_category")
        )


class DeleteProductView(generics.DestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProductDeleteSerializer  
    lookup_field = "product_uid"

    def get_queryset(self):
        print("Delete API run successfully")
        print("User:", self.request.user)
        return Product.objects.filter(company=self.request.user)
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        product_name = instance.name
        self.perform_destroy(instance)

        return Response(
            {
                "status": True,
                "message": f"Product '{product_name}' deleted successfully."
            },
            status=status.HTTP_200_OK
        )
class ProductDetailView(generics.RetrieveAPIView): # fetch a single product's details
    permission_classes = [IsAuthenticated]
    serializer_class = ProductDetailSerializer
    lookup_field = "product_uid"

    def get_queryset(self):
        return Product.objects.filter(company=self.request.user)