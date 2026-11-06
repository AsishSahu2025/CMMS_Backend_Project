from django.db import transaction
from django.db.models import Q

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.db import IntegrityError, transaction
from decimal import Decimal, InvalidOperation

from warehouses.models import Rack, Shelf, Warehouse, WarehouseDepartment

from .models import (
    RawMaterial,
    RawMaterialWarehouseStock,
    RawMaterialStockMovement,
    RawMaterialUnit,
)

from .serializers import (
    RawMaterialSerializer,
    # RawMaterialStockInSerializer,
    RawMaterialStockOutSerializer,
    RawMaterialWarehouseStockSerializer,
    RawMaterialStockMovementSerializer,
    RawMaterialUnitSerializer,
    RawMaterialInternalTransferSerializer,
    GoodsReceiptRequestSerializer,
    RawMaterialMovementUnitSerializer, RawMaterialStockMovementDetailSerializer
)
from django.shortcuts import get_object_or_404
import pandas as pd

from django.http import HttpResponse
from rest_framework.parsers import (
    JSONParser,
    FormParser,
    MultiPartParser,
)
from rest_framework.pagination import PageNumberPagination
from suppliers.models import Supplier
from rest_framework import generics
from rest_framework.exceptions import NotFound
from datetime import date
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import F
from decimal import Decimal, ROUND_HALF_UP
import json
from django.db.models import Prefetch, Q
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError
from organizations.models import Engineer


def get_user_company(user):
    if isinstance(user, Engineer):
        return user.company

    return user

class RawMaterialListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get(self, request):
        company = get_user_company(request.user)

        queryset = RawMaterial.objects.filter(
            company=company,
            is_active=True,
        ).prefetch_related(
            "warehouse_stocks",
            "stock_movements",
        )

        search = request.query_params.get("search")
        material_type = request.query_params.get("material_type")
        unit = request.query_params.get("unit")
        is_active = request.query_params.get("is_active")
        material_status = request.query_params.get("status")
        warehouse_id = request.query_params.get("warehouse")

        if search:
            search = search.strip()

            if len(search) > 100:
                return Response(
                    {
                        "success": False,
                        "message": "Search value cannot exceed 100 characters.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(code__icontains=search)
                | Q(material_type__icontains=search)
                | Q(grade__icontains=search)
                | Q(manufacturer__icontains=search)
                | Q(part_number__icontains=search)
                | Q(supplier__icontains=search)
            )

        if is_active is not None:
            if is_active.lower() not in ["true", "false"]:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid is_active value. Use true or false.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            queryset = queryset.filter(
                is_active=(is_active.lower() == "true")
            )

        if material_type:
            queryset = queryset.filter(
                material_type__iexact=material_type
            )

        if unit:
            queryset = queryset.filter(
                unit__iexact=unit
            )

        if warehouse_id:
            if not warehouse_id.isdigit() or int(warehouse_id) <= 0:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid warehouse ID.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            queryset = queryset.filter(
                warehouse_stocks__warehouse_id=int(warehouse_id)
            )

        if material_status:
            if material_status.upper() not in [
                "AVAILABLE",
                "RESERVED",
                "ISSUED",
                "DAMAGED",
            ]:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid status value.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            queryset = queryset.filter(
                units__status=material_status.upper()
            )

        queryset = queryset.distinct()

        serializer = RawMaterialSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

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
        print(request.data)
        serializer = RawMaterialSerializer(
            data=request.data,
            context={"request": request},
        )

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "message": "Raw material creation failed.",
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_material = serializer.save(company=request.user)

        response_serializer = RawMaterialSerializer(
            raw_material,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Raw material created successfully.",
                "data": response_serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


# ==========================================================
#                          RAW MATERIAL DETAIL
# ==========================================================
class RawMaterialDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        return (
            RawMaterial.objects.filter(id=pk, company=request.user, is_active=True)
            .prefetch_related("warehouse_stocks", "stock_movements", "documents")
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

        warehouse_stocks = list(raw_material.warehouse_stocks.all())

        total_stock = sum(stock.quantity for stock in warehouse_stocks)

        reserved_stock = sum(stock.reserved_quantity for stock in warehouse_stocks)

        available_stock = total_stock - reserved_stock

        data = dict(serializer.data)

        data["summary"] = {
            "total_stock": total_stock,
            "warehouse_count": len(warehouse_stocks),
            "available_quantity": available_stock,
            "reserved_quantity": reserved_stock,
        }

        receipts = raw_material.receipts.select_related(
            "warehouse_stock", "warehouse_stock__warehouse"
        ).order_by("-created_at")[:5]

        data["recent_receipts"] = [
            {
                "id": receipt.id,
                "receipt_number": receipt.receipt_number,
                "warehouse_stock_id": receipt.warehouse_stock_id,
                "warehouse_id": (
                    receipt.warehouse_stock.warehouse_id
                    if receipt.warehouse_stock_id
                    else None
                ),
                "supplier": receipt.supplier,
                "po_number": receipt.po_number,
                "invoice_number": receipt.invoice_number,
                "batch_number": receipt.batch_number,
                "quantity_received": receipt.quantity_received,
                "unit_cost": str(receipt.unit_cost),
                "transaction_date": (
                    receipt.transaction_date.isoformat()
                    if receipt.transaction_date
                    else None
                ),
                "remarks": receipt.remarks,
                "created_at": (
                    receipt.created_at.isoformat() if receipt.created_at else None
                ),
            }
            for receipt in receipts
        ]

        return Response(
            {
                "success": True,
                "message": "Raw material retrieved successfully.",
                "data": data,
            },
            status=status.HTTP_200_OK,
        )

    def _update_raw_material(self, request, pk, partial=False):
        raw_material = self.get_object(request, pk)

        if not raw_material:
            return Response(
                {
                    "success": False,
                    "message": "Raw material not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        data = request.data.copy()
        warehouse_stocks = data.pop("warehouse_stocks", None)

        serializer = RawMaterialSerializer(
            raw_material,
            data=data,
            partial=partial,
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

        try:
            with transaction.atomic():
                # Capture the existing photo before updating the material.
                old_photo = raw_material.photo
                old_photo_name = old_photo.name if old_photo else None
                old_photo_storage = old_photo.storage if old_photo else None

                raw_material = serializer.save()

                new_photo_name = raw_material.photo.name if raw_material.photo else None

                if (
                    old_photo_name
                    and new_photo_name
                    and old_photo_name != new_photo_name
                ):
                    transaction.on_commit(
                        lambda storage=old_photo_storage, name=old_photo_name: storage.delete(
                            name
                        )
                    )

                warehouse_stocks = request.data.get("warehouse_stocks", None)

                if isinstance(warehouse_stocks, str):
                    try:
                        warehouse_stocks = json.loads(warehouse_stocks)
                    except json.JSONDecodeError:
                        return Response(
                            {
                                "success": False,
                                "message": "warehouse_stocks must contain valid JSON.",
                            },
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                if warehouse_stocks is not None:
                    if not isinstance(warehouse_stocks, list):
                        return Response(
                            {
                                "success": False,
                                "message": ("warehouse_stocks must be a list."),
                            },
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                    for index, item in enumerate(warehouse_stocks):
                        if not isinstance(item, dict):
                            return Response(
                                {
                                    "success": False,
                                    "message": (
                                        f"warehouse_stocks[{index}] "
                                        "must be an object."
                                    ),
                                },
                                status=status.HTTP_400_BAD_REQUEST,
                            )

                        warehouse_id = item.get("warehouse")

                        if not warehouse_id:
                            return Response(
                                {
                                    "success": False,
                                    "message": (
                                        f"Warehouse is required in "
                                        f"warehouse_stocks[{index}]."
                                    ),
                                },
                                status=status.HTTP_400_BAD_REQUEST,
                            )

                        # Find or create the aggregate stock record.
                        stock, created = (
                            RawMaterialWarehouseStock.objects.get_or_create(
                                raw_material=raw_material,
                                warehouse_id=warehouse_id,
                                defaults={
                                    "department_id": item.get("department"),
                                    "quantity": 0,
                                    "reserved_quantity": 0,
                                    "unit_cost": 0,
                                    "reorder_level": 0,
                                    "maximum_stock_level": 0,
                                },
                            )
                        )

                        # Validate department, rack and shelf.
                        department_id = item.get(
                            "department",
                            stock.department_id,
                        )
                        rack_id = item.get("rack")
                        shelf_id = item.get("shelf")

                        if department_id:
                            department = WarehouseDepartment.objects.filter(
                                pk=department_id,
                                warehouse_id=warehouse_id,
                            ).first()

                            if not department:
                                return Response(
                                    {
                                        "success": False,
                                        "message": (
                                            "Department does not belong "
                                            "to the selected warehouse."
                                        ),
                                    },
                                    status=status.HTTP_400_BAD_REQUEST,
                                )

                        rack = None
                        if rack_id:
                            rack = Rack.objects.filter(
                                pk=rack_id,
                                warehouse_id=warehouse_id,
                            ).first()

                            if not rack:
                                return Response(
                                    {
                                        "success": False,
                                        "message": (
                                            "Rack does not belong to "
                                            "the selected warehouse."
                                        ),
                                    },
                                    status=status.HTTP_400_BAD_REQUEST,
                                )

                        shelf = None
                        if shelf_id:
                            if not rack:
                                return Response(
                                    {
                                        "success": False,
                                        "message": (
                                            "A rack is required when "
                                            "a shelf is selected."
                                        ),
                                    },
                                    status=status.HTTP_400_BAD_REQUEST,
                                )

                            shelf = Shelf.objects.filter(
                                pk=shelf_id,
                                rack_id=rack.id,
                            ).first()

                            if not shelf:
                                return Response(
                                    {
                                        "success": False,
                                        "message": (
                                            "Shelf does not belong "
                                            "to the selected rack."
                                        ),
                                    },
                                    status=status.HTTP_400_BAD_REQUEST,
                                )

                        # Use current values when a field is omitted.
                        old_quantity = stock.quantity
                        target_quantity = item.get("quantity", stock.quantity)
                        target_reserved = item.get(
                            "reserved_quantity",
                            stock.reserved_quantity,
                        )

                        if target_reserved > target_quantity:
                            return Response(
                                {
                                    "success": False,
                                    "message": (
                                        "Reserved quantity cannot exceed "
                                        "total quantity."
                                    ),
                                },
                                status=status.HTTP_400_BAD_REQUEST,
                            )

                        difference = target_quantity - old_quantity

                        # Do not silently remove inventory history.
                        if difference < 0:
                            return Response(
                                {
                                    "success": False,
                                    "message": (
                                        "Quantity reduction is not enabled. "
                                        "Unit records must be reconciled first."
                                    ),
                                },
                                status=status.HTTP_400_BAD_REQUEST,
                            )

                        # Update aggregate stock fields.
                        stock.department_id = department_id

                        # Calculate cost only for newly added units.

                        incoming_unit_cost = Decimal(
                            str(item.get("unit_cost", stock.unit_cost))
                        )

                        added_stock_cost = (
                            Decimal(difference) * incoming_unit_cost
                        ).quantize(
                            Decimal("0.01"),
                            rounding=ROUND_HALF_UP,
                        )

                        stock.total_cost = (
                            Decimal(str(stock.total_cost)) + added_stock_cost
                        ).quantize(
                            Decimal("0.01"),
                            rounding=ROUND_HALF_UP,
                        )

                        # Keep your original field-update logic unchanged.
                        for field in (
                            "quantity",
                            "reserved_quantity",
                            "unit_cost",
                            "reorder_level",
                            "maximum_stock_level",
                        ):
                            if field in item:
                                setattr(stock, field, item[field])

                        stock.save()


                        # Update existing available units only when
                        # location/cost values were explicitly supplied.
                        existing_units = RawMaterialUnit.objects.filter(
                            raw_material=raw_material,
                            warehouse_stock=stock,
                            status=RawMaterialUnit.Status.AVAILABLE,
                        )

                        if any(key in item for key in ("rack", "shelf", "unit_cost")):
                            for unit in existing_units:
                                if "rack" in item:
                                    unit.rack = rack

                                if "shelf" in item:
                                    unit.shelf = shelf

                                if "unit_cost" in item:
                                    unit.unit_cost = item["unit_cost"]

                                unit.save()

                        created_units = []

                        for _ in range(difference):
                            unit = RawMaterialUnit.objects.create(
                                raw_material=raw_material,
                                warehouse_stock=stock,
                                quantity=1,
                                rack=rack,
                                shelf=shelf,
                                unit_cost=stock.unit_cost,
                                status=RawMaterialUnit.Status.AVAILABLE,
                            )
                            created_units.append(unit)

                        
                        # Create a Stock In movement only when new units are added.
                        if created_units:
                            movement_date = timezone.localdate()

                            transaction_number = generate_transaction_number(
                                RawMaterialStockMovement.MovementType.STOCK_IN,
                                movement_date,
                            )

                            incoming_cost = sum(
                                (
                                    Decimal(str(unit.quantity))
                                    * Decimal(str(unit.unit_cost))
                                    for unit in created_units
                                ),
                                Decimal("0.00"),
                            ).quantize(
                                Decimal("0.01"),
                                rounding=ROUND_HALF_UP,
                            )

                            movement = RawMaterialStockMovement.objects.create(
                                transaction_number=transaction_number,
                                company=request.user,
                                raw_material=raw_material,
                                movement_type=RawMaterialStockMovement.MovementType.STOCK_IN,
                                status=RawMaterialStockMovement.Status.COMPLETED,
                                from_warehouse=None,
                                to_warehouse=stock.warehouse,
                                supplier=None,
                                transaction_date=movement_date,
                                quantity=len(created_units),
                                unit_cost=(
                                    incoming_cost / Decimal(len(created_units))
                                ).quantize(
                                    Decimal("0.01"),
                                    rounding=ROUND_HALF_UP,
                                ),
                                remarks="Stock quantity increased through raw material update.",
                            )

                            movement.units.set(created_units)


        except (ValueError, TypeError) as exc:
            return Response(
                {
                    "success": False,
                    "message": "Invalid stock data.",
                    "errors": str(exc),
                },
                status=status.HTTP_400_BAD_REQUEST,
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
    def put(self, request, pk):
        print(request.data)
        return self._update_raw_material(request, pk, partial=False)

    @transaction.atomic
    def patch(self, request, pk):
        print(request.data)
        return self._update_raw_material(request, pk, partial=True)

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

        raw_material.is_active = False
        raw_material.save(update_fields=["is_active", "updated_at"])

        return Response(
            {
                "success": True,
                "message": "Raw material deleted successfully and Trashed",
            },
            status=status.HTTP_200_OK,
        )





# ========================================================
# Raw Material Warehouse Stock Views
# ========================================================


class RawMaterialWarehouseStockListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = RawMaterialWarehouseStock.objects.filter(
            raw_material__company=request.user
        ).select_related(
            "raw_material",
            "warehouse",
            "department",
        )

        raw_material = request.query_params.get("raw_material")
        warehouse = request.query_params.get("warehouse")
        department = request.query_params.get("department")
        search = request.query_params.get("search", "").strip()

        # Search by material name or material code
        if search:
            queryset = queryset.filter(
                Q(raw_material__name__icontains=search)
                | Q(raw_material__code__icontains=search)
                | Q(warehouse__name__icontains=search)
                | Q(department__name__icontains=search)
            )

        # Filter by raw material ID
        if raw_material:
            if not RawMaterial.objects.filter(
                id=raw_material,
                company=request.user,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid raw material.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            queryset = queryset.filter(raw_material_id=raw_material)

        # Filter by warehouse ID
        if warehouse:
            if not Warehouse.objects.filter(
                id=warehouse,
                company=request.user,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid warehouse.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            queryset = queryset.filter(warehouse_id=warehouse)

        # Filter by department ID
        if department:
            queryset = queryset.filter(
                department_id=department,
                warehouse__company=request.user,
            )

            if not queryset.exists():
                return Response(
                    {
                        "success": False,
                        "message": "No stock found for the selected filters.",
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )

        serializer = RawMaterialWarehouseStockSerializer(
            queryset,
            many=True,
        )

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
            warehouse = serializer.validated_data["warehouse"]

            if raw_material.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot add stock for another company's raw material.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if warehouse.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot add stock to another company's warehouse.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if RawMaterialWarehouseStock.objects.filter(
                raw_material=raw_material,
                warehouse=warehouse,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Stock for this raw material already exists in the selected warehouse.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            quantity = serializer.validated_data.get("quantity", 0)
            reserved_quantity = serializer.validated_data.get(
                "reserved_quantity",
                0,
            )
            reorder_level = serializer.validated_data.get(
                "reorder_level",
                0,
            )
            maximum_stock_level = serializer.validated_data.get(
                "maximum_stock_level",
                0,
            )
            unit_cost = serializer.validated_data.get(
                "unit_cost",
                0,
            )

            if quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if reserved_quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if reserved_quantity > quantity:
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be greater than quantity.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if reorder_level < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Reorder level cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if maximum_stock_level < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Maximum stock level cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if maximum_stock_level and reorder_level > maximum_stock_level:
                return Response(
                    {
                        "success": False,
                        "message": "Reorder level cannot be greater than maximum stock level.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if unit_cost < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Unit cost cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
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


# =========================================================
# Raw Material Warehouse Stock Detail Views
# =========================================================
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

        serializer = RawMaterialWarehouseStockSerializer(
            stock,
            data=request.data,
        )

        if serializer.is_valid():

            raw_material = serializer.validated_data.get(
                "raw_material",
                stock.raw_material,
            )

            warehouse = serializer.validated_data.get(
                "warehouse",
                stock.warehouse,
            )

            department = serializer.validated_data.get(
                "department",
                stock.department,
            )

            rack = serializer.validated_data.get(
                "rack",
                stock.rack,
            )

            shelf = serializer.validated_data.get(
                "shelf",
                stock.shelf,
            )

            quantity = serializer.validated_data.get(
                "quantity",
                stock.quantity,
            )

            reserved_quantity = serializer.validated_data.get(
                "reserved_quantity",
                stock.reserved_quantity,
            )

            reorder_level = serializer.validated_data.get(
                "reorder_level",
                stock.reorder_level,
            )

            maximum_stock_level = serializer.validated_data.get(
                "maximum_stock_level",
                stock.maximum_stock_level,
            )

            unit_cost = serializer.validated_data.get(
                "unit_cost",
                stock.unit_cost,
            )

            if raw_material.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot update stock for another company's raw material.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if warehouse.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot use another company's warehouse.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            duplicate_stock = RawMaterialWarehouseStock.objects.filter(
                raw_material=raw_material,
                warehouse=warehouse,
            ).exclude(id=stock.id)

            if duplicate_stock.exists():
                return Response(
                    {
                        "success": False,
                        "message": "Stock for this raw material already exists in the selected warehouse.",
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

            if quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if reserved_quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if reserved_quantity > quantity:
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be greater than quantity.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if reorder_level < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Reorder level cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if maximum_stock_level < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Maximum stock level cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if maximum_stock_level and reorder_level > maximum_stock_level:
                return Response(
                    {
                        "success": False,
                        "message": "Reorder level cannot be greater than maximum stock level.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if unit_cost < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Unit cost cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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
            stock,
            data=request.data,
            partial=True,
        )

        if serializer.is_valid():

            raw_material = serializer.validated_data.get(
                "raw_material",
                stock.raw_material,
            )

            warehouse = serializer.validated_data.get(
                "warehouse",
                stock.warehouse,
            )

            department = serializer.validated_data.get(
                "department",
                stock.department,
            )

            rack = serializer.validated_data.get(
                "rack",
                stock.rack,
            )

            shelf = serializer.validated_data.get(
                "shelf",
                stock.shelf,
            )

            quantity = serializer.validated_data.get(
                "quantity",
                stock.quantity,
            )

            reserved_quantity = serializer.validated_data.get(
                "reserved_quantity",
                stock.reserved_quantity,
            )

            reorder_level = serializer.validated_data.get(
                "reorder_level",
                stock.reorder_level,
            )

            maximum_stock_level = serializer.validated_data.get(
                "maximum_stock_level",
                stock.maximum_stock_level,
            )

            unit_cost = serializer.validated_data.get(
                "unit_cost",
                stock.unit_cost,
            )

            if raw_material.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot update stock for another company's raw material.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if warehouse.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot use another company's warehouse.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            duplicate_stock = RawMaterialWarehouseStock.objects.filter(
                raw_material=raw_material,
                warehouse=warehouse,
            ).exclude(id=stock.id)

            if duplicate_stock.exists():
                return Response(
                    {
                        "success": False,
                        "message": "Stock for this raw material already exists in the selected warehouse.",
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

            if quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if reserved_quantity < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if reserved_quantity > quantity:
                return Response(
                    {
                        "success": False,
                        "message": "Reserved quantity cannot be greater than quantity.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if reorder_level < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Reorder level cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if maximum_stock_level < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Maximum stock level cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if maximum_stock_level and reorder_level > maximum_stock_level:
                return Response(
                    {
                        "success": False,
                        "message": "Reorder level cannot be greater than maximum stock level.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if unit_cost < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Unit cost cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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


# ================================================
# Raw Material Stock Movement Views
# ================================================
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
            if not RawMaterial.objects.filter(
                id=raw_material, company=request.user
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid raw material.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            queryset = queryset.filter(raw_material_id=raw_material)

        if movement_type:
            valid_movement_types = [
                choice[0] for choice in RawMaterialStockMovement.MovementType.choices
            ]

            if movement_type not in valid_movement_types:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid movement type.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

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
            movement_type = serializer.validated_data.get("movement_type")
            from_warehouse = serializer.validated_data.get("from_warehouse")
            to_warehouse = serializer.validated_data.get("to_warehouse")
            quantity = serializer.validated_data.get("quantity")
            remarks = serializer.validated_data.get("remarks")

            if raw_material.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot create movement for another company's raw material.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if from_warehouse and from_warehouse.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot use another company's source warehouse.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if to_warehouse and to_warehouse.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot use another company's destination warehouse.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            valid_movement_types = [
                choice[0] for choice in RawMaterialStockMovement.MovementType.choices
            ]

            if movement_type not in valid_movement_types:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid movement type.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if quantity is None:
                return Response(
                    {
                        "success": False,
                        "message": "Quantity is required.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if quantity <= 0:
                return Response(
                    {
                        "success": False,
                        "message": "Quantity must be greater than zero.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if movement_type == "STOCK_IN":
                if not to_warehouse:
                    return Response(
                        {
                            "success": False,
                            "message": "Destination warehouse is required for stock in.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if from_warehouse:
                    return Response(
                        {
                            "success": False,
                            "message": "Source warehouse is not allowed for stock in.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            elif movement_type == "STOCK_OUT":
                if not from_warehouse:
                    return Response(
                        {
                            "success": False,
                            "message": "Source warehouse is required for stock out.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if to_warehouse:
                    return Response(
                        {
                            "success": False,
                            "message": "Destination warehouse is not allowed for stock out.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                stock = RawMaterialWarehouseStock.objects.filter(
                    raw_material=raw_material,
                    warehouse=from_warehouse,
                ).first()

                if not stock:
                    return Response(
                        {
                            "success": False,
                            "message": "No stock found for this raw material in the source warehouse.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                available_quantity = stock.quantity - stock.reserved_quantity

                if quantity > available_quantity:
                    return Response(
                        {
                            "success": False,
                            "message": "Stock out quantity cannot be greater than available quantity.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            elif movement_type == "TRANSFER":
                if not from_warehouse or not to_warehouse:
                    return Response(
                        {
                            "success": False,
                            "message": "Source and destination warehouses are required for transfer.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                if from_warehouse == to_warehouse:
                    return Response(
                        {
                            "success": False,
                            "message": "Source and destination warehouses cannot be the same.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                stock = RawMaterialWarehouseStock.objects.filter(
                    raw_material=raw_material,
                    warehouse=from_warehouse,
                ).first()

                if not stock:
                    return Response(
                        {
                            "success": False,
                            "message": "No stock found for this raw material in the source warehouse.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                available_quantity = stock.quantity - stock.reserved_quantity

                if quantity > available_quantity:
                    return Response(
                        {
                            "success": False,
                            "message": "Transfer quantity cannot be greater than available quantity.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            if remarks is not None and not str(remarks).strip():
                return Response(
                    {
                        "success": False,
                        "message": "Remarks cannot be blank.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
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


# ========================================================
# Raw Material Stock Movement Detail Views
# ========================================================

class RawMaterialMovementListView(generics.ListAPIView):
    serializer_class = RawMaterialStockMovementSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Your project treats request.user as the company.
        company = self.request.user

        # The URL uses <int:pk>, so retrieve the material ID from pk.
        raw_material = get_object_or_404(
            RawMaterial,
            pk=self.kwargs["pk"],
            company=company,
        )

        # Return only movements belonging to this material and company.
        return (
            RawMaterialStockMovement.objects.filter(
                raw_material=raw_material,
                company=company,
            )
            .select_related(
                "raw_material",
                "supplier",
                "from_warehouse",
                "to_warehouse",
                "document",
            )
            .order_by("-created_at")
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

        if movement.raw_material.company != request.user:
            return Response(
                {
                    "success": False,
                    "message": "You cannot delete another company's raw material movement.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        if movement.from_warehouse:
            if movement.from_warehouse.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "Source warehouse does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

        if movement.to_warehouse:
            if movement.to_warehouse.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "Destination warehouse does not belong to your company.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

        valid_movement_types = [
            choice[0] for choice in RawMaterialStockMovement.MovementType.choices
        ]

        if movement.movement_type not in valid_movement_types:
            return Response(
                {
                    "success": False,
                    "message": "Invalid movement type.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if movement.quantity is None or movement.quantity <= 0:
            return Response(
                {
                    "success": False,
                    "message": "Movement quantity must be greater than zero.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        movement.delete()

        return Response(
            {
                "success": True,
                "message": "Raw material stock movement deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )





def get_raw_material_movement_units(request, movement_type):
    queryset = (
        RawMaterialStockMovement.objects.filter(
            company=request.user,
            movement_type=movement_type,
        )
        .select_related(
            "raw_material",
            "from_warehouse",
            "to_warehouse",
            "supplier",
        )
        .prefetch_related(
            Prefetch(
                "units",
                queryset=RawMaterialUnit.objects.select_related(
                    "raw_material",
                    "warehouse_stock__warehouse",
                    "warehouse_stock__department",
                    "rack",
                    "shelf",
                ),
            )
        )
    )

    # Optional month/year filters
    month = request.query_params.get("month")
    year = request.query_params.get("year")

    if month is not None:
        try:
            month = int(month)
            if not 1 <= month <= 12:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "Month must be between 1 and 12."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        queryset = queryset.filter(transaction_date__month=month)

    if year is not None:
        try:
            year = int(year)
            if not 1 <= year <= 9999:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "Please provide a valid year."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        queryset = queryset.filter(transaction_date__year=year)

    search = request.query_params.get("search")

    if search is not None:
        search = search.strip()

        if not search:
            return Response(
                {"success": False, "message": "Search cannot be blank."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(search) > 100:
            return Response(
                {
                    "success": False,
                    "message": "Search cannot exceed 100 characters.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        queryset = queryset.filter(
            Q(raw_material__name__icontains=search)
            | Q(raw_material__code__icontains=search)
            | Q(transaction_number__icontains=search)
        )

    data = []

    for movement in queryset:
        supplier_name = movement.supplier.name if movement.supplier_id else None

        from_name = (
            movement.from_warehouse.name
            if movement.from_warehouse_id
            else supplier_name
        )
        to_name = (
            movement.to_warehouse.name if movement.to_warehouse_id else supplier_name
        )

        units = RawMaterialMovementUnitSerializer(
            movement.units.all(),
            many=True,
        ).data

        for unit_data in units:
            data.append(
                {
                    **unit_data,
                    "movement_id": movement.id,
                    "transaction_number": movement.transaction_number,
                    "movement_type": movement.movement_type,
                    "movement_status": movement.status,
                    "from_warehouse": movement.from_warehouse_id,
                    "from_location": from_name,
                    "to_warehouse": movement.to_warehouse_id,
                    "to_location": to_name,
                    "supplier": movement.supplier_id,
                    "supplier_name": supplier_name,
                    "movement_quantity": movement.quantity,
                    "movement_unit_cost": movement.unit_cost,
                    "po_number": movement.po_number,
                    "invoice_number": movement.invoice_number,
                    "batch_number": movement.batch_number,
                    "transaction_date": movement.transaction_date,
                    "remarks": movement.remarks,
                    "created_at": movement.created_at,
                }
            )

    return Response(
        {
            "success": True,
            "message": "Raw material movement units retrieved successfully.",
            "data": data,
            "count": len(data),
        },
        status=status.HTTP_200_OK,
    )


# ========================================================
# Raw Material Stock In and Stock Out Views
# ========================================================
class RawMaterialStockInListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return get_raw_material_movement_units(
            request,
            RawMaterialStockMovement.MovementType.STOCK_IN,
        )

    # def get(self, request):
    #     queryset = RawMaterialStockMovement.objects.filter(
    #         company=request.user,
    #         movement_type=RawMaterialStockMovement.MovementType.STOCK_IN,
    #     ).select_related(
    #         "raw_material",
    #         "to_warehouse",
    #     )

    #     search = request.query_params.get("search")

    #     if search:
    #         search = search.strip()

    #         if len(search) > 100:
    #             return Response(
    #                 {
    #                     "success": False,
    #                     "message": "Search cannot exceed 100 characters.",
    #                 },
    #                 status=status.HTTP_400_BAD_REQUEST,
    #             )

    #         if not search:
    #             return Response(
    #                 {
    #                     "success": False,
    #                     "message": "Search cannot be blank.",
    #                 },
    #                 status=status.HTTP_400_BAD_REQUEST,
    #             )

    #         queryset = queryset.filter(
    #             Q(raw_material__name__icontains=search)
    #             | Q(raw_material__code__icontains=search)
    #         )

    #     serializer = RawMaterialStockInSerializer(queryset, many=True)

    #     return Response(
    #         {
    #             "success": True,
    #             "message": "Raw material stock in movements retrieved successfully.",
    #             "data": serializer.data,
    #         },
    #         status=status.HTTP_200_OK,
    #     )

    def post(self, request):
        serializer = RawMaterialStockInSerializer(data=request.data)

        if serializer.is_valid():
            raw_material = serializer.validated_data["raw_material"]
            to_warehouse = serializer.validated_data["to_warehouse"]
            quantity = serializer.validated_data.get("quantity")
            remarks = serializer.validated_data.get("remarks")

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

            if not quantity:
                return Response(
                    {
                        "success": False,
                        "message": "Quantity is required.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if quantity <= 0:
                return Response(
                    {
                        "success": False,
                        "message": "Stock in quantity must be greater than zero.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if remarks is not None and not str(remarks).strip():
                return Response(
                    {
                        "success": False,
                        "message": "Remarks cannot be blank.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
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


# =========================================================
# Raw Material Stock Out / Movement Views
# =========================================================
class RawMaterialStockOutListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return get_raw_material_movement_units(
            request,
            RawMaterialStockMovement.MovementType.STOCK_OUT,
        )

    def post(self, request):
        serializer = RawMaterialStockOutSerializer(data=request.data)

        if serializer.is_valid():
            raw_material = serializer.validated_data["raw_material"]
            from_warehouse = serializer.validated_data["from_warehouse"]
            quantity = serializer.validated_data.get("quantity")
            remarks = serializer.validated_data.get("remarks")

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

            if not quantity:
                return Response(
                    {
                        "success": False,
                        "message": "Quantity is required.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if quantity <= 0:
                return Response(
                    {
                        "success": False,
                        "message": "Stock out quantity must be greater than zero.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            stock = RawMaterialWarehouseStock.objects.filter(
                raw_material=raw_material,
                warehouse=from_warehouse,
            ).first()

            if not stock:
                return Response(
                    {
                        "success": False,
                        "message": "No stock found for this raw material in the selected warehouse.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            available_quantity = stock.quantity - stock.reserved_quantity

            if quantity > available_quantity:
                return Response(
                    {
                        "success": False,
                        "message": "Stock out quantity cannot be greater than available quantity.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if remarks is not None and not str(remarks).strip():
                return Response(
                    {
                        "success": False,
                        "message": "Remarks cannot be blank.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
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


# =========================================================
# Raw Material Warehouse Stock Export and Import Views
# =========================================================

class RawMaterialWarehouseStockExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        raw_material = request.query_params.get("raw_material")
        warehouse = request.query_params.get("warehouse")

        # Require a specific raw material/component.
        if not raw_material:
            return Response(
                {
                    "success": False,
                    "message": "Raw material ID is required for export.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validate the selected raw material belongs to this company.
        material = RawMaterial.objects.filter(
            id=raw_material,
            company=request.user,
        ).first()

        if not material:
            return Response(
                {
                    "success": False,
                    "message": "Invalid raw material.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        stocks = RawMaterialWarehouseStock.objects.filter(
            raw_material=material,
            raw_material__company=request.user,
        ).select_related(
            "raw_material",
            "warehouse",
            "department",
        )

        # Optionally narrow the export to one warehouse.
        if warehouse:
            if not Warehouse.objects.filter(
                id=warehouse,
                company=request.user,
            ).exists():
                return Response(
                    {
                        "success": False,
                        "message": "Invalid warehouse.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            stocks = stocks.filter(warehouse_id=warehouse)

        data = []

        for stock in stocks:
            if stock.reserved_quantity > stock.quantity:
                return Response(
                    {
                        "success": False,
                        "message": (
                            "Reserved quantity cannot be greater " "than quantity."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if (
                stock.maximum_stock_level
                and stock.reorder_level > stock.maximum_stock_level
            ):
                return Response(
                    {
                        "success": False,
                        "message": (
                            "Reorder level cannot be greater than "
                            "maximum stock level."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if stock.unit_cost < 0:
                return Response(
                    {
                        "success": False,
                        "message": "Unit cost cannot be negative.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            data.append(
                {
                    "raw_material": stock.raw_material.name,
                    "raw_material_code": stock.raw_material.code,
                    "warehouse": stock.warehouse.name,
                    "department": (stock.department.name if stock.department else ""),
                    "quantity": stock.quantity,
                    "reserved_quantity": stock.reserved_quantity,
                    "available_quantity": stock.available_quantity,
                    "reorder_level": stock.reorder_level,
                    "maximum_stock_level": stock.maximum_stock_level,
                    "unit_cost": float(stock.unit_cost),
                    "total_cost": float(stock.total_cost),
                }
            )

        if not data:
            return Response(
                {
                    "success": False,
                    "message": ("No warehouse stock found for this " "raw material."),
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        df = pd.DataFrame(data)

        response = HttpResponse(
            content_type=(
                "application/vnd.openxmlformats-officedocument." "spreadsheetml.sheet"
            )
        )

        response["Content-Disposition"] = (
            f'attachment; filename="{material.code}_warehouse_stock.xlsx"'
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
                    # Raw material code validation
                    if (
                        pd.isna(row["raw_material_code"])
                        or not str(row["raw_material_code"]).strip()
                    ):
                        raise ValueError("Raw material code is required.")

                    raw_material_code = str(row["raw_material_code"]).strip()

                    # Warehouse validation
                    if pd.isna(row["warehouse"]) or not str(row["warehouse"]).strip():
                        raise ValueError("Warehouse is required.")

                    warehouse_name = str(row["warehouse"]).strip()

                    # Quantity validation
                    if pd.isna(row["quantity"]):
                        raise ValueError("Quantity is required.")

                    try:
                        quantity = int(row["quantity"])
                    except (ValueError, TypeError):
                        raise ValueError("Quantity must be a valid number.")

                    if quantity < 0:
                        raise ValueError("Quantity cannot be negative.")

                    # Reserved quantity validation
                    reserved_quantity = 0

                    if pd.notna(row.get("reserved_quantity")):
                        try:
                            reserved_quantity = int(row["reserved_quantity"])
                        except (ValueError, TypeError):
                            raise ValueError(
                                "Reserved quantity must be a valid number."
                            )

                    if reserved_quantity < 0:
                        raise ValueError("Reserved quantity cannot be negative.")

                    if reserved_quantity > quantity:
                        raise ValueError(
                            "Reserved quantity cannot be greater than quantity."
                        )

                    # Reorder level validation
                    reorder_level = 0

                    if pd.notna(row.get("reorder_level")):
                        try:
                            reorder_level = int(row["reorder_level"])
                        except (ValueError, TypeError):
                            raise ValueError("Reorder level must be a valid number.")

                    if reorder_level < 0:
                        raise ValueError("Reorder level cannot be negative.")

                    # Maximum stock level validation
                    maximum_stock_level = 0

                    if pd.notna(row.get("maximum_stock_level")):
                        try:
                            maximum_stock_level = int(row["maximum_stock_level"])
                        except (ValueError, TypeError):
                            raise ValueError(
                                "Maximum stock level must be a valid number."
                            )

                    if maximum_stock_level < 0:
                        raise ValueError("Maximum stock level cannot be negative.")

                    if maximum_stock_level and reorder_level > maximum_stock_level:
                        raise ValueError(
                            "Reorder level cannot be greater than maximum stock level."
                        )

                    # Unit cost validation
                    unit_cost = 0

                    if pd.notna(row.get("unit_cost")):
                        try:
                            unit_cost = float(row["unit_cost"])
                        except (ValueError, TypeError):
                            raise ValueError("Unit cost must be a valid number.")

                    if unit_cost < 0:
                        raise ValueError("Unit cost cannot be negative.")

                    # Raw material validation
                    raw_material = RawMaterial.objects.filter(
                        company=request.user,
                        code=raw_material_code,
                    ).first()

                    if not raw_material:
                        raise ValueError(
                            f"Raw material with code '{raw_material_code}' not found."
                        )

                    # Warehouse validation
                    warehouse = Warehouse.objects.filter(
                        company=request.user,
                        name=warehouse_name,
                    ).first()

                    if not warehouse:
                        raise ValueError(f"Warehouse '{warehouse_name}' not found.")

                    # Department validation
                    department = None

                    if pd.notna(row.get("department")):
                        department_name = str(row["department"]).strip()

                        if not department_name:
                            raise ValueError("Department cannot be blank.")

                        department = WarehouseDepartment.objects.filter(
                            warehouse=warehouse,
                            name=department_name,
                        ).first()

                        if not department:
                            raise ValueError(
                                f"Department '{row['department']}' not found."
                            )

                    # Rack validation
                    rack = None

                    if pd.notna(row.get("rack")):
                        rack_name = str(row["rack"]).strip()

                        if not rack_name:
                            raise ValueError("Rack cannot be blank.")

                        rack = Rack.objects.filter(
                            warehouse=warehouse,
                            name=rack_name,
                        ).first()

                        if not rack:
                            raise ValueError(f"Rack '{row['rack']}' not found.")

                        if department and rack.department != department:
                            raise ValueError(
                                f"Rack '{row['rack']}' does not belong to the selected department."
                            )

                    # Shelf validation
                    shelf = None

                    if pd.notna(row.get("shelf")):
                        shelf_name = str(row["shelf"]).strip()

                        if not shelf_name:
                            raise ValueError("Shelf cannot be blank.")

                        if not rack:
                            raise ValueError("Rack is required when shelf is provided.")

                        shelf = Shelf.objects.filter(
                            rack=rack,
                            name=shelf_name,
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
                            "quantity": quantity,
                            "reserved_quantity": reserved_quantity,
                            "reorder_level": reorder_level,
                            "maximum_stock_level": maximum_stock_level,
                            "unit_cost": unit_cost,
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


class RawMaterialRestoreView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        raw_material = RawMaterial.objects.filter(id=pk, company=request.user).first()

        if not raw_material:
            return Response(
                {"success": False, "message": "Raw material not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if raw_material.is_active:
            return Response(
                {"success": False, "message": "Raw material is already restored."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_material.is_active = True
        raw_material.save(update_fields=["is_active", "updated_at"])

        return Response(
            {"success": True, "message": "Raw material restored successfully."},
            status=status.HTTP_200_OK,
        )


class RawMaterialUnitPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100


class RawMaterialUnitListView(APIView):
    permission_classes = [IsAuthenticated]
    pagination_class = RawMaterialUnitPagination

    def get(self, request):
        company = get_user_company(request.user)

        raw_material = request.query_params.get("raw_material")
        warehouse = request.query_params.get("warehouse")

        if not raw_material:
            return Response(
                {
                    "success": False,
                    "message": "Raw material ID is required.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not raw_material.isdigit() or int(raw_material) <= 0:
            return Response(
                {
                    "success": False,
                    "message": "Invalid raw material ID.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not RawMaterial.objects.filter(
            id=raw_material,
            company=company,
        ).exists():
            return Response(
                {
                    "success": False,
                    "message": "Invalid raw material.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        queryset = (
            RawMaterialUnit.objects.filter(
                raw_material_id=raw_material,
                raw_material__company=company,
            )
            .select_related(
                "raw_material",
                "warehouse_stock",
                "warehouse_stock__warehouse",
                "warehouse_stock__department",
                "rack",
                "shelf",
                "receipt",
            )
            .order_by("-created_at")
        )

        if warehouse:
            if not warehouse.isdigit() or int(warehouse) <= 0:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid warehouse ID.",
                        "data": None,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            queryset = queryset.filter(
                warehouse_stock__warehouse_id=int(warehouse)
            )

        serializer = RawMaterialUnitSerializer(
            queryset,
            many=True,
        )

        return Response(
            {
                "success": True,
                "message": "Raw material units retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )




def generate_transaction_number(movement_type, transaction_date=None):
    prefix_map = {
        "STOCK_IN": "INW",
        "STOCK_OUT": "ISS",
        "TRANSFER": "TRF",
        "ADJUSTMENT": "ADJ",
    }

    prefix = prefix_map.get(movement_type)

    if not prefix:
        raise ValueError("Invalid movement type.")

    year = transaction_date.year if transaction_date else timezone.localdate().year

    # Find the largest existing sequence for this prefix and year.
    existing_numbers = RawMaterialStockMovement.objects.filter(
        transaction_number__startswith=f"{prefix}-{year}-"
    ).values_list("transaction_number", flat=True)

    max_sequence = 0

    for number in existing_numbers:
        try:
            sequence = int(number.rsplit("-", 1)[1])
            max_sequence = max(max_sequence, sequence)
        except (ValueError, IndexError):
            continue

    return f"{prefix}-{year}-{max_sequence + 1:05d}"


@transaction.atomic
def create_goods_receipt(*,company_id,warehouse,raw_material,data):
    """
    Create a Goods Receipt using RawMaterialStockMovement only.
    Update aggregate stock and create/link individual units atomically.
    """

    quantity = data["quantity"]
    unit_cost = data.get("unit_cost", Decimal("0.00"))
    department_id = data.get("department_id")
    rack_id = data.get("rack_id")
    shelf_id = data.get("shelf_id")

    # Lock the material row to serialize unit-code generation.
    raw_material = RawMaterial.objects.select_for_update().get(
        pk=raw_material.pk,
        company_id=company_id,
        is_active=True,
    )

    # Recheck the supplier within the authenticated user's company.
    supplier = Supplier.objects.filter(
        pk=data["supplier_id"],
        company_id=company_id,
    ).first()

    if supplier is None:
        raise ValidationError(
            {
                "supplier_id": "Supplier does not exist or does not belong to your company."
            }
        )

    # Validate the storage hierarchy against the selected warehouse.
    if department_id is not None:
        if not WarehouseDepartment.objects.filter(
            pk=department_id,
            warehouse_id=warehouse.pk,
        ).exists():
            raise ValidationError(
                {
                    "department_id": "Department does not belong to the selected warehouse."
                }
            )

    if rack_id is not None:
        if not Rack.objects.filter(
            pk=rack_id,
            warehouse_id=warehouse.pk,
        ).exists():
            raise ValidationError(
                {"rack_id": "Rack does not belong to the selected warehouse."}
            )

    if shelf_id is not None:
        if rack_id is None:
            raise ValidationError(
                {"shelf_id": "Select a rack before selecting a shelf."}
            )

        if not Shelf.objects.filter(
            pk=shelf_id,
            rack_id=rack_id,
        ).exists():
            raise ValidationError(
                {"shelf_id": "Shelf does not belong to the selected rack."}
            )

    # One aggregate record per material and warehouse.
    stock, _ = RawMaterialWarehouseStock.objects.get_or_create(
        raw_material=raw_material,
        warehouse=warehouse,
        defaults={
            "department_id": department_id,
            "quantity": 0,
            "reserved_quantity": 0,
            "unit_cost": Decimal("0.00"),
        },
    )

    stock = RawMaterialWarehouseStock.objects.select_for_update().get(pk=stock.pk)

    # The aggregate model supports only one department per material/warehouse.
    # Avoid silently moving existing aggregate stock to another department.
    if (
        department_id is not None
        and stock.department_id is not None
        and stock.department_id != department_id
    ):
        raise ValidationError(
            {
                "department_id": (
                    "This material already has an aggregate stock record "
                    "for a different department in this warehouse."
                )
            }
        )

    old_quantity = stock.quantity
    old_total_cost = stock.total_cost

    # Calculate the cost of only the newly received material.
    incoming_cost = (
        Decimal(quantity) * Decimal(str(unit_cost))
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )

    # Add the current transaction to the existing stock.
    new_quantity = old_quantity + quantity
    new_total_cost = (
        Decimal(str(old_total_cost)) + incoming_cost
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )

    stock.quantity = new_quantity
    stock.total_cost = new_total_cost

    # Do not recalculate or overwrite the existing aggregate unit_cost.
    stock.save()


    if new_quantity > 0:
        stock.unit_cost = (new_total_cost / Decimal(new_quantity)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    stock.save()

    # Generate the transaction number BEFORE creating the movement.
    transaction_number = generate_transaction_number(
        movement_type="STOCK_IN",
        transaction_date=data["transaction_date"],
    )

    # Create the transaction record using the existing movement model.
    movement = RawMaterialStockMovement.objects.create(
        company_id=company_id,
        transaction_number=transaction_number,
        raw_material=raw_material,
        movement_type=RawMaterialStockMovement.MovementType.STOCK_IN,
        status=RawMaterialStockMovement.Status.COMPLETED,
        supplier=supplier,
        to_warehouse=warehouse,
        from_warehouse=None,
        po_number=data.get("po_number") or None,
        invoice_number=data.get("invoice_number") or None,
        batch_number=data.get("batch_number") or None,
        transaction_date=data["transaction_date"],
        quantity=quantity,
        unit_cost=unit_cost,
        remarks=data.get("remarks"),
    )

    # Create individual unit records.
    created_units = []

    for _ in range(quantity):
        unit = RawMaterialUnit(
            raw_material=raw_material,
            warehouse_stock=stock,
            quantity=Decimal("1.000"),
            quantity_unit=data.get("unit") or raw_material.unit,
            rack_id=rack_id,
            shelf_id=shelf_id,
            unit_cost=unit_cost,
        )
        unit.save()
        created_units.append(unit)

    # Link all received units to the movement.
    movement.units.add(*created_units)

    return movement, stock, created_units


class GoodsReceiptCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # 1. Read IDs from query parameters.
        warehouse_id = request.query_params.get("warehouse_id")
        raw_material_id = request.query_params.get("raw_material_id")

        if not warehouse_id:
            raise ValidationError({"warehouse_id": "This query parameter is required."})

        if not raw_material_id:
            raise ValidationError(
                {"raw_material_id": "This query parameter is required."}
            )

        try:
            warehouse_id = int(warehouse_id)
            raw_material_id = int(raw_material_id)
        except (TypeError, ValueError):
            raise ValidationError(
                {"detail": "Warehouse and raw material IDs must be integers."}
            )

        if warehouse_id <= 0 or raw_material_id <= 0:
            raise ValidationError({"detail": "IDs must be positive integers."})

        # 2. Validate the payload.
        serializer = GoodsReceiptRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # 3. Resolve the authenticated user's company.
        company_id = getattr(request.user, "id", None)

        if not company_id:
            raise ValidationError(
                {"company": "The authenticated user has no associated company."}
            )

        # 4. Validate warehouse ownership.
        warehouse = Warehouse.objects.filter(
            pk=warehouse_id,
            company_id=company_id,
        ).first()

        if warehouse is None:
            raise ValidationError(
                {
                    "warehouse_id": (
                        "Warehouse does not exist or does not belong to your company."
                    )
                }
            )

        # 5. Validate material ownership and active status.
        raw_material = RawMaterial.objects.filter(
            pk=raw_material_id,
            company_id=company_id,
            is_active=True,
        ).first()

        if raw_material is None:
            raise ValidationError(
                {
                    "raw_material_id": (
                        "Raw material does not exist, is inactive, "
                        "or does not belong to your company."
                    )
                }
            )


        # 7. Validate department belongs to the selected warehouse.
        department_id = data.get("department_id")

        if department_id is not None:
            department = WarehouseDepartment.objects.filter(
                pk=department_id,
                warehouse_id=warehouse_id,
            ).first()

            if department is None:
                raise ValidationError(
                    {
                        "department_id": (
                            "Department does not belong to the selected warehouse."
                        )
                    }
                )

        # 8. Validate rack and shelf relationships.
        rack_id = data.get("rack_id")
        shelf_id = data.get("shelf_id")

        rack = None

        if rack_id is not None:
            rack = Rack.objects.filter(
                pk=rack_id,
                warehouse_id=warehouse_id,
            ).first()

            if rack is None:
                raise ValidationError(
                    {"rack_id": ("Rack does not belong to the selected warehouse.")}
                )

        if shelf_id is not None:
            if rack is None:
                raise ValidationError(
                    {"shelf_id": "Select a rack before selecting a shelf."}
                )

            shelf = Shelf.objects.filter(
                pk=shelf_id,
                rack_id=rack_id,
            ).first()

            if shelf is None:
                raise ValidationError(
                    {"shelf_id": "Shelf does not belong to the selected rack."}
                )

        # `company_id`, `warehouse`, `raw_material`, and `data`
        # must already be resolved and validated above this point.

        movement, stock, created_units = create_goods_receipt(
            company_id=company_id,
            warehouse=warehouse,
            raw_material=raw_material,
            data=data,
        )

        return Response(
            {
                "success": True,
                "message": "Goods Receipt created successfully.",
                "transaction": {
                    "id": movement.pk,
                    "transaction_number": movement.transaction_number,
                    "movement_type": movement.movement_type,
                    "status": movement.status,
                    "transaction_date": movement.transaction_date,
                    "quantity": movement.quantity,
                    "unit_cost": str(movement.unit_cost),
                    "supplier_id": movement.supplier_id,
                    "warehouse_id": movement.to_warehouse_id,
                    "raw_material_id": movement.raw_material_id,
                    "po_number": movement.po_number,
                    "invoice_number": movement.invoice_number,
                    "batch_number": movement.batch_number,
                },
                "stock": {
                    "warehouse_stock_id": stock.pk,
                    "quantity": stock.quantity,
                    "reserved_quantity": stock.reserved_quantity,
                    "available_quantity": stock.available_quantity,
                    "unit_cost": str(stock.unit_cost),
                    "total_cost": str(stock.total_cost),
                },
                "units_created": len(created_units),
            },
            status=status.HTTP_201_CREATED,
        )







class RawMaterialStockMovementDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, transaction_id):
        movement = get_object_or_404(
            RawMaterialStockMovement.objects.filter(
                company=request.user
            ).select_related(
                "raw_material",
                "supplier",
                "from_warehouse",
                "to_warehouse",
            ),
            pk=transaction_id,
        )

        serializer = RawMaterialStockMovementDetailSerializer(movement)

        return Response(
            {
                "success": True,
                "message": "Transaction details retrieved successfully.",
                "data": serializer.data,
            }
        )





# class RawMaterialInternalTransferView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request):
#         serializer = RawMaterialInternalTransferSerializer(
#             data=request.data
#         )
#         serializer.is_valid(raise_exception=True)
#         data = serializer.validated_data

#         company = request.user
#         transaction_date = (
#             data.get("transaction_date") or timezone.localdate()
#         )

#         try:
#             with transaction.atomic():

#                 # 1. Validate material and warehouses.
#                 material = RawMaterial.objects.get(
#                     id=data["raw_material"],
#                     company=company,
#                 )

#                 source_warehouse = Warehouse.objects.get(
#                     id=data["from_warehouse"],
#                     company=company,
#                 )

#                 destination_warehouse = Warehouse.objects.get(
#                     id=data["to_warehouse"],
#                     company=company,
#                 )

#                 if source_warehouse.id == destination_warehouse.id:
#                     raise ValidationError({
#                         "to_warehouse": (
#                             "Source and destination warehouses "
#                             "must be different."
#                         )
#                     })

#                 # 2. Find source aggregate stock.
#                 source_stock_qs = (
#                     RawMaterialWarehouseStock.objects
#                     .select_for_update()
#                     .filter(
#                         raw_material=material,
#                         warehouse=source_warehouse,
#                     )
#                 )

#                 if "from_department" in data:
#                     source_stock_qs = source_stock_qs.filter(
#                         department_id=data["from_department"]
#                     )

#                 source_stock = source_stock_qs.first()

#                 if source_stock is None:
#                     raise ValidationError({
#                         "from_warehouse": (
#                             "No source stock record was found for "
#                             "this material and warehouse."
#                         )
#                     })

#                 # 3. Select available units.
#                 # Quantity mode: FIFO.
#                 # Unit-ID mode: exact selected units.
#                 units_qs = (
#                     RawMaterialUnit.objects
#                     .select_for_update(of=("self",))
#                     .filter(
#                         raw_material=material,
#                         warehouse_stock=source_stock,
#                         status=RawMaterialUnit.Status.AVAILABLE,
#                     )
#                 )

#                 if "quantity" in data:
#                     requested_count = data["quantity"]

#                     selected_units = list(
#                         units_qs.order_by("id")[:requested_count]
#                     )

#                 else:
#                     unit_ids = data["unit_ids"]
#                     requested_count = len(unit_ids)

#                     selected_units = list(
#                         units_qs.filter(
#                             id__in=unit_ids
#                         ).order_by("id")
#                     )

#                     if len(selected_units) != requested_count:
#                         raise ValidationError({
#                             "unit_ids": (
#                                 "One or more selected units are unavailable, "
#                                 "already moved, or not in the source stock."
#                             )
#                         })

#                 if len(selected_units) != requested_count:
#                     raise ValidationError({
#                         "quantity": (
#                             f"Requested {requested_count} whole units, "
#                             f"but only {len(selected_units)} eligible "
#                             "units are available."
#                         )
#                     })

#                 transferred_count = len(selected_units)

#                 # 4. Find or create destination aggregate stock.
#                 destination_stock_qs = (
#                     RawMaterialWarehouseStock.objects
#                     .filter(
#                         raw_material=material,
#                         warehouse=destination_warehouse,
#                     )
#                 )

#                 if "to_department" in data:
#                     destination_stock_qs = (
#                         destination_stock_qs.filter(
#                             department_id=data["to_department"]
#                         )
#                     )

#                 destination_stock = (
#                     destination_stock_qs
#                     .select_for_update()
#                     .first()
#                 )

#                 if destination_stock is None:

#                     source_department = source_stock.department

#                     if "to_department" in data:
#                         destination_department = (
#                             WarehouseDepartment.objects.get(
#                                 id=data["to_department"],
#                                 warehouse=destination_warehouse,
#                             )
#                         )
#                     else:
#                         if source_department is None:
#                             raise ValidationError({
#                                 "from_warehouse": (
#                                     "Source stock has no assigned department."
#                                 )
#                             })

#                         destination_department, _ = (
#                             WarehouseDepartment.objects.get_or_create(
#                                 warehouse=destination_warehouse,
#                                 name=source_department.name,
#                             )
#                         )

#                     destination_stock = (
#                         RawMaterialWarehouseStock.objects.create(
#                             raw_material=material,
#                             warehouse=destination_warehouse,
#                             department=destination_department,
#                             quantity=0,
#                             reserved_quantity=0,
#                             reorder_level=source_stock.reorder_level,
#                             maximum_stock_level=(
#                                 source_stock.maximum_stock_level
#                             ),
#                             unit_cost=source_stock.unit_cost,
#                             total_cost=Decimal("0.00"),
#                         )
#                     )

#                 # 5. Calculate transfer cost using the selected units.
#                 # Do not use source_stock.unit_cost for this calculation.
#                 transfer_cost = sum(
#                     (
#                         Decimal(str(unit.quantity))
#                         * Decimal(str(unit.unit_cost))
#                         for unit in selected_units
#                     ),
#                     Decimal("0.00"),
#                 ).quantize(
#                     Decimal("0.01"),
#                     rounding=ROUND_HALF_UP,
#                 )

#                 source_new_total_cost = (
#                     Decimal(str(source_stock.total_cost))
#                     - transfer_cost
#                 ).quantize(
#                     Decimal("0.01"),
#                     rounding=ROUND_HALF_UP,
#                 )

#                 destination_new_total_cost = (
#                     Decimal(str(destination_stock.total_cost))
#                     + transfer_cost
#                 ).quantize(
#                     Decimal("0.01"),
#                     rounding=ROUND_HALF_UP,
#                 )

#                 # Validate source quantity and valuation.
#                 if source_stock.quantity < transferred_count:
#                     raise ValidationError({
#                         "quantity": (
#                             "Insufficient aggregate stock at the source."
#                         )
#                     })

#                 if source_new_total_cost < 0:
#                     raise ValidationError({
#                         "unit_ids": (
#                             "The selected units' cost exceeds the recorded "
#                             "source warehouse stock value."
#                         )
#                     })

#                 # 6. Update source quantity and total cost.
#                 updated_source = (
#                     RawMaterialWarehouseStock.objects
#                     .filter(
#                         pk=source_stock.pk,
#                         quantity__gte=transferred_count,
#                     )
#                     .update(
#                         quantity=F("quantity") - transferred_count,
#                         total_cost=source_new_total_cost,
#                     )
#                 )

#                 if updated_source != 1:
#                     raise ValidationError({
#                         "quantity": (
#                             "Insufficient aggregate stock at the source."
#                         )
#                     })

#                 # 7. Update destination quantity and total cost.
#                 RawMaterialWarehouseStock.objects.filter(
#                     pk=destination_stock.pk
#                 ).update(
#                     quantity=F("quantity") + transferred_count,
#                     total_cost=destination_new_total_cost,
#                 )

#                 source_stock.refresh_from_db()
#                 destination_stock.refresh_from_db()

#                 # 8. Generate the existing transfer transaction number.
#                 transaction_number = generate_transaction_number(
#                     RawMaterialStockMovement.MovementType.TRANSFER,
#                     transaction_date,
#                 )

#                 # Store the average cost per transferred unit in the movement.
#                 movement_unit_cost = (
#                     transfer_cost / Decimal(transferred_count)
#                 ).quantize(
#                     Decimal("0.01"),
#                     rounding=ROUND_HALF_UP,
#                 )

#                 # 9. Create transfer movement.
#                 movement = RawMaterialStockMovement(
#                     transaction_number=transaction_number,
#                     company=company,
#                     raw_material=material,
#                     movement_type=(
#                         RawMaterialStockMovement.MovementType.TRANSFER
#                     ),
#                     status=(
#                         RawMaterialStockMovement.Status.COMPLETED
#                     ),
#                     from_warehouse=source_warehouse,
#                     to_warehouse=destination_warehouse,
#                     supplier=None,
#                     transaction_date=transaction_date,
#                     quantity=transferred_count,
#                     unit_cost=movement_unit_cost,
#                     remarks=data.get("remarks") or "",
#                 )

#                 try:
#                     movement.full_clean()
#                 except DjangoValidationError as exc:
#                     raise ValidationError(
#                         getattr(
#                             exc,
#                             "message_dict",
#                             {"detail": exc.messages},
#                         )
#                     )

#                 movement.save()

#                 # 10. Move units and clear rack/shelf assignments.
#                 # Preserve each unit's original unit_cost.
#                 for unit in selected_units:
#                     unit.warehouse_stock = destination_stock
#                     unit.rack = None
#                     unit.shelf = None

#                     unit.save(
#                         update_fields=[
#                             "warehouse_stock",
#                             "rack",
#                             "shelf",
#                             "updated_at",
#                         ]
#                     )

#                 # 11. Link transferred units to the movement.
#                 movement.units.set(selected_units)

#                 # 12. Preserve the existing response structure.
#                 return Response(
#                     {
#                         "success": True,
#                         "message": "Stock transferred successfully.",
#                         "data": {
#                             "movement_id": movement.id,
#                             "transaction_number": (
#                                 movement.transaction_number
#                             ),
#                             "movement_type": movement.movement_type,
#                             "raw_material": material.id,
#                             "from_warehouse": source_warehouse.id,
#                             "from_department": source_stock.department_id,
#                             "to_warehouse": destination_warehouse.id,
#                             "to_department": destination_stock.department_id,
#                             "quantity_transferred": transferred_count,
#                             "selection_mode": (
#                                 "FIFO"
#                                 if "quantity" in data
#                                 else "INDIVIDUAL_UNITS"
#                             ),
#                             "transferred_units": [
#                                 {
#                                     "id": unit.id,
#                                     "unit_code": unit.unit_code,
#                                 }
#                                 for unit in selected_units
#                             ],
#                             "transaction_date": (
#                                 movement.transaction_date
#                             ),
#                             "remarks": movement.remarks,
#                         },
#                     },
#                     status=status.HTTP_201_CREATED,
#                 )

#         except (
#             RawMaterial.DoesNotExist,
#             Warehouse.DoesNotExist,
#             WarehouseDepartment.DoesNotExist,
#             RawMaterialWarehouseStock.DoesNotExist,
#         ):
#             raise NotFound(
#                 "Material, warehouse, department, or stock record "
#                 "was not found."
#             )




from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

# Import these from the actual apps where your models are defined.
# from your_warehouse_app.models import (
#     Warehouse,
#     WarehouseDepartment,
#     Rack,
#     Shelf,
# )
# from your_raw_material_app.models import (
#     RawMaterial,
#     RawMaterialUnit,
#     RawMaterialWarehouseStock,
#     RawMaterialStockMovement,
# )
# Import RawMaterialInternalTransferSerializer and
# generate_transaction_number from their existing locations.


class RawMaterialInternalTransferView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = RawMaterialInternalTransferSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        company = request.user
        transaction_date = (
            data.get("transaction_date") or timezone.localdate()
        )

        try:
            with transaction.atomic():

                # 1. Validate material and warehouses.
                material = RawMaterial.objects.get(
                    id=data["raw_material"],
                    company=company,
                )

                source_warehouse = Warehouse.objects.get(
                    id=data["from_warehouse"],
                    company=company,
                )

                destination_warehouse = Warehouse.objects.get(
                    id=data["to_warehouse"],
                    company=company,
                )

                if source_warehouse.id == destination_warehouse.id:
                    raise ValidationError({
                        "to_warehouse": (
                            "Source and destination warehouses "
                            "must be different."
                        )
                    })

                # 2. Validate optional source rack and shelf.
                # These fields are not required.
                source_rack = None
                source_shelf = None

                if data.get("from_rack") is not None:
                    source_rack = Rack.objects.get(
                        id=data["from_rack"],
                        company=company,
                        warehouse=source_warehouse,
                        is_active=True,
                    )

                if data.get("from_shelf") is not None:
                    source_shelf = Shelf.objects.get(
                        id=data["from_shelf"],
                        company=company,
                        rack__warehouse=source_warehouse,
                        is_active=True,
                    )

                    if (
                        source_rack
                        and source_shelf.rack_id != source_rack.id
                    ):
                        raise ValidationError({
                            "from_shelf": (
                                "The selected shelf does not belong "
                                "to the source rack."
                            )
                        })

                    # If only a source shelf is specified, its rack
                    # is the effective source rack.
                    if source_rack is None:
                        source_rack = source_shelf.rack

                # 3. Validate optional destination department, rack,
                # and shelf.
                destination_department = None
                destination_rack = None
                destination_shelf = None

                if data.get("to_department") is not None:
                    destination_department = (
                        WarehouseDepartment.objects.get(
                            id=data["to_department"],
                            warehouse=destination_warehouse,
                        )
                    )

                if data.get("to_rack") is not None:
                    destination_rack = Rack.objects.get(
                        id=data["to_rack"],
                        company=company,
                        warehouse=destination_warehouse,
                        is_active=True,
                    )

                if data.get("to_shelf") is not None:
                    destination_shelf = Shelf.objects.get(
                        id=data["to_shelf"],
                        company=company,
                        rack__warehouse=destination_warehouse,
                        is_active=True,
                    )

                    if (
                        destination_rack
                        and destination_shelf.rack_id
                        != destination_rack.id
                    ):
                        raise ValidationError({
                            "to_shelf": (
                                "The selected shelf does not belong "
                                "to the destination rack."
                            )
                        })

                    # A shelf determines its rack when no rack
                    # was explicitly supplied.
                    if destination_rack is None:
                        destination_rack = destination_shelf.rack

                # Validate that the selected rack belongs to the
                # selected department when the rack has a department.
                if (
                    destination_department
                    and destination_rack
                    and destination_rack.department_id
                    and destination_rack.department_id
                    != destination_department.id
                ):
                    raise ValidationError({
                        "to_rack": (
                            "The selected rack does not belong "
                            "to the destination department."
                        )
                    })

                # If the department was omitted, infer it from the
                # destination rack when the rack has one assigned.
                if (
                    destination_department is None
                    and destination_rack
                    and destination_rack.department_id
                ):
                    destination_department = (
                        destination_rack.department
                    )

                # 4. Find and lock the source aggregate stock.
                source_stock_qs = (
                    RawMaterialWarehouseStock.objects
                    .select_for_update()
                    .filter(
                        raw_material=material,
                        warehouse=source_warehouse,
                    )
                )

                if data.get("from_department") is not None:
                    source_stock_qs = source_stock_qs.filter(
                        department_id=data["from_department"]
                    )

                source_stock = source_stock_qs.first()

                if source_stock is None:
                    raise ValidationError({
                        "from_warehouse": (
                            "No source stock record was found for "
                            "this material and warehouse."
                        )
                    })

                # 5. Select available units.
                # Optional source rack/shelf filters are applied only
                # when supplied. Quantity mode remains FIFO.
                units_qs = (
                    RawMaterialUnit.objects
                    .select_for_update(of=("self",))
                    .filter(
                        raw_material=material,
                        warehouse_stock=source_stock,
                        status=RawMaterialUnit.Status.AVAILABLE,
                    )
                )

                if source_rack is not None:
                    units_qs = units_qs.filter(rack=source_rack)

                if source_shelf is not None:
                    units_qs = units_qs.filter(shelf=source_shelf)

                if "quantity" in data:
                    requested_count = data["quantity"]

                    selected_units = list(
                        units_qs.order_by("id")[:requested_count]
                    )
                else:
                    unit_ids = data["unit_ids"]
                    requested_count = len(unit_ids)

                    selected_units = list(
                        units_qs.filter(
                            id__in=unit_ids
                        ).order_by("id")
                    )

                    if len(selected_units) != requested_count:
                        raise ValidationError({
                            "unit_ids": (
                                "One or more selected units are unavailable, "
                                "already moved, or not in the source stock "
                                "and selected source location."
                            )
                        })

                if len(selected_units) != requested_count:
                    raise ValidationError({
                        "quantity": (
                            f"Requested {requested_count} whole units, "
                            f"but only {len(selected_units)} eligible "
                            "units are available."
                        )
                    })

                transferred_count = len(selected_units)

                # 6. Find or create destination aggregate stock.
                destination_stock_qs = (
                    RawMaterialWarehouseStock.objects
                    .filter(
                        raw_material=material,
                        warehouse=destination_warehouse,
                    )
                )

                if destination_department is not None:
                    destination_stock_qs = (
                        destination_stock_qs.filter(
                            department=destination_department
                        )
                    )

                destination_stock = (
                    destination_stock_qs
                    .select_for_update()
                    .first()
                )

                if destination_stock is None:
                    source_department = source_stock.department

                    if destination_department is None:
                        if source_department is None:
                            raise ValidationError({
                                "from_warehouse": (
                                    "Source stock has no assigned department. "
                                    "Provide a destination department when "
                                    "creating destination stock."
                                )
                            })

                        # Preserve existing behavior when the destination
                        # department is not supplied.
                        destination_department, _ = (
                            WarehouseDepartment.objects.get_or_create(
                                warehouse=destination_warehouse,
                                name=source_department.name,
                            )
                        )

                    destination_stock = (
                        RawMaterialWarehouseStock.objects.create(
                            raw_material=material,
                            warehouse=destination_warehouse,
                            department=destination_department,
                            quantity=0,
                            reserved_quantity=0,
                            reorder_level=source_stock.reorder_level,
                            maximum_stock_level=(
                                source_stock.maximum_stock_level
                            ),
                            unit_cost=source_stock.unit_cost,
                            total_cost=Decimal("0.00"),
                        )
                    )

                # 7. Calculate transfer cost from the selected units.
                # Do not recalculate the historical costs.
                transfer_cost = sum(
                    (
                        Decimal(str(unit.quantity))
                        * Decimal(str(unit.unit_cost))
                        for unit in selected_units
                    ),
                    Decimal("0.00"),
                ).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP,
                )

                source_new_total_cost = (
                    Decimal(str(source_stock.total_cost))
                    - transfer_cost
                ).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP,
                )

                destination_new_total_cost = (
                    Decimal(str(destination_stock.total_cost))
                    + transfer_cost
                ).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP,
                )

                # 8. Validate source quantity and valuation.
                if source_stock.quantity < transferred_count:
                    raise ValidationError({
                        "quantity": (
                            "Insufficient aggregate stock at the source."
                        )
                    })

                if source_new_total_cost < 0:
                    raise ValidationError({
                        "unit_ids": (
                            "The selected units' cost exceeds the recorded "
                            "source warehouse stock value."
                        )
                    })

                # 9. Update source stock quantity and total cost.
                updated_source = (
                    RawMaterialWarehouseStock.objects
                    .filter(
                        pk=source_stock.pk,
                        quantity__gte=transferred_count,
                    )
                    .update(
                        quantity=F("quantity") - transferred_count,
                        total_cost=source_new_total_cost,
                    )
                )

                if updated_source != 1:
                    raise ValidationError({
                        "quantity": (
                            "Insufficient aggregate stock at the source."
                        )
                    })

                # 10. Update destination stock quantity and total cost.
                RawMaterialWarehouseStock.objects.filter(
                    pk=destination_stock.pk
                ).update(
                    quantity=F("quantity") + transferred_count,
                    total_cost=destination_new_total_cost,
                )

                source_stock.refresh_from_db()
                destination_stock.refresh_from_db()

                # 11. Create the transfer movement.
                transaction_number = generate_transaction_number(
                    RawMaterialStockMovement.MovementType.TRANSFER,
                    transaction_date,
                )

                movement_unit_cost = (
                    transfer_cost / Decimal(transferred_count)
                ).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP,
                )

                movement = RawMaterialStockMovement(
                    transaction_number=transaction_number,
                    company=company,
                    raw_material=material,
                    movement_type=(
                        RawMaterialStockMovement.MovementType.TRANSFER
                    ),
                    status=(
                        RawMaterialStockMovement.Status.COMPLETED
                    ),
                    from_warehouse=source_warehouse,
                    to_warehouse=destination_warehouse,
                    supplier=None,
                    transaction_date=transaction_date,
                    quantity=transferred_count,
                    unit_cost=movement_unit_cost,
                    remarks=data.get("remarks") or "",
                )

                try:
                    movement.full_clean()
                except DjangoValidationError as exc:
                    raise ValidationError(
                        getattr(
                            exc,
                            "message_dict",
                            {"detail": exc.messages},
                        )
                    )

                movement.save()

                # 12. Move units to destination.
                # If destination rack/shelf are omitted, preserve the
                # original behavior of clearing these assignments.
                for unit in selected_units:
                    unit.warehouse_stock = destination_stock
                    unit.rack = destination_rack
                    unit.shelf = destination_shelf

                    unit.save(
                        update_fields=[
                            "warehouse_stock",
                            "rack",
                            "shelf",
                            "updated_at",
                        ]
                    )

                # 13. Link transferred units to the movement.
                movement.units.set(selected_units)

                # 14. Preserve the existing response structure.
                return Response(
                    {
                        "success": True,
                        "message": "Stock transferred successfully.",
                        "data": {
                            "movement_id": movement.id,
                            "transaction_number": (
                                movement.transaction_number
                            ),
                            "movement_type": movement.movement_type,
                            "raw_material": material.id,
                            "from_warehouse": source_warehouse.id,
                            "from_department": source_stock.department_id,
                            "to_warehouse": destination_warehouse.id,
                            "to_department": destination_stock.department_id,
                            "quantity_transferred": transferred_count,
                            "selection_mode": (
                                "FIFO"
                                if "quantity" in data
                                else "INDIVIDUAL_UNITS"
                            ),
                            "transferred_units": [
                                {
                                    "id": unit.id,
                                    "unit_code": unit.unit_code,
                                }
                                for unit in selected_units
                            ],
                            "transaction_date": (
                                movement.transaction_date
                            ),
                            "remarks": movement.remarks,
                        },
                    },
                    status=status.HTTP_201_CREATED,
                )

        except (
            RawMaterial.DoesNotExist,
            Warehouse.DoesNotExist,
            WarehouseDepartment.DoesNotExist,
            Rack.DoesNotExist,
            Shelf.DoesNotExist,
            RawMaterialWarehouseStock.DoesNotExist,
        ):
            raise NotFound(
                "Material, warehouse, department, rack, shelf, "
                "or stock record was not found."
            )






class WarehouseRawMaterialStockListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        company = request.user

        # 1. Get raw material ID from query parameters.
        raw_material_id = request.query_params.get("raw_material_id")

        if not raw_material_id:
            raise ValidationError({
                "raw_material_id": "This query parameter is required."
            })

        try:
            raw_material_id = int(raw_material_id)

            if raw_material_id <= 0:
                raise ValueError

        except (TypeError, ValueError):
            raise ValidationError({
                "raw_material_id": "Provide a valid positive material ID."
            })

        # 2. Validate the raw material belongs to this company.
        try:
            material = RawMaterial.objects.get(
                id=raw_material_id,
                company=company,
            )
        except RawMaterial.DoesNotExist:
            raise NotFound("Raw material not found.")

        # 3. Get ALL warehouses belonging to this company.
        # Do not filter by stock quantity or stock-record existence.
        warehouses = (
            Warehouse.objects
            .filter(company=company)
            .order_by("id")
        )

        # 4. Get stock records for this material across all warehouses.
        stock_records = (
            RawMaterialWarehouseStock.objects
            .filter(
                raw_material=material,
                warehouse__company=company,
            )
            .select_related(
                "warehouse",
                "department",
            )
            .order_by("id")
        )

        # Assumes at most one stock record per material and warehouse.
        # If multiple department-specific records are permitted,
        # aggregate them instead of selecting only one.
        stock_by_warehouse = {}

        for stock in stock_records:
            stock_by_warehouse.setdefault(
                stock.warehouse_id,
                stock,
            )

        # 5. Build the response for every warehouse.
        data = []

        for warehouse in warehouses:
            stock = stock_by_warehouse.get(warehouse.id)

            if stock is not None:
                total_quantity = stock.quantity
                reserved_quantity = stock.reserved_quantity

                # Do not report negative available stock.
                available_quantity = max(
                    total_quantity - reserved_quantity,
                    0,
                )

                stock_id = stock.id
                department_id = stock.department_id
                department_name = (
                    stock.department.name
                    if stock.department_id
                    else None
                )
            else:
                # No stock record for this material in this warehouse.
                stock_id = None
                department_id = None
                department_name = None
                total_quantity = 0
                reserved_quantity = 0
                available_quantity = 0

            data.append({
                "warehouse_id": warehouse.id,
                "warehouse_name": warehouse.name,
                "has_stock_record": stock is not None,
                "stock_id": stock_id,
                "department_id": department_id,
                "department_name": department_name,
                "total_quantity": total_quantity,
                "reserved_quantity": reserved_quantity,
                "available_quantity": available_quantity,
            })

        # 6. Return the response.
        return Response(
            {
                "success": True,
                "message": (
                    "Raw material warehouse quantities retrieved successfully."
                ),
                "raw_material": {
                    "id": material.id,
                    "name": material.name,
                    "code": material.code,
                },
                "count": len(data),
                "data": data,
            },
            status=status.HTTP_200_OK,
        )





class RawMaterialStockOutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = RawMaterialStockOutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        company = request.user
        transaction_date = data.get(
            "transaction_date",
            timezone.localdate(),
        )
        unit_ids = data["unit_ids"]

        try:
            with transaction.atomic():
                # 1. Validate raw material ownership.
                material = RawMaterial.objects.get(
                    id=data["raw_material"],
                    company=company,
                )

                # 2. Lock selected unit rows only.
                units = list(
                    RawMaterialUnit.objects
                    .select_for_update(of=("self",))
                    .filter(
                        id__in=unit_ids,
                        raw_material=material,
                    )
                    .select_related(
                        "warehouse_stock__warehouse",
                        "warehouse_stock__department",
                    )
                    .order_by("id")
                )

                if len(units) != len(unit_ids):
                    raise ValidationError({
                        "unit_ids": (
                            "One or more units do not belong to this "
                            "raw material or could not be found."
                        )
                    })

                # 3. Only AVAILABLE units can be issued.
                unavailable_units = [
                    unit.unit_code
                    for unit in units
                    if unit.status != RawMaterialUnit.Status.AVAILABLE
                ]

                if unavailable_units:
                    raise ValidationError({
                        "unit_ids": (
                            "Only AVAILABLE units can be issued. "
                            f"Unavailable units: {unavailable_units}"
                        )
                    })

                if any(unit.warehouse_stock_id is None for unit in units):
                    raise ValidationError({
                        "unit_ids": (
                            "Every selected unit must be assigned "
                            "to a warehouse stock record."
                        )
                    })

                # 4. A single movement uses one source warehouse.
                warehouse_ids = {
                    unit.warehouse_stock.warehouse_id
                    for unit in units
                }

                if len(warehouse_ids) != 1:
                    raise ValidationError({
                        "unit_ids": (
                            "Please select units from one warehouse "
                            "per Stock Out transaction."
                        )
                    })

                source_warehouse = units[0].warehouse_stock.warehouse

                if source_warehouse.company_id != company.id:
                    raise ValidationError({
                        "unit_ids": (
                            "The selected units do not belong "
                            "to this company's warehouse."
                        )
                    })

                # 5. Group units by their aggregate stock record.
                units_by_stock = {}

                for unit in units:
                    units_by_stock.setdefault(
                        unit.warehouse_stock_id, []
                    ).append(unit)

                # Preserve the existing stock-row locking approach.
                stock_records = {
                    stock.id: stock
                    for stock in (
                        RawMaterialWarehouseStock.objects
                        .select_for_update()
                        .filter(id__in=units_by_stock.keys())
                        .order_by("id")
                    )
                }

                if len(stock_records) != len(units_by_stock):
                    raise ValidationError(
                        "One or more warehouse stock records no longer exist."
                    )

                # 6. Calculate the cost of the units being issued.
                # Update only the current transaction's cost.
                from decimal import Decimal, ROUND_HALF_UP

                issued_cost_by_stock = {}

                for stock_id, stock_units in units_by_stock.items():
                    issued_cost = sum(
                        (
                            Decimal(str(unit.quantity))
                            * Decimal(str(unit.unit_cost))
                            for unit in stock_units
                        ),
                        Decimal("0.00"),
                    ).quantize(
                        Decimal("0.01"),
                        rounding=ROUND_HALF_UP,
                    )

                    issued_cost_by_stock[stock_id] = issued_cost

                    stock = stock_records[stock_id]
                    count_to_issue = len(stock_units)

                    new_total_cost = (
                        Decimal(str(stock.total_cost)) - issued_cost
                    ).quantize(
                        Decimal("0.01"),
                        rounding=ROUND_HALF_UP,
                    )

                    if stock.quantity < count_to_issue:
                        raise ValidationError({
                            "unit_ids": (
                                "Insufficient aggregate stock for "
                                "the selected units."
                            )
                        })

                    if new_total_cost < 0:
                        raise ValidationError({
                            "unit_ids": (
                                "The cost of the selected units exceeds "
                                "the recorded warehouse stock value."
                            )
                        })

                    updated = (
                        RawMaterialWarehouseStock.objects
                        .filter(
                            pk=stock_id,
                            quantity__gte=count_to_issue,
                        )
                        .update(
                            quantity=F("quantity") - count_to_issue,
                            total_cost=new_total_cost,
                        )
                    )

                    if updated != 1:
                        raise ValidationError({
                            "unit_ids": (
                                "Insufficient aggregate stock for "
                                "the selected units."
                            )
                        })

                # Calculate the transaction cost from the selected units.
                total_issued_cost = sum(
                    issued_cost_by_stock.values(),
                    Decimal("0.00"),
                ).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP,
                )

                # 7. Generate the existing ISS transaction number.
                transaction_number = generate_transaction_number(
                    RawMaterialStockMovement.MovementType.STOCK_OUT,
                    transaction_date,
                )

                # 8. Create the Stock Out movement.
                movement = RawMaterialStockMovement(
                    transaction_number=transaction_number,
                    company=company,
                    raw_material=material,
                    movement_type=(
                        RawMaterialStockMovement.MovementType.STOCK_OUT
                    ),
                    status=(
                        RawMaterialStockMovement.Status.COMPLETED
                    ),
                    from_warehouse=source_warehouse,
                    to_warehouse=None,
                    supplier=None,
                    transaction_date=transaction_date,
                    quantity=len(units),
                    unit_cost=(
                        total_issued_cost / Decimal(len(units))
                    ).quantize(
                        Decimal("0.01"),
                        rounding=ROUND_HALF_UP,
                    ),
                    remarks=data.get("remarks") or "",
                )

                try:
                    movement.full_clean()
                except DjangoValidationError as exc:
                    raise ValidationError(
                        getattr(
                            exc,
                            "message_dict",
                            {"detail": exc.messages},
                        )
                    )

                movement.save()

                # 9. Mark units ISSUED. Preserve their locations and costs.
                for unit in units:
                    unit.status = RawMaterialUnit.Status.ISSUED
                    unit.save(update_fields=["status", "updated_at"])

                # 10. Link the issued units to the movement.
                movement.units.set(units)

                # 11. Preserve the existing response structure.
                return Response(
                    {
                        "success": True,
                        "message": "Stock issued successfully.",
                        "data": {
                            "movement_id": movement.id,
                            "transaction_number": (
                                movement.transaction_number
                            ),
                            "movement_type": movement.movement_type,
                            "status": movement.status,
                            "raw_material_id": material.id,
                            "raw_material_name": material.name,
                            "source_warehouse_id": source_warehouse.id,
                            "source_warehouse_name": source_warehouse.name,
                            "quantity_issued": len(units),
                            "issued_units": [
                                {
                                    "id": unit.id,
                                    "unit_code": unit.unit_code,
                                    "status": unit.status,
                                    "warehouse_stock_id": (
                                        unit.warehouse_stock_id
                                    ),
                                }
                                for unit in units
                            ],
                            "transaction_date": movement.transaction_date,
                            "remarks": movement.remarks,
                        },
                    },
                    status=status.HTTP_201_CREATED,
                )

        except (
            RawMaterial.DoesNotExist,
            RawMaterialWarehouseStock.DoesNotExist,
        ):
            raise NotFound(
                "Raw material or warehouse stock record was not found."
            )
