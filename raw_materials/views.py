from django.db import transaction
from django.db.models import Q

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from warehouses.models import Rack, Shelf, Warehouse, WarehouseDepartment

from .models import (
    RawMaterial,
    RawMaterialWarehouseStock,
    RawMaterialStockMovement,
)

from .serializers import (
    RawMaterialSerializer,
    RawMaterialStockInSerializer,
    RawMaterialStockOutSerializer,
    RawMaterialWarehouseStockSerializer,
    RawMaterialStockMovementSerializer,
)

import pandas as pd

from django.http import HttpResponse
from .models import RawMaterialWarehouseStock


class RawMaterialListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = RawMaterial.objects.filter(company=request.user).prefetch_related(
            "warehouse_stocks",
            "stock_movements",
        )

        search = request.query_params.get("search")
        material_type = request.query_params.get("material_type")
        unit = request.query_params.get("unit")
        is_active = request.query_params.get("is_active")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(code__icontains=search)
                | Q(material_type__icontains=search)
                | Q(grade__icontains=search)
                | Q(manufacturer__icontains=search)
                | Q(part_number__icontains=search)
                | Q(supplier__icontains=search)
            )

        if material_type:
            queryset = queryset.filter(material_type=material_type)

        if unit:
            queryset = queryset.filter(unit=unit)

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        serializer = RawMaterialSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Raw materials retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def post(self, request):
        serializer = RawMaterialSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "message": "Raw material creation failed.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data.copy()

        warehouse = data.pop("warehouse", None)
        department = data.pop("department", None)
        rack = data.pop("rack", None)
        shelf = data.pop("shelf", None)

        quantity = data.pop("quantity", 0)
        reserved_quantity = data.pop("reserved_quantity", 0)
        unit_cost = data.pop("unit_cost", 0)
        reorder_level = data.pop("reorder_level", 0)
        maximum_stock_level = data.pop("maximum_stock_level", 0)
        remarks = data.pop("remarks", None)

        if warehouse and warehouse.company != request.user:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse does not belong to the authenticated company.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if department and department.warehouse_id != warehouse.id:
            return Response(
                {
                    "success": False,
                    "message": "Department must belong to the selected warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if rack and rack.warehouse_id != warehouse.id:
            return Response(
                {
                    "success": False,
                    "message": "Rack must belong to the selected warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if shelf and shelf.rack_id != rack.id:
            return Response(
                {
                    "success": False,
                    "message": "Shelf must belong to the selected rack.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_material = RawMaterial.objects.create(
            company=request.user,
            warehouse=warehouse,
            department=department,
            rack=rack,
            shelf=shelf,
            **data,
        )

        if warehouse:
            RawMaterialWarehouseStock.objects.create(
                raw_material=raw_material,
                warehouse=warehouse,
                department=department,
                rack=rack,
                shelf=shelf,
                quantity=quantity,
                reserved_quantity=reserved_quantity,
                unit_cost=unit_cost,
                reorder_level=reorder_level,
                maximum_stock_level=maximum_stock_level,
            )

            if quantity > 0:
                RawMaterialStockMovement.objects.create(
                    company=request.user,
                    raw_material=raw_material,
                    movement_type=RawMaterialStockMovement.MovementType.STOCK_IN,
                    to_warehouse=warehouse,
                    quantity=quantity,
                    remarks=remarks,
                )

        raw_material.refresh_from_db()

        response_serializer = RawMaterialSerializer(raw_material)

        return Response(
            {
                "success": True,
                "message": "Raw material created successfully.",
                "data": response_serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


class RawMaterialDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        return (
            RawMaterial.objects.filter(
                id=pk,
                company=request.user,
            )
            .prefetch_related(
                "warehouse_stocks",
                "stock_movements",
            )
            .first()
        )

    def get(self, request, pk):
        raw_material = self.get_object(request, pk)

        if not raw_material:
            return Response(
                {
                    "success": False,
                    "message": "Raw material not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialSerializer(
            raw_material,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Raw material retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def put(self, request, pk):
        raw_material = self.get_object(request, pk)

        if not raw_material:
            return Response(
                {
                    "success": False,
                    "message": "Raw material not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        stock_fields = [
            "quantity",
            "reserved_quantity",
            "unit_cost",
            "reorder_level",
            "maximum_stock_level",
        ]

        movement_fields = [
            "movement_type",
            "movement_quantity",
            "remarks",
        ]

        data = {
            key: request.data.get(key)
            for key in request.data
            if key not in stock_fields + movement_fields
        }

        quantity = request.data.get("quantity")
        reserved_quantity = request.data.get("reserved_quantity")
        reorder_level = request.data.get("reorder_level")
        maximum_stock_level = request.data.get("maximum_stock_level")
        unit_cost = request.data.get("unit_cost")

        movement_type = request.data.get("movement_type")
        movement_quantity = request.data.get("movement_quantity")
        remarks = request.data.get("remarks")

        serializer = RawMaterialSerializer(
            raw_material,
            data=data,
            context={"request": request},
        )

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "message": "Raw material update failed.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        warehouse = serializer.validated_data.get(
            "warehouse",
            raw_material.warehouse,
        )

        department = serializer.validated_data.get(
            "department",
            raw_material.department,
        )

        rack = serializer.validated_data.get(
            "rack",
            raw_material.rack,
        )

        shelf = serializer.validated_data.get(
            "shelf",
            raw_material.shelf,
        )

        if warehouse and warehouse.company != request.user:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse does not belong to your company.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if department and (not warehouse or department.warehouse_id != warehouse.id):
            return Response(
                {
                    "success": False,
                    "message": "Department must belong to the selected warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if rack and (not warehouse or rack.warehouse_id != warehouse.id):
            return Response(
                {
                    "success": False,
                    "message": "Rack must belong to the selected warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if shelf and (not rack or shelf.rack_id != rack.id):
            return Response(
                {
                    "success": False,
                    "message": "Shelf must belong to the selected rack.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_material = serializer.save(
            company=request.user,
        )

        stock = RawMaterialWarehouseStock.objects.filter(
            raw_material=raw_material,
            warehouse=warehouse,
        ).first()

        if warehouse:
            if stock:
                stock.department = department
                stock.rack = rack
                stock.shelf = shelf

                if quantity is not None:
                    stock.quantity = int(quantity)

                if reserved_quantity is not None:
                    stock.reserved_quantity = int(reserved_quantity)

                if unit_cost is not None:
                    stock.unit_cost = unit_cost

                if reorder_level is not None:
                    stock.reorder_level = int(reorder_level)

                if maximum_stock_level is not None:
                    stock.maximum_stock_level = int(maximum_stock_level)

                stock.save()

            else:
                stock = RawMaterialWarehouseStock.objects.create(
                    raw_material=raw_material,
                    warehouse=warehouse,
                    department=department,
                    rack=rack,
                    shelf=shelf,
                    quantity=int(quantity or 0),
                    reserved_quantity=int(reserved_quantity or 0),
                    unit_cost=unit_cost or 0,
                    reorder_level=int(reorder_level or 0),
                    maximum_stock_level=int(maximum_stock_level or 0),
                )

        if movement_type and movement_quantity:
            RawMaterialStockMovement.objects.create(
                company=request.user,
                raw_material=raw_material,
                movement_type=movement_type,
                to_warehouse=(warehouse if movement_type == "STOCK_IN" else None),
                from_warehouse=(warehouse if movement_type == "STOCK_OUT" else None),
                quantity=int(movement_quantity),
                remarks=remarks,
            )

        raw_material.refresh_from_db()

        response_serializer = RawMaterialSerializer(
            raw_material,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Raw material updated successfully.",
                "data": response_serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def patch(self, request, pk):
        raw_material = self.get_object(request, pk)

        if not raw_material:
            return Response(
                {
                    "success": False,
                    "message": "Raw material not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        stock_fields = [
            "quantity",
            "reserved_quantity",
            "unit_cost",
            "reorder_level",
            "maximum_stock_level",
        ]

        movement_fields = [
            "movement_type",
            "movement_quantity",
            "remarks",
        ]

        data = {
            key: request.data.get(key)
            for key in request.data
            if key not in stock_fields + movement_fields
        }

        quantity = request.data.get("quantity")
        reserved_quantity = request.data.get("reserved_quantity")
        reorder_level = request.data.get("reorder_level")
        maximum_stock_level = request.data.get("maximum_stock_level")
        unit_cost = request.data.get("unit_cost")

        movement_type = request.data.get("movement_type")
        movement_quantity = request.data.get("movement_quantity")
        remarks = request.data.get("remarks")

        serializer = RawMaterialSerializer(
            raw_material,
            data=data,
            partial=True,
            context={"request": request},
        )

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "message": "Raw material update failed.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        warehouse = serializer.validated_data.get(
            "warehouse",
            raw_material.warehouse,
        )

        department = serializer.validated_data.get(
            "department",
            raw_material.department,
        )

        rack = serializer.validated_data.get(
            "rack",
            raw_material.rack,
        )

        shelf = serializer.validated_data.get(
            "shelf",
            raw_material.shelf,
        )

        if warehouse and warehouse.company != request.user:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse does not belong to your company.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if department and (not warehouse or department.warehouse_id != warehouse.id):
            return Response(
                {
                    "success": False,
                    "message": "Department must belong to the selected warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if rack and (not warehouse or rack.warehouse_id != warehouse.id):
            return Response(
                {
                    "success": False,
                    "message": "Rack must belong to the selected warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if shelf and (not rack or shelf.rack_id != rack.id):
            return Response(
                {
                    "success": False,
                    "message": "Shelf must belong to the selected rack.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_material = serializer.save(
            company=request.user,
        )

        stock = RawMaterialWarehouseStock.objects.filter(
            raw_material=raw_material,
            warehouse=warehouse,
        ).first()

        if warehouse:
            if stock:
                stock.department = department
                stock.rack = rack
                stock.shelf = shelf

                if quantity is not None:
                    stock.quantity = int(quantity)

                if reserved_quantity is not None:
                    stock.reserved_quantity = int(reserved_quantity)

                if unit_cost is not None:
                    stock.unit_cost = unit_cost

                if reorder_level is not None:
                    stock.reorder_level = int(reorder_level)

                if maximum_stock_level is not None:
                    stock.maximum_stock_level = int(maximum_stock_level)

                stock.save()

            else:
                stock = RawMaterialWarehouseStock.objects.create(
                    raw_material=raw_material,
                    warehouse=warehouse,
                    department=department,
                    rack=rack,
                    shelf=shelf,
                    quantity=int(quantity or 0),
                    reserved_quantity=int(reserved_quantity or 0),
                    unit_cost=unit_cost or 0,
                    reorder_level=int(reorder_level or 0),
                    maximum_stock_level=int(maximum_stock_level or 0),
                )

        if movement_type and movement_quantity:
            RawMaterialStockMovement.objects.create(
                company=request.user,
                raw_material=raw_material,
                movement_type=movement_type,
                to_warehouse=(warehouse if movement_type == "STOCK_IN" else None),
                from_warehouse=(warehouse if movement_type == "STOCK_OUT" else None),
                quantity=int(movement_quantity),
                remarks=remarks,
            )

        raw_material.refresh_from_db()

        response_serializer = RawMaterialSerializer(
            raw_material,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Raw material updated successfully.",
                "data": response_serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def delete(self, request, pk):
        raw_material = self.get_object(request, pk)

        if not raw_material:
            return Response(
                {
                    "success": False,
                    "message": "Raw material not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        raw_material.delete()

        return Response(
            {
                "success": True,
                "message": "Raw material deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


class RawMaterialWarehouseStockListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = RawMaterialWarehouseStock.objects.filter(
            raw_material__company=request.user
        ).select_related(
            "raw_material",
            "warehouse",
            "department",
            "rack",
            "shelf",
        )

        raw_material = request.query_params.get("raw_material")

        warehouse = request.query_params.get("warehouse")

        if raw_material:
            queryset = queryset.filter(raw_material_id=raw_material)

        if warehouse:
            queryset = queryset.filter(warehouse_id=warehouse)

        serializer = RawMaterialWarehouseStockSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Raw material stocks retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = RawMaterialWarehouseStockSerializer(data=request.data)

        if serializer.is_valid():
            raw_material = serializer.validated_data["raw_material"]

            if raw_material.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot add stock for another company's raw material.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Raw material stock created successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material stock creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class RawMaterialWarehouseStockDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        return RawMaterialWarehouseStock.objects.filter(
            id=pk, raw_material__company=request.user
        ).first()

    def get(self, request, pk):
        stock = self.get_object(request, pk)

        if not stock:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialWarehouseStockSerializer(stock)

        return Response(
            {
                "success": True,
                "message": "Raw material stock retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        stock = self.get_object(request, pk)

        if not stock:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialWarehouseStockSerializer(stock, data=request.data)

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Raw material stock updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material stock update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):
        stock = self.get_object(request, pk)

        if not stock:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialWarehouseStockSerializer(
            stock, data=request.data, partial=True
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Raw material stock updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material stock update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        stock = self.get_object(request, pk)

        if not stock:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        stock.delete()

        return Response(
            {
                "success": True,
                "message": "Raw material stock deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


class RawMaterialStockMovementListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = RawMaterialStockMovement.objects.filter(
            company=request.user
        ).select_related(
            "raw_material",
            "from_warehouse",
            "to_warehouse",
        )

        raw_material = request.query_params.get("raw_material")

        movement_type = request.query_params.get("movement_type")

        if raw_material:
            queryset = queryset.filter(raw_material_id=raw_material)

        if movement_type:
            queryset = queryset.filter(movement_type=movement_type)

        serializer = RawMaterialStockMovementSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Raw material stock movements retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = RawMaterialStockMovementSerializer(data=request.data)

        if serializer.is_valid():
            raw_material = serializer.validated_data["raw_material"]

            if raw_material.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot create movement for another company's raw material.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Raw material stock movement created successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material stock movement creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class RawMaterialStockMovementDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        return RawMaterialStockMovement.objects.filter(
            id=pk, company=request.user
        ).first()

    def get(self, request, pk):
        movement = self.get_object(request, pk)

        if not movement:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock movement not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialStockMovementSerializer(movement)

        return Response(
            {
                "success": True,
                "message": "Raw material stock movement retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request, pk):
        movement = self.get_object(request, pk)

        if not movement:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock movement not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        movement.delete()

        return Response(
            {
                "success": True,
                "message": "Raw material stock movement deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


class RawMaterialStockInListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = RawMaterialStockMovement.objects.filter(
            company=request.user,
            movement_type=RawMaterialStockMovement.MovementType.STOCK_IN,
        ).select_related(
            "raw_material",
            "to_warehouse",
        )

        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(raw_material__name__icontains=search)
                | Q(raw_material__code__icontains=search)
            )

        serializer = RawMaterialStockInSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Raw material stock in movements retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = RawMaterialStockInSerializer(data=request.data)

        if serializer.is_valid():
            raw_material = serializer.validated_data["raw_material"]
            to_warehouse = serializer.validated_data["to_warehouse"]

            if raw_material.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot create stock in for another company's raw material.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if to_warehouse.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot stock in to another company's warehouse.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            serializer.save(
                company=request.user,
                movement_type=RawMaterialStockMovement.MovementType.STOCK_IN,
            )

            return Response(
                {
                    "success": True,
                    "message": "Raw material stock in created successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material stock in creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class RawMaterialStockOutListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = RawMaterialStockMovement.objects.filter(
            company=request.user,
            movement_type=RawMaterialStockMovement.MovementType.STOCK_OUT,
        ).select_related(
            "raw_material",
            "from_warehouse",
        )

        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(raw_material__name__icontains=search)
                | Q(raw_material__code__icontains=search)
            )

        serializer = RawMaterialStockOutSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Raw material stock out movements retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = RawMaterialStockOutSerializer(data=request.data)

        if serializer.is_valid():
            raw_material = serializer.validated_data["raw_material"]
            from_warehouse = serializer.validated_data["from_warehouse"]

            if raw_material.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot create stock out for another company's raw material.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if from_warehouse.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot stock out from another company's warehouse.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            serializer.save(
                company=request.user,
                movement_type=RawMaterialStockMovement.MovementType.STOCK_OUT,
            )

            return Response(
                {
                    "success": True,
                    "message": "Raw material stock out created successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material stock out creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class RawMaterialWarehouseStockExportView(APIView):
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

        data = []

        for stock in stocks:
            data.append(
                {
                    "raw_material": stock.raw_material.name,
                    "raw_material_code": stock.raw_material.code,
                    "warehouse": stock.warehouse.name,
                    "department": stock.department.name if stock.department else "",
                    "rack": stock.rack.name if stock.rack else "",
                    "shelf": stock.shelf.name if stock.shelf else "",
                    "quantity": stock.quantity,
                    "reserved_quantity": stock.reserved_quantity,
                    "reorder_level": stock.reorder_level,
                    "maximum_stock_level": stock.maximum_stock_level,
                    "unit_cost": stock.unit_cost,
                    "total_cost": stock.total_cost,
                }
            )

        df = pd.DataFrame(data)

        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        response["Content-Disposition"] = (
            'attachment; filename="raw_material_warehouse_stock.xlsx"'
        )

        df.to_excel(response, index=False)

        return response


class RawMaterialWarehouseStockImportView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):

        file = request.FILES.get("file")

        if not file:
            return Response(
                {
                    "success": False,
                    "message": "Please upload an Excel file.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            df = pd.read_excel(file)

            required_fields = [
                "raw_material_code",
                "warehouse",
                "quantity",
            ]

            missing_fields = [
                field for field in required_fields if field not in df.columns
            ]

            if missing_fields:
                return Response(
                    {
                        "success": False,
                        "message": "Required fields are missing.",
                        "missing_fields": missing_fields,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            created_count = 0
            updated_count = 0
            errors = []

            for index, row in df.iterrows():

                try:
                    raw_material_code = str(row["raw_material_code"]).strip()

                    warehouse_name = str(row["warehouse"]).strip()

                    raw_material = RawMaterial.objects.filter(
                        company=request.user,
                        code=raw_material_code,
                    ).first()

                    if not raw_material:
                        raise ValueError(
                            f"Raw material with code '{raw_material_code}' not found."
                        )

                    warehouse = Warehouse.objects.filter(
                        company=request.user,
                        name=warehouse_name,
                    ).first()

                    if not warehouse:
                        raise ValueError(f"Warehouse '{warehouse_name}' not found.")

                    department = None
                    if pd.notna(row.get("department")):
                        department = WarehouseDepartment.objects.filter(
                            warehouse=warehouse,
                            name=str(row["department"]).strip(),
                        ).first()

                        if not department:
                            raise ValueError(
                                f"Department '{row['department']}' not found."
                            )

                    rack = None
                    if pd.notna(row.get("rack")):
                        rack = Rack.objects.filter(
                            warehouse=warehouse,
                            name=str(row["rack"]).strip(),
                        ).first()

                        if not rack:
                            raise ValueError(f"Rack '{row['rack']}' not found.")

                    shelf = None
                    if pd.notna(row.get("shelf")):
                        if not rack:
                            raise ValueError("Rack is required when shelf is provided.")

                        shelf = Shelf.objects.filter(
                            rack=rack,
                            name=str(row["shelf"]).strip(),
                        ).first()

                        if not shelf:
                            raise ValueError(f"Shelf '{row['shelf']}' not found.")

                    stock, created = RawMaterialWarehouseStock.objects.update_or_create(
                        raw_material=raw_material,
                        warehouse=warehouse,
                        defaults={
                            "department": department,
                            "rack": rack,
                            "shelf": shelf,
                            "quantity": int(row["quantity"]),
                            "reserved_quantity": (
                                int(row["reserved_quantity"])
                                if pd.notna(row.get("reserved_quantity"))
                                else 0
                            ),
                            "reorder_level": (
                                int(row["reorder_level"])
                                if pd.notna(row.get("reorder_level"))
                                else 0
                            ),
                            "maximum_stock_level": (
                                int(row["maximum_stock_level"])
                                if pd.notna(row.get("maximum_stock_level"))
                                else 0
                            ),
                            "unit_cost": (
                                row["unit_cost"]
                                if pd.notna(row.get("unit_cost"))
                                else 0
                            ),
                        },
                    )

                    if created:
                        created_count += 1
                    else:
                        updated_count += 1

                except Exception as e:
                    errors.append(
                        {
                            "row": index + 2,
                            "error": str(e),
                        }
                    )

            return Response(
                {
                    "success": True,
                    "message": "Raw material warehouse stock imported successfully.",
                    "data": {
                        "created": created_count,
                        "updated": updated_count,
                        "errors": errors,
                    },
                },
                status=status.HTTP_201_CREATED,
            )

        except Exception as e:
            return Response(
                {
                    "success": False,
                    "message": "Failed to import raw material warehouse stock.",
                    "error": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
