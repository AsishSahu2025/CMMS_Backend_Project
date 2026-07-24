from rest_framework import response, serializers
from .models import *

# ----------------------  Product Create Serializer -----------------

class ProductCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = "__all__"
        read_only_fields = ["product_uid","company","created_at","updated_at"]

    def validate(self, attrs):
        start_date = attrs.get("start_date")
        target_date = attrs.get("target_date")

        if start_date and target_date and target_date < start_date:
            raise serializers.ValidationError({"message":"Target date must be greater than or equal to the start date."})
        
        return attrs   
    
    
    
    
#----------------------  Product Update Serializer -----------------    

class ProductUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = "__all__"
        read_only_fields = ["product_uid","company","created_at","updated_at"]

    def validate(self, attrs):
        start_date = attrs.get("start_date",self.instance.start_date)
        target_date = attrs.get("target_date", self.instance.target_date)

        if start_date and target_date and target_date < start_date:
            raise serializers.ValidationError({"message":"Target date must be greater than or equal to the start date."})
        
        return attrs
    
    
    
    
    
# ----------------------  Product List Serializer -----------------

class ProductListSerializer(serializers.ModelSerializer):
    product_category = serializers.CharField(source="product_category.category_name", read_only=True)

    class Meta:
        model = Product
        fields = [
            "product_uid",
            "name",
            "product_category",
            "company",
           
        ]
        
        
             
# ----------------------  Product Detail Serializer -----------------
        
class ProductDetailSerializer(serializers.ModelSerializer):
   # product_category = serializers.CharField(source="product_category.category_name", read_only=True)

    class Meta:
        model = Product
        fields = "__all__"
        
        
        
        
      
# ----------------------  Product Delete Serializer -----------------
        
class ProductDeleteSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Product
        fields = []
        
        
        
        
        
#----------------------AddProductCategory Serializers -----------------
class addproductcategoryserializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = "__all__"
        read_only_fields = ["company"]
    def validate(self, attrs):
        company = self.context['request'].user
        category_name = attrs.get("category_name")

        if ProductCategory.objects.filter(company=company, category_name=category_name).exists():
            raise serializers.ValidationError({"message": "Product_Category with the given name is already associated with this company."})
        
        return attrs
    
    
    
    
    
#----------------------View ProductCategory Serializers -----------------  
    
class ListProductCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = [ "category_name" ]
        read_only_fields = ["company"]
        
    def validate(self, attrs):
        company = self.context['request'].user
        category_name = attrs.get("category_name")

        if ProductCategory.objects.filter(company=company, category_name=category_name).exists():
            raise serializers.ValidationError({"message": "Product_Category with the given name is already associated with this company."})
        
        return attrs
    
    
    
    
    
#----------------------Delete ProductCategory Serializers -----------------

class ProductCategoryDeleteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductCategory
        fields = []