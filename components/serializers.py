from rest_framework import serializers

from .models import ComponentCategory, Component
from products.models import Product
from warehouses.models import (
    Warehouse,
    WarehouseDepartment,
    Rack,
    Shelf,
)

# ==============================================================
#               COMPONENT CATEGORY SERIALIZER
# ==============================================================


class ComponentCategorySerializer(serializers.ModelSerializer):

    class Meta:
        model = ComponentCategory
        fields = "__all__"
        read_only_fields = [
            "company",
            "code",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        request = self.context.get("request")

        if not request:
            raise serializers.ValidationError("Request context is required.")

        company = self.instance.company if self.instance else request.user

        name = attrs.get(
            "name",
            self.instance.name if self.instance else None,
        )

        if not name:
            raise serializers.ValidationError({"name": "Category name is required."})

        queryset = ComponentCategory.objects.filter(
            company=company,
            name__iexact=name,
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError(
                {"name": ("A component category with this name " "already exists.")}
            )

        return attrs


# ==============================================================
#                   COMPONENT SERIALIZER
# ==============================================================


class ComponentSerializer(serializers.ModelSerializer):

    company_name = serializers.CharField(
        source="company.company_name",
        read_only=True,
    )

    product_name = serializers.CharField(
        source="product.name",
        read_only=True,
    )

    warehouse_name = serializers.CharField(
        source="warehouse.name",
        read_only=True,
        allow_null=True,
    )

    department_name = serializers.CharField(
        source="department.name",
        read_only=True,
        allow_null=True,
    )

    rack_name = serializers.CharField(
        source="rack.name",
        read_only=True,
        allow_null=True,
    )

    shelf_name = serializers.CharField(
        source="shelf.name",
        read_only=True,
        allow_null=True,
    )

    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )

    stock_quantity = serializers.IntegerField(read_only=True)

    reserved_quantity = serializers.IntegerField(read_only=True)

    available_quantity = serializers.IntegerField(read_only=True)

    category = serializers.PrimaryKeyRelatedField(
        queryset=ComponentCategory.objects.all(),
        write_only=True,
    )

    product = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(),
    )

    warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all(),
        required=False,
        allow_null=True,
    )

    department = serializers.PrimaryKeyRelatedField(
        queryset=WarehouseDepartment.objects.all(),
        required=False,
        allow_null=True,
    )

    rack = serializers.PrimaryKeyRelatedField(
        queryset=Rack.objects.all(),
        required=False,
        allow_null=True,
    )

    shelf = serializers.PrimaryKeyRelatedField(
        queryset=Shelf.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Component
        fields = "__all__"
        read_only_fields = [
            "company",
            "created_at",
            "updated_at",
        ]

    def to_representation(self, instance):

        data = super().to_representation(instance)

        data["priority"] = instance.get_priority_display()
        data["status"] = instance.get_status_display()

        return data

    def validate(self, attrs):

        request = self.context.get("request")

        if not request:
            raise serializers.ValidationError("Request context is required.")

        company = self.instance.company if self.instance else request.user

        product = attrs.get(
            "product",
            self.instance.product if self.instance else None,
        )

        category = attrs.get(
            "category",
            self.instance.category if self.instance else None,
        )

        warehouse = attrs.get(
            "warehouse",
            self.instance.warehouse if self.instance else None,
        )

        department = attrs.get(
            "department",
            self.instance.department if self.instance else None,
        )

        rack = attrs.get(
            "rack",
            self.instance.rack if self.instance else None,
        )

        shelf = attrs.get(
            "shelf",
            self.instance.shelf if self.instance else None,
        )

        component_name = attrs.get(
            "component_name",
            self.instance.component_name if self.instance else None,
        )

        if not product:
            raise serializers.ValidationError({"product": "Product is required."})

        if product.company_id != company.id:
            raise serializers.ValidationError(
                {"product": ("Selected product does not belong " "to your company.")}
            )

        if not category:
            raise serializers.ValidationError(
                {"category": "Component category is required."}
            )

        if category.company_id != company.id:
            raise serializers.ValidationError(
                {
                    "category": (
                        "Selected component category does not "
                        "belong to your company."
                    )
                }
            )

        if warehouse:

            if warehouse.company_id != company.id:
                raise serializers.ValidationError(
                    {
                        "warehouse": (
                            "Selected warehouse does not " "belong to your company."
                        )
                    }
                )

        if department:

            if department.warehouse.company_id != company.id:
                raise serializers.ValidationError(
                    {
                        "department": (
                            "Selected department does not " "belong to your company."
                        )
                    }
                )

            if not warehouse:
                raise serializers.ValidationError(
                    {
                        "department": (
                            "Warehouse is required when " "department is selected."
                        )
                    }
                )

            if department.warehouse_id != warehouse.id:
                raise serializers.ValidationError(
                    {
                        "department": (
                            "Department must belong to " "the selected warehouse."
                        )
                    }
                )

        if rack:

            if rack.company_id != company.id:
                raise serializers.ValidationError(
                    {"rack": ("Selected rack does not " "belong to your company.")}
                )

            if not warehouse:
                raise serializers.ValidationError(
                    {"rack": ("Warehouse is required when " "rack is selected.")}
                )

            if rack.warehouse_id != warehouse.id:
                raise serializers.ValidationError(
                    {"rack": ("Rack must belong to " "the selected warehouse.")}
                )

            if (
                department
                and rack.department_id
                and rack.department_id != department.id
            ):
                raise serializers.ValidationError(
                    {"rack": ("Rack must belong to " "the selected department.")}
                )

        if shelf:

            if shelf.company_id != company.id:
                raise serializers.ValidationError(
                    {"shelf": ("Selected shelf does not " "belong to your company.")}
                )

            if not rack:
                raise serializers.ValidationError(
                    {"shelf": ("Rack is required when " "shelf is selected.")}
                )

            if shelf.rack_id != rack.id:
                raise serializers.ValidationError(
                    {"shelf": ("Shelf must belong to " "the selected rack.")}
                )

            if warehouse:
                if shelf.rack.warehouse_id != warehouse.id:
                    raise serializers.ValidationError(
                        {"shelf": ("Shelf must belong to " "the selected warehouse.")}
                    )

        if not component_name:
            raise serializers.ValidationError(
                {"component_name": "Component name is required."}
            )

        queryset = Component.objects.filter(
            company=company,
            product=product,
            category=category,
            component_name__iexact=component_name,
        )

        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError(
                {
                    "component_name": (
                        "A component with this name already "
                        "exists for this product and category."
                    )
                }
            )

        return attrs


# =========================================================
#           COMPONENTS STOCK TRANSFER
# =========================================================
class ComponentStockTransferSerializer(serializers.Serializer):

    component = serializers.PrimaryKeyRelatedField(queryset=Component.objects.all())

    from_warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all()
    )

    to_warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all())

    quantity = serializers.IntegerField(min_value=1)

    remarks = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate(self, attrs):

        company = self.context["request"].user

        component = attrs["component"]

        from_warehouse = attrs["from_warehouse"]

        to_warehouse = attrs["to_warehouse"]

        if component.company_id != company.id:

            raise serializers.ValidationError(
                {"component": ("Component does not belong " "to your company.")}
            )

        if from_warehouse.company_id != company.id:

            raise serializers.ValidationError(
                {
                    "from_warehouse": (
                        "Source warehouse does not " "belong to your company."
                    )
                }
            )

        if to_warehouse.company_id != company.id:

            raise serializers.ValidationError(
                {
                    "to_warehouse": (
                        "Destination warehouse does not " "belong to your company."
                    )
                }
            )

        if from_warehouse.id == to_warehouse.id:

            raise serializers.ValidationError(
                {
                    "to_warehouse": (
                        "Source and destination " "warehouses must be different."
                    )
                }
            )

        return attrs
