from rest_framework import serializers

from warehouses.models import Warehouse

from .models import (
    Product,
    ProductCategory,
    ProductComponent,
    ProductRawMaterial,
    ProductWarehouseStock,
    ProductStockMovement,
    ProductDocument,
)


class ProductCategorySerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)

    class Meta:
        model = ProductCategory
        fields = [
            "id",
            "company",
            "company_name",
            "category_name",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "company_name",
            "created_at",
            "updated_at",
        ]


class ProductCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "product_category",
            "name",
            "description",
            "product_serial_num",
            "product_version",
            "bom_version",
            "lifecycle_stage",
            "current_trl",
            "target_trl",
            "project_name",
            "lead_engineer",
            "design_owner",
            "start_date",
            "target_date",
            "status",
            "product_status",
            "model_number",
            "part_number",
            "firmware_version",
            "hardware_version",
            "processor",
            "memory",
            "storage",
            "power_supply",
            "connectivity",
            "interfaces",
            "enclosure_type",
            "dimensions",
            "sku",
            "price",
            "cost_price",
            "qr_code",
            "expire_date",
            "is_active",
        ]


class ProductUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "product_category",
            "name",
            "description",
            "product_serial_num",
            "product_version",
            "bom_version",
            "lifecycle_stage",
            "current_trl",
            "target_trl",
            "project_name",
            "lead_engineer",
            "design_owner",
            "start_date",
            "target_date",
            "status",
            "product_status",
            "model_number",
            "part_number",
            "firmware_version",
            "hardware_version",
            "processor",
            "memory",
            "storage",
            "power_supply",
            "connectivity",
            "interfaces",
            "enclosure_type",
            "dimensions",
            "sku",
            "price",
            "cost_price",
            "qr_code",
            "expire_date",
            "is_active",
        ]


class ProductListSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)
    product_category_name = serializers.CharField(
        source="product_category.category_name", read_only=True
    )
    stock_quantity = serializers.IntegerField(read_only=True)
    reserved_quantity = serializers.IntegerField(read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "product_code",
            "name",
            "description",
            "company",
            "company_name",
            "product_category",
            "product_category_name",
            "product_serial_num",
            "product_version",
            "bom_version",
            "lifecycle_stage",
            "current_trl",
            "target_trl",
            "project_name",
            "lead_engineer",
            "design_owner",
            "start_date",
            "target_date",
            "status",
            "product_status",
            "model_number",
            "part_number",
            "firmware_version",
            "hardware_version",
            "processor",
            "memory",
            "storage",
            "power_supply",
            "connectivity",
            "interfaces",
            "enclosure_type",
            "dimensions",
            "sku",
            "price",
            "cost_price",
            "qr_code",
            "expire_date",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "is_active",
            "created_at",
            "updated_at",
        ]


class ProductDetailSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)
    product_category_name = serializers.CharField(
        source="product_category.category_name", read_only=True
    )
    stock_quantity = serializers.IntegerField(read_only=True)
    reserved_quantity = serializers.IntegerField(read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "product_code",
            "name",
            "description",
            "company",
            "company_name",
            "product_category",
            "product_category_name",
            "product_serial_num",
            "product_version",
            "bom_version",
            "lifecycle_stage",
            "current_trl",
            "target_trl",
            "project_name",
            "lead_engineer",
            "design_owner",
            "start_date",
            "target_date",
            "status",
            "product_status",
            "model_number",
            "part_number",
            "firmware_version",
            "hardware_version",
            "processor",
            "memory",
            "storage",
            "power_supply",
            "connectivity",
            "interfaces",
            "enclosure_type",
            "dimensions",
            "sku",
            "price",
            "cost_price",
            "qr_code",
            "expire_date",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "product_code",
            "company_name",
            "product_category_name",
            "stock_quantity",
            "reserved_quantity",
            "available_quantity",
            "created_at",
            "updated_at",
        ]


class ProductDeleteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id",
            "product_code",
            "name",
            "is_active",
        ]
        read_only_fields = [
            "id",
            "product_code",
            "name",
            "is_active",
        ]


class ProductComponentSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.product_code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    component_name = serializers.CharField(
        source="component.component_name", read_only=True
    )

    class Meta:
        model = ProductComponent
        fields = [
            "id",
            "product",
            "product_code",
            "product_name",
            "component",
            "component_name",
            "quantity",
            "unit",
            "is_optional",
            "remarks",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "product_code",
            "product_name",
            "component_name",
            "created_at",
            "updated_at",
        ]


class ProductRawMaterialSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.product_code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    raw_material_name = serializers.CharField(
        source="raw_material.name", read_only=True
    )

    class Meta:
        model = ProductRawMaterial
        fields = [
            "id",
            "product",
            "product_code",
            "product_name",
            "raw_material",
            "raw_material_name",
            "quantity",
            "unit",
            "is_optional",
            "remarks",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "product_code",
            "product_name",
            "raw_material_name",
            "created_at",
            "updated_at",
        ]


class ProductWarehouseStockSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.product_code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    rack_name = serializers.CharField(source="rack.name", read_only=True)
    shelf_name = serializers.CharField(source="shelf.name", read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)

    class Meta:
        model = ProductWarehouseStock
        fields = [
            "id",
            "product",
            "product_code",
            "product_name",
            "warehouse",
            "warehouse_name",
            "department",
            "department_name",
            "rack",
            "rack_name",
            "shelf",
            "shelf_name",
            "quantity",
            "reserved_quantity",
            "available_quantity",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "product_code",
            "product_name",
            "warehouse_name",
            "department_name",
            "rack_name",
            "shelf_name",
            "available_quantity",
            "created_at",
            "updated_at",
        ]


class ProductStockMovementSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.company_name", read_only=True)
    product_code = serializers.CharField(source="product.product_code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    from_warehouse_name = serializers.CharField(
        source="from_warehouse.name", read_only=True
    )
    to_warehouse_name = serializers.CharField(
        source="to_warehouse.name", read_only=True
    )

    class Meta:
        model = ProductStockMovement
        fields = [
            "id",
            "company",
            "company_name",
            "product",
            "product_code",
            "product_name",
            "movement_type",
            "from_warehouse",
            "from_warehouse_name",
            "to_warehouse",
            "to_warehouse_name",
            "quantity",
            "remarks",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "company_name",
            "product_code",
            "product_name",
            "from_warehouse_name",
            "to_warehouse_name",
            "created_at",
        ]


class ProductStockTransferSerializer(serializers.Serializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    from_warehouse = serializers.PrimaryKeyRelatedField(
        queryset=Warehouse.objects.all()
    )
    to_warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all())
    quantity = serializers.IntegerField(min_value=1)
    remarks = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate(self, attrs):
        if attrs["from_warehouse"].id == attrs["to_warehouse"].id:
            raise serializers.ValidationError(
                {
                    "to_warehouse": "Source and destination warehouses cannot be the same."
                }
            )

        product = attrs["product"]
        from_warehouse = attrs["from_warehouse"]
        to_warehouse = attrs["to_warehouse"]

        if product.company_id != from_warehouse.company_id:
            raise serializers.ValidationError(
                {
                    "from_warehouse": "Source warehouse must belong to the same company as the product."
                }
            )

        if product.company_id != to_warehouse.company_id:
            raise serializers.ValidationError(
                {
                    "to_warehouse": "Destination warehouse must belong to the same company as the product."
                }
            )

        return attrs


class ProductDocumentSerializer(serializers.ModelSerializer):
    product_code = serializers.CharField(source="product.product_code", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    document_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductDocument
        fields = [
            "id",
            "product",
            "product_code",
            "product_name",
            "document_type",
            "document",
            "document_url",
            "title",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "product_code",
            "product_name",
            "document_url",
            "created_at",
            "updated_at",
        ]

    def get_document_url(self, obj):
        if not obj.document:
            return None

        request = self.context.get("request")

        if request:
            return request.build_absolute_uri(obj.document.url)

        return obj.document.url
