from rest_framework import serializers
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