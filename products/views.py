from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from .models import Product, StatusChoices
from .serializers import ProductCreateSerializer, ProductUpdateSerializer
from .utils import generate_product_uid

# Create your views here.
class ProductAddAPIView(generics.CreateAPIView):
    permission_classes = [IsAuthenticated]
    queryset = Product.objects.all()
    serializer_class = ProductCreateSerializer

    def perform_create(self, serializer):
        company = self.request.user
        product_uid = generate_product_uid(company)
        serializer.save(company=company, product_uid=product_uid, status=StatusChoices.IN_DEVELOPMENT)

                                                                                                             
class ProductUpdateView(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProductUpdateSerializer
    lookup_field = "product_uid"

    def get_queryset(self):
        return Product.objects.filter(company = self.request.user)
    

class AllProductView(generics.ListAPIView):
    pass