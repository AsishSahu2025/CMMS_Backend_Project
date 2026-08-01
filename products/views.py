
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Product, ProductCategory, StatusChoices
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
import uuid


def generate_product_uid(company):
    return str(uuid.uuid4())


# -------------  Add Product View -----------------

class ProductAddAPIView(generics.CreateAPIView):
    permission_classes = [IsAuthenticated]
    queryset = Product.objects.all()
    serializer_class = ProductCreateSerializer

    def perform_create(self, serializer):
        company = self.request.user
        product_uid = generate_product_uid(company)
        serializer.save(company=company, product_uid=product_uid, status=StatusChoices.IN_DEVELOPMENT)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        return Response(
            {
                "success": True,
                "message": "Product created successfully.",
                "data": serializer.data
            },
            status=status.HTTP_201_CREATED
        )
        
        
        
        
# ---------------------  Update Product View -----------------
                                                                                                             
class ProductUpdateView(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProductUpdateSerializer
    lookup_field = "product_uid"

    def get_queryset(self):
       
        return Product.objects.filter(company = self.request.user)
    
    
    
    
    
# ---------------------  List All Products View -----------------
class AllProductView(generics.ListAPIView): # fetch all products for the authenticated company
    permission_classes = [IsAuthenticated]
    serializer_class = ProductListSerializer

    def get_queryset(self):
        return (
            Product.objects
            .filter(company=self.request.user)
            .select_related("product_category")
        )
        
        
        
        

#---------------------  Delete Product View -----------------
class ProductDeleteView(generics.DestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProductDeleteSerializer  
    lookup_field = "product_uid"

    def get_queryset(self):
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
        
        
        
        
        
#---------------------  Product Detail View -----------------        
class ProductDetailView(generics.RetrieveAPIView): # fetch a single product's details
    permission_classes = [IsAuthenticated]
    serializer_class = ProductDetailSerializer
    lookup_field = "product_uid"
    
    def get_queryset(self):
        return Product.objects.filter(company=self.request.user)
    
    
    
    
#--------------------Add Product Category View--------------------  
class ProductCategoryAddAPIView(generics.CreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AddProductCategorySerializer

    def perform_create(self, serializer):
        company = self.request.user
        serializer.save(company=company)
        
        
        
        
        
# --------------------List Product Category View when is_active is True--------------------   
class ProductCategoryListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ListProductCategorySerializer
    

    def get_queryset(self):
        
        is_active = self.request.query_params.get("is_active", True)
       
        queryset = ProductCategory.objects.filter(
                company=self.request.user,is_active=is_active
            )

        return queryset
    
    

#  --------------------Delete Product Category View--------------------
class ProductCategoryDeleteView(generics.DestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProductCategoryDeleteSerializer
    lookup_field = "id"

    def get_queryset(self):
        return ProductCategory.objects.filter(company=self.request.user)
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        category_name = instance.category_name
        self.perform_destroy(instance)

        return Response(
            {
                "status": True,
                "message": f"Product Category '{category_name}' deleted successfully."
            },
            status=status.HTTP_200_OK
        )
        
        
        
 #............Product Category Update View................
 
class ProductCategoryUpdateView(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AddProductCategorySerializer
    lookup_field = "id"
    def perform_update(self, serializer):
            company = self.request.user
            serializer.save(company=company) 
    def get_queryset(self):
        return ProductCategory.objects.filter(company=self.request.user)
        



    
   
    
    
    