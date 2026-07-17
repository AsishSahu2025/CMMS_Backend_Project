from rest_framework import response, serializers
from .models import *

class ProductCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Product
        fields = "__all__"
        read_only_fields = ["product_uid","company"]
    
    def validate(self, attrs):
        start_date = attrs.get("start_date")
        target_date = attrs.get("target_date")

        if start_date and target_date and target_date < start_date:
            raise serializers.ValidationError({"message":"Target date must be greater than or equal to the start date."})
        
        return attrs
    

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


class ProductListSerializer(serializers.ModelSerializer):
    product_category = serializers.CharField(source="product_category.category_name", read_only=True)

    class Meta:
        model = Product
        fields = [
            "product_uid",
            "name",
            "product_category",
           # "version",
        ]
        
class ProductDetailSerializer(serializers.ModelSerializer):
   # product_category = serializers.CharField(source="product_category.category_name", read_only=True)

    class Meta:
        model = Product
        fields = "__all__"
        
      
        
class ProductDeleteSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Product
        fields = ["product_uid"]
        read_only_fields = ["product_uid"]
        
    def validate(self, attrs):
        product_uid = attrs.get("product_uid")
        if not Product.objects.filter(product_uid=product_uid).exists():
             raise serializers.ValidationError({"message": "Product with the given UID does not exist."})
        return attrs