from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import (
    RawMaterial,
    RawMaterialWarehouseStock,
    RawMaterialStockMovement,
)

from .serializers import (
    RawMaterialCreateSerializer,
    RawMaterialUpdateSerializer,
    RawMaterialListSerializer,
    RawMaterialDetailSerializer,
    RawMaterialWarehouseStockSerializer,
    RawMaterialStockMovementSerializer,
    RawMaterialStockTransferSerializer,
)

# =========================================================
#                   RAW MATERIAL CREATE
# =========================================================


class RawMaterialAddAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = RawMaterialCreateSerializer(
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():

            raw_material = serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Raw material created successfully.",
                    "data": RawMaterialDetailSerializer(raw_material).data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Validation error.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


# =========================================================
#                   RAW MATERIAL LIST
# =========================================================


class AllRawMaterialView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        raw_materials = (
            RawMaterial.objects.filter(company=request.user)
            .select_related(
                "company",
                "warehouse",
                "department",
                "rack",
                "shelf",
            )
            .prefetch_related("warehouse_stocks")
        )

        # -----------------------------------------------------
        # Active Filter
        # -----------------------------------------------------

        is_active = request.query_params.get("is_active")

        if is_active is not None:

            raw_materials = raw_materials.filter(is_active=is_active.lower() == "true")

        # -----------------------------------------------------
        # Search
        # -----------------------------------------------------

        search = request.query_params.get("search")

        if search:

            from django.db.models import Q

            raw_materials = raw_materials.filter(
                Q(name__icontains=search) | Q(code__icontains=search)
            )

        # -----------------------------------------------------
        # Warehouse Filter
        # -----------------------------------------------------

        warehouse = request.query_params.get("warehouse")

        if warehouse:

            raw_materials = raw_materials.filter(warehouse_id=warehouse)

        # -----------------------------------------------------
        # Department Filter
        # -----------------------------------------------------

        department = request.query_params.get("department")

        if department:

            raw_materials = raw_materials.filter(department_id=department)

        # -----------------------------------------------------
        # Unit Filter
        # -----------------------------------------------------

        unit = request.query_params.get("unit")

        if unit:

            raw_materials = raw_materials.filter(unit=unit)

        serializer = RawMaterialListSerializer(
            raw_materials,
            many=True,
        )

        return Response(
            {
                "success": True,
                "message": "Raw materials retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
#                   RAW MATERIAL DETAILS
# =========================================================


class RawMaterialDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        raw_material = get_object_or_404(
            RawMaterial.objects.select_related(
                "company",
                "warehouse",
                "department",
                "rack",
                "shelf",
            ).prefetch_related("warehouse_stocks"),
            id=pk,
            company=request.user,
        )

        serializer = RawMaterialDetailSerializer(raw_material)

        return Response(
            {
                "success": True,
                "message": "Raw material retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
#                   RAW MATERIAL UPDATE
# =========================================================


class RawMaterialUpdateView(APIView):

    permission_classes = [IsAuthenticated]

    def put(self, request, pk):

        raw_material = get_object_or_404(
            RawMaterial,
            id=pk,
            company=request.user,
        )

        serializer = RawMaterialUpdateSerializer(
            raw_material,
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():

            raw_material = serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Raw material updated successfully.",
                    "data": RawMaterialDetailSerializer(raw_material).data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Validation error.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):

        raw_material = get_object_or_404(
            RawMaterial,
            id=pk,
            company=request.user,
        )

        serializer = RawMaterialUpdateSerializer(
            raw_material,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        if serializer.is_valid():

            raw_material = serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Raw material updated successfully.",
                    "data": RawMaterialDetailSerializer(raw_material).data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Validation error.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


# =========================================================
#                   RAW MATERIAL DELETE
# =========================================================


class RawMaterialDeleteView(APIView):

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):

        raw_material = get_object_or_404(
            RawMaterial,
            id=pk,
            company=request.user,
        )

        raw_material.delete()

        return Response(
            {
                "success": True,
                "message": "Raw material deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
#            RAW MATERIAL WAREHOUSE STOCK LIST
# =========================================================


class RawMaterialWarehouseStockListAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        stocks = RawMaterialWarehouseStock.objects.filter(
            raw_material__company=request.user
        ).select_related(
            "raw_material",
            "warehouse",
            "department",
            "rack",
            "shelf",
        )

        # -----------------------------------------------------
        # Raw Material Filter
        # -----------------------------------------------------

        raw_material = request.query_params.get("raw_material")

        if raw_material:

            stocks = stocks.filter(raw_material_id=raw_material)

        # -----------------------------------------------------
        # Warehouse Filter
        # -----------------------------------------------------

        warehouse = request.query_params.get("warehouse")

        if warehouse:

            stocks = stocks.filter(warehouse_id=warehouse)

        # -----------------------------------------------------
        # Department Filter
        # -----------------------------------------------------

        department = request.query_params.get("department")

        if department:

            stocks = stocks.filter(department_id=department)

        serializer = RawMaterialWarehouseStockSerializer(
            stocks,
            many=True,
        )

        return Response(
            {
                "success": True,
                "message": ("Raw material warehouse stocks " "retrieved successfully."),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
#            RAW MATERIAL WAREHOUSE STOCK CREATE
# =========================================================


class RawMaterialWarehouseStockCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        serializer = RawMaterialWarehouseStockSerializer(data=request.data)

        if not serializer.is_valid():

            return Response(
                {
                    "success": False,
                    "message": "Validation error.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_material = serializer.validated_data["raw_material"]

        warehouse = serializer.validated_data["warehouse"]

        # -----------------------------------------------------
        # Company Validation
        # -----------------------------------------------------

        if raw_material.company_id != request.user.id:

            return Response(
                {
                    "success": False,
                    "message": ("Raw material does not belong " "to your company."),
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        if warehouse.company_id != request.user.id:

            return Response(
                {
                    "success": False,
                    "message": ("Warehouse does not belong " "to your company."),
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        # -----------------------------------------------------
        # Duplicate Stock Validation
        # -----------------------------------------------------

        if RawMaterialWarehouseStock.objects.filter(
            raw_material=raw_material,
            warehouse=warehouse,
        ).exists():

            return Response(
                {
                    "success": False,
                    "message": (
                        "Stock already exists for this "
                        "raw material in this warehouse."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -----------------------------------------------------
        # Create Stock
        # -----------------------------------------------------

        stock = serializer.save()

        return Response(
            {
                "success": True,
                "message": ("Raw material warehouse stock " "created successfully."),
                "data": RawMaterialWarehouseStockSerializer(stock).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =========================================================
#          RAW MATERIAL STOCK MOVEMENT LIST
# =========================================================


class RawMaterialStockMovementListAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        movements = RawMaterialStockMovement.objects.filter(
            company=request.user
        ).select_related(
            "company",
            "raw_material",
            "from_warehouse",
            "to_warehouse",
        )

        # -----------------------------------------------------
        # Raw Material Filter
        # -----------------------------------------------------

        raw_material = request.query_params.get("raw_material")

        if raw_material:

            movements = movements.filter(raw_material_id=raw_material)

        # -----------------------------------------------------
        # Movement Type Filter
        # -----------------------------------------------------

        movement_type = request.query_params.get("movement_type")

        if movement_type:

            movements = movements.filter(movement_type=movement_type)

        # -----------------------------------------------------
        # From Warehouse Filter
        # -----------------------------------------------------

        from_warehouse = request.query_params.get("from_warehouse")

        if from_warehouse:

            movements = movements.filter(from_warehouse_id=from_warehouse)

        # -----------------------------------------------------
        # To Warehouse Filter
        # -----------------------------------------------------

        to_warehouse = request.query_params.get("to_warehouse")

        if to_warehouse:

            movements = movements.filter(to_warehouse_id=to_warehouse)

        serializer = RawMaterialStockMovementSerializer(
            movements,
            many=True,
        )

        return Response(
            {
                "success": True,
                "message": ("Raw material stock movements " "retrieved successfully."),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =========================================================
#          RAW MATERIAL STOCK TRANSFER
# =========================================================


class RawMaterialStockTransferAPIView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        serializer = RawMaterialStockTransferSerializer(
            data=request.data,
            context={"request": request},
        )

        if not serializer.is_valid():

            return Response(
                {
                    "success": False,
                    "message": "Validation error.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_material = serializer.validated_data["raw_material"]

        from_warehouse = serializer.validated_data["from_warehouse"]

        to_warehouse = serializer.validated_data["to_warehouse"]

        quantity = serializer.validated_data["quantity"]

        remarks = serializer.validated_data.get("remarks")

        # =====================================================
        # SOURCE STOCK
        # =====================================================

        source_stock = get_object_or_404(
            RawMaterialWarehouseStock.objects.select_for_update(),
            raw_material=raw_material,
            warehouse=from_warehouse,
        )

        # =====================================================
        # CHECK AVAILABLE STOCK
        # =====================================================

        if source_stock.available_quantity < quantity:

            return Response(
                {
                    "success": False,
                    "message": "Insufficient available stock.",
                    "available_quantity": (source_stock.available_quantity),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # =====================================================
        # DESTINATION STOCK
        # =====================================================

        (
            destination_stock,
            created,
        ) = RawMaterialWarehouseStock.objects.select_for_update().get_or_create(
            raw_material=raw_material,
            warehouse=to_warehouse,
            defaults={
                "quantity": 0,
                "reserved_quantity": 0,
            },
        )

        # =====================================================
        # UPDATE SOURCE STOCK
        # =====================================================

        source_stock.quantity -= quantity

        source_stock.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )

        # =====================================================
        # UPDATE DESTINATION STOCK
        # =====================================================

        destination_stock.quantity += quantity

        destination_stock.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )

        # =====================================================
        # UPDATE DIRECT RAW MATERIAL LOCATION
        # =====================================================

        raw_material.warehouse = to_warehouse

        raw_material.department = None
        raw_material.rack = None
        raw_material.shelf = None

        raw_material.save(
            update_fields=[
                "warehouse",
                "department",
                "rack",
                "shelf",
                "updated_at",
            ]
        )

        # =====================================================
        # CREATE MOVEMENT HISTORY
        # =====================================================

        movement = RawMaterialStockMovement.objects.create(
            company=request.user,
            raw_material=raw_material,
            movement_type="TRANSFER",
            from_warehouse=from_warehouse,
            to_warehouse=to_warehouse,
            quantity=quantity,
            remarks=remarks,
        )

        # =====================================================
        # RESPONSE
        # =====================================================

        return Response(
            {
                "success": True,
                "message": ("Raw material stock transferred " "successfully."),
                "data": {
                    "movement_id": movement.id,
                    "raw_material": raw_material.id,
                    "from_warehouse": (from_warehouse.id),
                    "to_warehouse": (to_warehouse.id),
                    "quantity": quantity,
                    "source_stock_quantity": (source_stock.quantity),
                    "source_reserved_quantity": (source_stock.reserved_quantity),
                    "source_available_quantity": (source_stock.available_quantity),
                    "destination_stock_quantity": (destination_stock.quantity),
                    "destination_reserved_quantity": (
                        destination_stock.reserved_quantity
                    ),
                    "destination_available_quantity": (
                        destination_stock.available_quantity
                    ),
                    "current_warehouse": (raw_material.warehouse_id),
                    "current_department": (raw_material.department_id),
                    "current_rack": (raw_material.rack_id),
                    "current_shelf": (raw_material.shelf_id),
                },
            },
            status=status.HTTP_200_OK,
        )
