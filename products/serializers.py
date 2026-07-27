from rest_framework import serializers
from .models import *
from .business_rules import LIFECYCLE_TRL_MAPPING


class ProductCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Product
        fields = "__all__"
        read_only_fields = ["product_uid","company","status"]
    
    def validate(self, attrs):
        start_date = attrs.get("start_date")
        target_date = attrs.get("target_date")

        if start_date and target_date and target_date < start_date:
            raise serializers.ValidationError({"message":"Target date must be greater than or equal to the start date."})
        
        product_category = attrs.get("product_category")

        if (
            product_category
            and product_category.company_id != self.context["request"].user.id
        ):
            raise serializers.ValidationError({
                "product_category": "Invalid product category."
            })
        
        # ----------------------------------------------------
        # Lifecycle Stage Validation
        # ----------------------------------------------------

        lifecycle_stage = attrs.get("lifecycle_stage")
        current_trl = attrs.get("current_trl")

        allowed_trls = LIFECYCLE_TRL_MAPPING.get(lifecycle_stage)

        if (allowed_trls is not None and current_trl not in allowed_trls):
            raise serializers.ValidationError({
                "current_trl": (
                    f"{current_trl} is not allowed for "
                    f"{lifecycle_stage.replace('_', ' ').title()} stage."
                )
            })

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