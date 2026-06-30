from rest_framework import generics
from .models import Product
from .serializers import ProductCreateSerializer

# Create your views here.
class ProductAddAPIView(generics.CreateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductCreateSerializer