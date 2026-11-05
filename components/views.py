from django.db import models, transaction
from django.db.models import Q
from django.http import HttpResponse, request
from django.utils import timezone
from openpyxl import Workbook, load_workbook
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import ValidationError, get_object_or_404
from rest_framework.parsers import MultiPartParser, FormParser
from django.db.models import Exists, OuterRef, Prefetch

from organizations.authentication import CustomJWTAuthentication
from warehouses.models import Rack, Shelf, Warehouse, WarehouseDepartment

from .models import (
    ComponentCategory,
    Component,
    ComponentDocument,
    ComponentSerial,
    ComponentWarehouseStock,
    ComponentStockMovement,
)

from .serializers import (
    ComponentCategorySerializer,
    ComponentSerialSerializer,
    ComponentSerializer,
    ComponentDocumentSerializer,
    ComponentWarehouseStockSerializer,
    ComponentStockMovementSerializer,
)

from organizations.models import Engineer


def get_user_company(user):
    if isinstance(user, Engineer):
        return user.company

    return user

# ===============================================================
# BASE API VIEW
# ===============================================================


class BaseAPIView(APIView):

    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]


# ===============================================================
# COMPONENT CATEGORY CREATE
# ===============================================================


class ComponentCategoryCreateAPIView(BaseAPIView):

    def post(self, request):

        serializer = ComponentCategorySerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Component category created successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
# COMPONENT CATEGORY LIST
# FILTER + SEARCH + ORDERING
# ===============================================================


class ComponentCategoryListAPIView(BaseAPIView):

    def get(self, request):

        queryset = ComponentCategory.objects.filter(
            company=request.user, is_active=True
        )

        is_active = request.query_params.get("is_active")

        if is_active is not None:

            if is_active.lower() == "true":
                queryset = queryset.filter(is_active=True)

            elif is_active.lower() == "false":
                queryset = queryset.filter(is_active=False)

        search = request.query_params.get("search")

        if search:

            queryset = queryset.filter(
                models.Q(name__icontains=search)
                | models.Q(code__icontains=search)
                | models.Q(description__icontains=search)
            )

        ordering = request.query_params.get("ordering")

        allowed_ordering_fields = [
            "name",
            "code",
            "created_at",
            "updated_at",
        ]

        if ordering:

            ordering_fields = ordering.split(",")

            valid_ordering_fields = []

            for field in ordering_fields:

                field_name = field.lstrip("-")

                if field_name in allowed_ordering_fields:
                    valid_ordering_fields.append(field)

            if valid_ordering_fields:
                queryset = queryset.order_by(*valid_ordering_fields)

            else:
                queryset = queryset.order_by("name")

        else:
            queryset = queryset.order_by("name")

        serializer = ComponentCategorySerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Component categories retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CATEGORY RETRIEVE
# ===============================================================


class ComponentCategoryRetrieveAPIView(BaseAPIView):

    def get(self, request, pk):

        category = get_object_or_404(
            ComponentCategory,
            pk=pk,
            company=request.user,
        )

        serializer = ComponentCategorySerializer(
            category,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Component category retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CATEGORY UPDATE
# ===============================================================


class ComponentCategoryUpdateAPIView(BaseAPIView):

    def put(self, request, pk):

        category = get_object_or_404(
            ComponentCategory,
            pk=pk,
            company=request.user,
        )

        serializer = ComponentCategorySerializer(
            category,
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Component category updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):

        category = get_object_or_404(
            ComponentCategory,
            pk=pk,
            company=request.user,
        )

        serializer = ComponentCategorySerializer(
            category,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Component category updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CATEGORY DELETE
# ===============================================================


class ComponentCategoryDeleteAPIView(BaseAPIView):

    def delete(self, request, pk):
        category = get_object_or_404(
            ComponentCategory,
            pk=pk,
            company=request.user,
            is_active=True,
        )
        category.is_active = False
        category.save(update_fields=["is_active"])

        return Response(
            {
                "success": True,
                "message": f"Component category '{category.name}' deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CATEGORY DELETED LIST
# ===============================================================
class ComponentCategoryDeletedListAPIView(BaseAPIView):

    def get(self, request):
        queryset = ComponentCategory.objects.filter(
            company=request.user,
            is_active=False,
        ).order_by("name")

        search = request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search)
                | models.Q(code__icontains=search)
                | models.Q(description__icontains=search)
            )

        serializer = ComponentCategorySerializer(
            queryset, many=True, context={"request": request}
        )
        return Response(
            {
                "success": True,
                "message": "Soft-deleted component categories retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CATEGORY RESTORE
# ===============================================================
class ComponentCategoryRestoreAPIView(BaseAPIView):

    def post(self, request, pk):
        try:
            category = ComponentCategory.objects.get(
                pk=pk,
                company=request.user,
                is_active=False,
            )
        except ComponentCategory.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Soft-deleted component category not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        category.is_active = True
        category.save(update_fields=["is_active"])

        return Response(
            {
                "success": True,
                "message": "Component category restored successfully.",
                "data": ComponentCategorySerializer(
                    category, context={"request": request}
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CREATE
# ===============================================================


class ComponentCreateAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):
        serializer = ComponentSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data.copy()
        warehouse_stocks_data = validated_data.pop("warehouse_stocks", [])
        validated_data.pop("photo", None)

        photo = request.FILES.get("photo")

        component = Component.objects.create(
            company=request.user,
            **validated_data,
        )

        for stock_data in warehouse_stocks_data:
            stock_data = stock_data.copy()
            stock_data.pop("component", None)

            warehouse = stock_data.get("warehouse")
            if not warehouse or warehouse.company_id != request.user.id:
                raise serializers.ValidationError(
                    {"warehouse_stocks": "Each warehouse must belong to your company."}
                )

            quantity = stock_data.pop("quantity", 0)
            reserved_quantity = stock_data.pop("reserved_quantity", 0)

            if quantity < 0:
                raise serializers.ValidationError(
                    {"warehouse_stocks": "Quantity cannot be negative."}
                )

            if reserved_quantity < 0 or reserved_quantity > quantity:
                raise serializers.ValidationError(
                    {
                        "warehouse_stocks": (
                            "Reserved quantity must be between zero and the stock quantity."
                        )
                    }
                )

            stock = ComponentWarehouseStock.objects.create(
                component=component,
                warehouse=warehouse,
                quantity=0,
                reserved_quantity=0,
            )

            stock_serializer = ComponentWarehouseStockSerializer(
                stock,
                data=stock_data,
                partial=True,
                context={"request": request},
            )
            stock_serializer.is_valid(raise_exception=True)
            stock = stock_serializer.save()

            if quantity > 0:
                ComponentStockMovement.objects.create(
                    company=request.user,
                    component=component,
                    movement_type=ComponentStockMovement.MovementType.STOCK_IN,
                    to_warehouse=warehouse,
                    quantity=quantity,
                    transaction_date=timezone.now(),
                    remarks="Initial stock added during component creation",
                )

            stock.reserved_quantity = reserved_quantity
            stock.save(update_fields=["reserved_quantity", "updated_at"])

        if photo:
            ComponentDocument.objects.create(
                component=component,
                document_type=ComponentDocument.DocumentType.IMAGE,
                document=photo,
                title="Component Photo",
            )

        component.refresh_from_db()

        return Response(
            {
                "success": True,
                "message": "Component created successfully.",
                "data": ComponentSerializer(
                    component,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
# COMPONENT LIST
# FILTER + SEARCH + ORDERING
# ===============================================================



class ComponentListAPIView(BaseAPIView):

    def get(self, request):
        company = get_user_company(request.user)

        queryset = (
            Component.objects.filter(
                company=company,
            )
            .select_related(
                "company",
                "category",
            )
            .prefetch_related(
                "documents",
            )
        )

        category = request.query_params.get("category")

        if category:
            queryset = queryset.filter(category_id=category)

        component_status = request.query_params.get("status")

        if component_status:
            queryset = queryset.filter(status__iexact=component_status)

        is_active = request.query_params.get("is_active")

        if is_active is not None:
            if is_active.lower() == "true":
                queryset = queryset.filter(is_active=True)
            elif is_active.lower() == "false":
                queryset = queryset.filter(is_active=False)
        else:
            queryset = queryset.filter(is_active=True)

        warehouse_id = request.query_params.get("warehouse")

        if warehouse_id:
            try:
                warehouse_id = int(warehouse_id)

                if warehouse_id <= 0:
                    raise ValueError

            except (ValueError, TypeError):
                return Response(
                    {
                        "success": False,
                        "message": "Invalid warehouse ID.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            stock_queryset = ComponentWarehouseStock.objects.filter(
                warehouse_id=warehouse_id,
                warehouse__company=company,
                is_active=True,
            )

            queryset = queryset.annotate(
                has_warehouse_stock=Exists(
                    ComponentWarehouseStock.objects.filter(
                        component_id=OuterRef("pk"),
                        warehouse_id=warehouse_id,
                        warehouse__company=company,
                        is_active=True,
                    )
                )
            ).filter(
                has_warehouse_stock=True
            ).prefetch_related(
                Prefetch(
                    "warehouse_stocks",
                    queryset=stock_queryset,
                )
            )

        else:
            queryset = queryset.prefetch_related(
                "warehouse_stocks",
            )

        search = request.query_params.get("search")

        if search:
            search = search.strip()

            queryset = queryset.filter(
                models.Q(component_name__icontains=search)
                | models.Q(component_code__icontains=search)
                | models.Q(description__icontains=search)
                | models.Q(target_spec_rating__icontains=search)
                | models.Q(responsible_engineer__icontains=search)
                | models.Q(category__name__icontains=search)
                | models.Q(category__code__icontains=search)
                | models.Q(part_number__icontains=search)
                | models.Q(manufacturer__icontains=search)
                | models.Q(model_number__icontains=search)
            )

        ordering = request.query_params.get("ordering")

        allowed_ordering_fields = [
            "component_name",
            "component_code",
            "status",
            "created_at",
            "updated_at",
        ]

        if ordering:
            valid_ordering_fields = [
                field
                for field in ordering.split(",")
                if field.lstrip("-") in allowed_ordering_fields
            ]

            queryset = (
                queryset.order_by(*valid_ordering_fields)
                if valid_ordering_fields
                else queryset.order_by("component_name")
            )
        else:
            queryset = queryset.order_by("component_name")

        serializer = ComponentSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Components retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT RETRIEVE
# ===============================================================


class ComponentRetrieveAPIView(BaseAPIView):

    def get(self, request, pk):

        component = get_object_or_404(
            Component.objects.select_related(
                "company",
                "category",
            ).prefetch_related(
                "documents",
                "warehouse_stocks",
                "warehouse_stocks__warehouse",
                "warehouse_stocks__department",
                "warehouse_stocks__rack",
                "warehouse_stocks__shelf",
            ),
            pk=pk,
            company=request.user,
            is_active=True,
        )

        serializer = ComponentSerializer(
            component,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Component retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT DETAIL
# ===============================================================
class ComponentDetailAPIView(BaseAPIView):

    def get(self, request, pk):
        component = get_object_or_404(
            Component.objects.select_related("company", "category").prefetch_related(
                "documents",
                "warehouse_stocks",
                "warehouse_stocks__warehouse",
                "warehouse_stocks__department",
                "warehouse_stocks__rack",
                "warehouse_stocks__shelf",
            ),
            pk=pk,
            company=request.user,
            is_active=True,
        )

        # ---------- Warehouse stocks ----------
        stocks = component.warehouse_stocks.all()
        stock_serializer = ComponentWarehouseStockSerializer(
            stocks, many=True, context={"request": request}
        )

        total_stock = sum(s.quantity for s in stocks)
        total_reserved = sum(s.reserved_quantity for s in stocks)
        total_available = total_stock - total_reserved
        warehouse_count = stocks.count()

        in_transit = 0

        # ---------- Recent transactions (last 10) ----------
        recent_movements = (
            ComponentStockMovement.objects.filter(
                company=request.user,
                component=component,
            )
            .select_related("from_warehouse", "to_warehouse")
            .order_by("-transaction_date", "-id")[:10]
        )

        movement_serializer = ComponentStockMovementSerializer(
            recent_movements, many=True, context={"request": request}
        )

        # ---------- Photo ----------
        photo = None
        image_doc = component.documents.filter(
            document_type=ComponentDocument.DocumentType.IMAGE,
            is_active=True,
        ).first()
        if image_doc and image_doc.document:
            photo = request.build_absolute_uri(image_doc.document.url)

        # ---------- response ----------
        data = {
            "id": component.id,
            "component_name": component.component_name,
            "component_code": component.component_code,
            "status": component.status,
            "is_active": component.is_active,
            "category": component.category_id,
            "category_name": component.category.name if component.category else None,
            "part_number": component.part_number,
            "manufacturer": component.manufacturer,
            "model_number": component.model_number,
            "device": component.device,
            "description": component.description,
            "target_spec_rating": component.target_spec_rating,
            "responsible_engineer": component.responsible_engineer,
            "photo": photo,
            "created_at": component.created_at,
            "updated_at": component.updated_at,
            # Summary cards
            "summary": {
                "total_stock": total_stock,
                "warehouses": warehouse_count,
                "in_stock": total_available,
                "in_transit": in_transit,
                "allocated_on_hold": total_reserved,
                "unit_of_measure": stocks[0].unit_of_measure if stocks else "Nos",
            },
            # Warehouse-wise stock table
            "warehouse_stocks": stock_serializer.data,
            # Recent transactions
            "recent_transactions": movement_serializer.data,
        }

        return Response(
            {
                "success": True,
                "message": "Component detail retrieved successfully.",
                "data": data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT UPDATE
# ===============================================================


class ComponentUpdateAPIView(BaseAPIView):

    @transaction.atomic
    def put(self, request, pk):

        component = get_object_or_404(
            Component,
            pk=pk,
            company=request.user,
        )

        warehouse_stocks = request.data.get("warehouse_stocks")

        serializer = ComponentSerializer(
            component,
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.validated_data.pop("warehouse_stocks", None)

        component = serializer.save(company=request.user)

        if warehouse_stocks is not None:
            self.update_warehouse_stocks(component, warehouse_stocks, request.user)

        return Response(
            {
                "success": True,
                "message": "Component updated successfully.",
                "data": ComponentSerializer(
                    component, context={"request": request}
                ).data,
            },
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def patch(self, request, pk):

        component = get_object_or_404(
            Component,
            pk=pk,
            company=request.user,
        )

        warehouse_stocks = request.data.get("warehouse_stocks")

        serializer = ComponentSerializer(
            component,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.validated_data.pop("warehouse_stocks", None)

        component = serializer.save(company=request.user)

        if warehouse_stocks is not None:
            self.update_warehouse_stocks(component, warehouse_stocks, request.user)

        return Response(
            {
                "success": True,
                "message": "Component updated successfully.",
                "data": ComponentSerializer(
                    component, context={"request": request}
                ).data,
            },
            status=status.HTTP_200_OK,
        )

    def update_warehouse_stocks(self, component, warehouse_stocks, company):
        for stock_data in warehouse_stocks:
            stock_data = stock_data.copy()

            stock_id = stock_data.pop("id", None)
            stock_data.pop("component", None)

            warehouse_id = stock_data.get("warehouse")

            if not warehouse_id:
                raise serializers.ValidationError(
                    {"warehouse": "Warehouse is required."}
                )

            warehouse = get_object_or_404(
                Warehouse,
                id=warehouse_id,
                company=company,
            )

            if stock_id:
                stock = get_object_or_404(
                    ComponentWarehouseStock,
                    id=stock_id,
                    component=component,
                    warehouse=warehouse,
                )
            else:
                stock = ComponentWarehouseStock.objects.filter(
                    component=component,
                    warehouse=warehouse,
                ).first()

            new_quantity = stock_data.pop("quantity", None)
            reserved_quantity = stock_data.pop("reserved_quantity", None)

            if new_quantity is not None:
                try:
                    new_quantity = int(new_quantity)
                except (TypeError, ValueError):
                    raise serializers.ValidationError(
                        {"quantity": "Quantity must be a valid integer."}
                    )

                if new_quantity < 0:
                    raise serializers.ValidationError(
                        {"quantity": "Quantity cannot be negative."}
                    )

            if reserved_quantity is not None:
                try:
                    reserved_quantity = int(reserved_quantity)
                except (TypeError, ValueError):
                    raise serializers.ValidationError(
                        {
                            "reserved_quantity": (
                                "Reserved quantity must be a valid integer."
                            )
                        }
                    )

                if reserved_quantity < 0:
                    raise serializers.ValidationError(
                        {"reserved_quantity": ("Reserved quantity cannot be negative.")}
                    )

            if stock is None:
                stock = ComponentWarehouseStock.objects.create(
                    component=component,
                    warehouse=warehouse,
                    quantity=0,
                    reserved_quantity=0,
                )
                old_quantity = 0
            else:
                old_quantity = stock.quantity

            serializer = ComponentWarehouseStockSerializer(
                stock,
                data=stock_data,
                partial=True,
                context={"request": self.request},
            )
            serializer.is_valid(raise_exception=True)
            stock = serializer.save()

            if new_quantity is not None:
                difference = new_quantity - old_quantity

                if difference > 0:
                    ComponentStockMovement.objects.create(
                        company=company,
                        component=component,
                        movement_type=(ComponentStockMovement.MovementType.STOCK_IN),
                        to_warehouse=warehouse,
                        quantity=difference,
                        transaction_date=timezone.now(),
                        remarks="Stock increased during component update",
                    )

                elif difference < 0:
                    ComponentStockMovement.objects.create(
                        company=company,
                        component=component,
                        movement_type=(ComponentStockMovement.MovementType.STOCK_OUT),
                        from_warehouse=warehouse,
                        quantity=abs(difference),
                        transaction_date=timezone.now(),
                        remarks="Stock decreased during component update",
                    )

            stock.refresh_from_db()

            final_reserved_quantity = (
                reserved_quantity
                if reserved_quantity is not None
                else stock.reserved_quantity
            )

            if final_reserved_quantity > stock.quantity:
                raise serializers.ValidationError(
                    {
                        "reserved_quantity": (
                            "Reserved quantity cannot be greater than total quantity."
                        )
                    }
                )

            if reserved_quantity is not None:
                stock.reserved_quantity = reserved_quantity
                stock.save(update_fields=["reserved_quantity", "updated_at"])


# ===============================================================
# COMPONENT DELETE
# ===============================================================


class ComponentDeleteAPIView(BaseAPIView):

    def delete(self, request, pk):

        component = get_object_or_404(
            Component,
            pk=pk,
            company=request.user,
            is_active=True,
        )

        component_name = component.component_name
        component.is_active = False
        component.save(update_fields=["is_active"])

        return Response(
            {
                "success": True,
                "message": f"Component '{component_name}' deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CATEGORY DELETED LIST
# ===============================================================
class ComponentDeletedListAPIView(BaseAPIView):

    def get(self, request):
        queryset = Component.objects.filter(
            company=request.user,
            is_active=False,
        ).order_by("component_name")

        search = request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search)
                | models.Q(code__icontains=search)
                | models.Q(description__icontains=search)
            )

        serializer = ComponentSerializer(
            queryset, many=True, context={"request": request}
        )
        return Response(
            {
                "success": True,
                "message": "Soft-deleted component categories retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CATEGORY RESTORE
# ===============================================================
class ComponentRestoreAPIView(BaseAPIView):

    def post(self, request, pk):
        try:
            category = Component.objects.get(
                pk=pk,
                company=request.user,
                is_active=False,
            )
        except Component.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Soft-deleted component category not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        category.is_active = True
        category.save(update_fields=["is_active"])

        return Response(
            {
                "success": True,
                "message": "Component category restored successfully.",
                "data": ComponentSerializer(
                    category, context={"request": request}
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT WAREHOUSE-WISE STOCK EXPORT
# ===============================================================


class ComponentWarehouseStockExportAPIView(BaseAPIView):

    def get(self, request, component_id):
        stocks = ComponentWarehouseStock.objects.filter(
            component_id=component_id,
            component__company=request.user,
        ).select_related(
            "component",
            "warehouse",
            "department",
            "rack",
            "shelf",
        )

        if not stocks.exists():
            return Response(
                {
                    "success": False,
                    "message": f"Warehouse stock for component id {component_id} does not exist.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Warehouse_Stock"

        headers = [
            "#",
            "Component Code",
            "Component Name",
            "Warehouse",
            "Warehouse Code",
            "Location",
            "Department",
            "Rack",
            "Shelf",
            "Available Qty",
            "Allocated Qty",
            "Total Qty",
            "Unit of Measure",
            "Status",
            "Reorder Level",
            "Max Stock Level",
        ]
        sheet.append(headers)

        for index, stock in enumerate(stocks, start=1):
            available = stock.available_quantity
            status_text = "In Stock" if available > 0 else "Out of Stock"

            location_parts = []
            if stock.rack:
                location_parts.append(stock.rack.name)
            if stock.shelf:
                location_parts.append(stock.shelf.name)

            location = "-".join(location_parts) if location_parts else "-"

            sheet.append(
                [
                    index,
                    stock.component.component_code,
                    stock.component.component_name,
                    stock.warehouse.name if stock.warehouse else "",
                    stock.warehouse.code if stock.warehouse else "",
                    location,
                    stock.department.name if stock.department else "",
                    stock.rack.name if stock.rack else "",
                    stock.shelf.name if stock.shelf else "",
                    available,
                    stock.reserved_quantity,
                    stock.quantity,
                    stock.get_unit_of_measure_display(),
                    status_text,
                    stock.reorder_level,
                    stock.maximum_stock_level,
                ]
            )

        for column in sheet.columns:
            max_length = 0
            column_letter = column[0].column_letter

            for cell in column:
                if cell.value is not None:
                    max_length = max(max_length, len(str(cell.value)))

            sheet.column_dimensions[column_letter].width = min(max_length + 2, 35)

        component = stocks.first().component
        safe_code = (component.component_code or f"Component_{component_id}").replace(
            "/", "-"
        )

        filename = f"{safe_code}_Warehouse_Stock.xlsx"

        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'

        workbook.save(response)
        return response


# ===========================================================================
#           COMPONENT TRANSFER FROM ONE WAREHOUSE TO ANOTHER
# ===========================================================================
class ComponentTransferAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):
        component_id = request.data.get("component")
        from_warehouse_id = request.data.get("from_warehouse")
        to_warehouse_id = request.data.get("to_warehouse")
        quantity = request.data.get("quantity")
        remarks = request.data.get("remarks", "")

        if not all([component_id, from_warehouse_id, to_warehouse_id, quantity]):
            return Response(
                {
                    "success": False,
                    "message": "component, from_warehouse, to_warehouse and quantity are required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            quantity = int(quantity)
            if quantity <= 0:
                raise ValueError()
        except (TypeError, ValueError):
            return Response(
                {
                    "success": False,
                    "message": "Quantity must be a positive integer.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        component = get_object_or_404(Component, pk=component_id, company=request.user)
        from_warehouse = get_object_or_404(
            Warehouse, pk=from_warehouse_id, company=request.user
        )
        to_warehouse = get_object_or_404(
            Warehouse, pk=to_warehouse_id, company=request.user
        )

        if from_warehouse.id == to_warehouse.id:
            return Response(
                {
                    "success": False,
                    "message": "Source and destination warehouse cannot be the same.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            movement = ComponentStockMovement(
                company=request.user,
                component=component,
                movement_type=ComponentStockMovement.MovementType.TRANSFER,
                from_warehouse=from_warehouse,
                to_warehouse=to_warehouse,
                quantity=quantity,
                remarks=remarks
                or f"Transferred from {from_warehouse.name} to {to_warehouse.name}",
            )
            movement.save()
        except ValidationError as e:
            return Response(
                {
                    "success": False,
                    "message": "Transfer failed.",
                    "errors": getattr(e, "message_dict", str(e)),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "message": f"Successfully transferred {quantity} Nos from {from_warehouse.name} to {to_warehouse.name}.",
                "data": ComponentStockMovementSerializer(
                    movement, context={"request": request}
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
# COMPONENT WAREHOUSE WISE STOCK (with Search)
# ===============================================================
class ComponentWarehouseWiseStockAPIView(BaseAPIView):

    def get(self, request, pk):
        component = get_object_or_404(
            Component,
            pk=pk,
            company=request.user,
        )

        stocks = ComponentWarehouseStock.objects.filter(
            component=component,
            warehouse__company=request.user,
            is_active=True,
        ).select_related(
            "warehouse",
            "department",
            "rack",
            "shelf",
        )

        search = request.query_params.get("search", "").strip()
        if search:
            stocks = stocks.filter(
                Q(warehouse__name__icontains=search)
                | Q(warehouse__code__icontains=search)
                | Q(department__name__icontains=search)
                | Q(rack__name__icontains=search)
                | Q(shelf__name__icontains=search)
            )

        department = request.query_params.get("department")
        if department:
            stocks = stocks.filter(department_id=department)

        stocks = stocks.order_by("warehouse__name")

        serializer = ComponentWarehouseStockSerializer(
            stocks, many=True, context={"request": request}
        )

        return Response(
            {
                "success": True,
                "message": "Warehouse wise stock retrieved successfully.",
                "count": stocks.count(),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT DOCUMENT CREATE
# ===============================================================


class ComponentDocumentCreateAPIView(BaseAPIView):

    parser_classes = [
        MultiPartParser,
        FormParser,
    ]

    def post(self, request):

        component_id = request.data.get("component")

        if not component_id:

            return Response(
                {
                    "success": False,
                    "message": "Component is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        component = get_object_or_404(
            Component,
            pk=component_id,
            company=request.user,
        )

        serializer = ComponentDocumentSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(component=component)

        return Response(
            {
                "success": True,
                "message": "Component document created successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
# COMPONENT DOCUMENT LIST
# ===============================================================


class ComponentDocumentListAPIView(BaseAPIView):

    def get(self, request):
        queryset = ComponentDocument.objects.filter(
            component__company=request.user,
            component__is_active=True,
            is_active=True,
        ).select_related("component")

        component = request.query_params.get("component")
        if component:
            queryset = queryset.filter(component_id=component)

        document_type = request.query_params.get("document_type")
        if document_type:
            queryset = queryset.filter(document_type=document_type.upper())

        search = request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                models.Q(title__icontains=search)
                | models.Q(component__component_name__icontains=search)
                | models.Q(component__component_code__icontains=search)
            )

        queryset = queryset.order_by("-created_at")

        serializer = ComponentDocumentSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Active component documents retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT DOCUMENT RETRIEVE
# ===============================================================


class ComponentDocumentRetrieveAPIView(BaseAPIView):

    def get(self, request, pk):

        document = get_object_or_404(
            ComponentDocument.objects.select_related(
                "component",
            ),
            pk=pk,
            component__company=request.user,
        )

        serializer = ComponentDocumentSerializer(
            document,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Component document retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT DOCUMENT UPDATE
# ===============================================================


class ComponentDocumentUpdateAPIView(BaseAPIView):

    parser_classes = [
        MultiPartParser,
        FormParser,
    ]

    def put(self, request, pk):

        document = get_object_or_404(
            ComponentDocument,
            pk=pk,
            component__company=request.user,
        )

        serializer = ComponentDocumentSerializer(
            document,
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Component document updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):

        document = get_object_or_404(
            ComponentDocument,
            pk=pk,
            component__company=request.user,
        )

        serializer = ComponentDocumentSerializer(
            document,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Component document updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT DOCUMENT DELETE
# ===============================================================


class ComponentDocumentDeleteAPIView(BaseAPIView):

    def delete(self, request, pk):
        document = get_object_or_404(
            ComponentDocument,
            pk=pk,
            component__company=request.user,
            is_active=True,
        )

        document.is_active = False
        document.save(update_fields=["is_active"])

        return Response(
            {
                "success": True,
                "message": "Component document soft-deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CATEGORY DELETED LIST
# ===============================================================
class ComponentDocumentDeletedListAPIView(BaseAPIView):

    def get(self, request):
        queryset = ComponentDocument.objects.filter(
            component__company=request.user,
            is_active=False,
        ).select_related("component")

        component = request.query_params.get("component")
        if component:
            queryset = queryset.filter(component_id=component)

        search = request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                models.Q(title__icontains=search)
                | models.Q(component__component_name__icontains=search)
                | models.Q(component__component_code__icontains=search)
            )

        queryset = queryset.order_by("-created_at")

        serializer = ComponentDocumentSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Deleted component documents retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CATEGORY RESTORE
# ===============================================================
class ComponentDocumentRestoreAPIView(BaseAPIView):

    def post(self, request, pk):
        document = get_object_or_404(
            ComponentDocument,
            pk=pk,
            component__company=request.user,
            is_active=False,
        )

        if not document.component.is_active:
            return Response(
                {
                    "success": False,
                    "message": "Cannot restore the document because its component is inactive.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        document.is_active = True
        document.save(update_fields=["is_active"])

        serializer = ComponentDocumentSerializer(
            document,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Component document restored successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT WAREHOUSE STOCK CREATE
# ===============================================================


class ComponentWarehouseStockCreateAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):
        serializer = ComponentWarehouseStockSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        component = serializer.validated_data.get("component")
        warehouse = serializer.validated_data.get("warehouse")
        quantity = serializer.validated_data.get("quantity", 0)
        reserved_quantity = serializer.validated_data.get("reserved_quantity", 0)

        if not component or component.company_id != request.user.id:
            return Response(
                {
                    "success": False,
                    "message": "Component does not belong to your company.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not warehouse or warehouse.company_id != request.user.id:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse does not belong to your company.",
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

        if ComponentWarehouseStock.objects.filter(
            component=component,
            warehouse=warehouse,
        ).exists():
            return Response(
                {
                    "success": False,
                    "message": "Stock already exists for this component and warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        stock = serializer.save(
            quantity=0,
            reserved_quantity=0,
        )

        if quantity > 0:
            ComponentStockMovement.objects.create(
                company=request.user,
                component=component,
                movement_type=ComponentStockMovement.MovementType.STOCK_IN,
                to_warehouse=warehouse,
                quantity=quantity,
                transaction_date=timezone.now(),
                remarks="Initial stock added to warehouse",
            )

        stock.reserved_quantity = reserved_quantity
        stock.save(update_fields=["reserved_quantity", "updated_at"])

        return Response(
            {
                "success": True,
                "message": "Component warehouse stock created successfully.",
                "data": ComponentWarehouseStockSerializer(
                    stock,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
# COMPONENT WAREHOUSE STOCK LIST    FILTER + SEARCH
# ===============================================================
class ComponentWarehouseStockListAPIView(BaseAPIView):

    def get(self, request):

        queryset = ComponentWarehouseStock.objects.filter(
            component__company=request.user,
            warehouse__company=request.user,
            is_active=True,
            component__is_active=True,
            warehouse__is_active=True,
        ).select_related(
            "component",
            "warehouse",
            "department",
            "rack",
            "shelf",
        )

        component = request.query_params.get("component")

        if component:
            queryset = queryset.filter(component_id=component)

        warehouse = request.query_params.get("warehouse")

        if warehouse:
            queryset = queryset.filter(warehouse_id=warehouse)

        department = request.query_params.get("department")

        if department:
            queryset = queryset.filter(department_id=department)

        rack = request.query_params.get("rack")

        if rack:
            queryset = queryset.filter(rack_id=rack)

        shelf = request.query_params.get("shelf")

        if shelf:
            queryset = queryset.filter(shelf_id=shelf)

        search = request.query_params.get("search")

        if search:

            queryset = queryset.filter(
                models.Q(component__component_name__icontains=search)
                | models.Q(component__component_code__icontains=search)
                | models.Q(warehouse__name__icontains=search)
                | models.Q(warehouse__code__icontains=search)
            )

        queryset = queryset.order_by("-created_at")

        serializer = ComponentWarehouseStockSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Component warehouse stock retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT WAREHOUSE STOCK RETRIEVE
# ===============================================================


class ComponentWarehouseStockRetrieveAPIView(BaseAPIView):

    def get(self, request):
        stocks = ComponentWarehouseStock.objects.filter(
            component__company=request.user,
            warehouse__company=request.user,
            is_active=True,
        ).select_related(
            "component",
            "warehouse",
            "department",
            "rack",
            "shelf",
        )

        component_id = request.query_params.get("component_id")
        if component_id:
            stocks = stocks.filter(component_id=component_id)

        search = request.query_params.get("search", "").strip()
        if search:
            stocks = stocks.filter(
                Q(warehouse__name__icontains=search)
                | Q(warehouse__code__icontains=search)
                | Q(department__name__icontains=search)
                | Q(rack__name__icontains=search)
                | Q(shelf__name__icontains=search)
            )

        department = request.query_params.get("department")
        if department:
            stocks = stocks.filter(department_id=department)

        stocks = stocks.order_by("warehouse__name")

        serializer = ComponentWarehouseStockSerializer(
            stocks,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Component warehouse stock retrieved successfully.",
                "count": stocks.count(),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT WAREHOUSE STOCK UPDATE
# ===============================================================


class ComponentWarehouseStockUpdateAPIView(BaseAPIView):

    def put(self, request, pk):

        stock = get_object_or_404(
            ComponentWarehouseStock,
            pk=pk,
            component__company=request.user,
            warehouse__company=request.user,
        )

        serializer = ComponentWarehouseStockSerializer(
            stock,
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Component warehouse stock updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):

        stock = get_object_or_404(
            ComponentWarehouseStock,
            pk=pk,
            component__company=request.user,
            warehouse__company=request.user,
        )

        serializer = ComponentWarehouseStockSerializer(
            stock,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Component warehouse stock updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT WAREHOUSE STOCK DELETE
# ===============================================================


class ComponentWarehouseStockDeleteAPIView(BaseAPIView):

    def delete(self, request, pk):

        stock = get_object_or_404(
            ComponentWarehouseStock,
            pk=pk,
            component__company=request.user,
            warehouse__company=request.user,
            company=request.user,
            is_active=True,
        )

        stock.is_active = False
        stock.save(update_fields=["is_active"])

        return Response(
            {
                "success": True,
                "message": "Component warehouse stock deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT STOCK IN
# ONE WAREHOUSE
# ===============================================================
class ComponentStockInAPIView(BaseAPIView):

    def get(self, request):
        component_id = request.query_params.get("component")
        warehouse_id = request.query_params.get("warehouse")
        search = request.query_params.get("search")

        movements = (
            ComponentStockMovement.objects.filter(
                company=request.user,
                movement_type=ComponentStockMovement.MovementType.STOCK_IN,
            )
            .select_related(
                "component",
                "from_warehouse",
                "to_warehouse",
                "supplier",
            )
            .prefetch_related("serials")
            .order_by("-transaction_date", "-id")
        )

        if component_id:
            movements = movements.filter(component_id=component_id)
        if warehouse_id:
            movements = movements.filter(to_warehouse_id=warehouse_id)
        if search:
            movements = movements.filter(
                Q(component__component_name__icontains=search)
                | Q(component__component_code__icontains=search)
                | Q(to_warehouse__name__icontains=search)
                | Q(batch_number__icontains=search)
                | Q(transaction_no__icontains=search)
                | Q(serials__serial_number__icontains=search)
            ).distinct()

        data = []
        for movement in movements:
            stock = ComponentWarehouseStock.objects.filter(
                component=movement.component,
                warehouse=movement.to_warehouse,
            ).first()

            serials = movement.serials.filter(is_active=True).order_by("serial_number")
            if not serials.exists():
                continue

            for s in serials:
                data.append(
                    {
                        "id": s.id,
                        "serial_number": s.serial_number,
                        "status": s.status,
                        "batch_number": s.batch_number or movement.batch_number,
                        "received_date": s.received_date,
                        "movement_id": movement.id,
                        "transaction_no": movement.transaction_no,
                        "component": movement.component_id,
                        "component_name": movement.component.component_name,
                        "warehouse": movement.to_warehouse_id,
                        "warehouse_name": (
                            movement.to_warehouse.name
                            if movement.to_warehouse
                            else None
                        ),
                        "source_warehouse": movement.from_warehouse_id,
                        "source_warehouse_name": (
                            movement.from_warehouse.name
                            if movement.from_warehouse
                            else None
                        ),
                        "destination_warehouse": movement.to_warehouse_id,
                        "destination_warehouse_name": (
                            movement.to_warehouse.name
                            if movement.to_warehouse
                            else None
                        ),
                        "supplier": movement.supplier_id,
                        "supplier_name": (
                            movement.supplier.name if movement.supplier else None
                        ),
                        "invoice_number": movement.invoice_number,
                        "quantity_received": movement.quantity,
                        "unit_of_measure": stock.unit_of_measure if stock else None,
                        "transaction_date": movement.transaction_date,
                        "remarks": movement.remarks,
                    }
                )

        return Response(
            {
                "success": True,
                "message": "Component stock-in serials fetched successfully.",
                "count": len(data),
                "data": data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT STOCK OUT
# ONE WAREHOUSE
# ===============================================================
class ComponentStockOutAPIView(BaseAPIView):

    def get(self, request):
        component_id = request.query_params.get("component")
        warehouse_id = request.query_params.get("warehouse")
        search = request.query_params.get("search")

        movements = (
            ComponentStockMovement.objects.filter(
                company=request.user,
                movement_type=ComponentStockMovement.MovementType.STOCK_OUT,
            )
            .select_related(
                "component",
                "from_warehouse",
                "to_warehouse",
            )
            .prefetch_related("serials")
            .order_by("-transaction_date", "-id")
        )

        if component_id:
            movements = movements.filter(component_id=component_id)

        if warehouse_id:
            movements = movements.filter(from_warehouse_id=warehouse_id)

        if search:
            movements = movements.filter(
                Q(component__component_name__icontains=search)
                | Q(component__component_code__icontains=search)
                | Q(from_warehouse__name__icontains=search)
                | Q(to_warehouse__name__icontains=search)
                | Q(batch_number__icontains=search)
                | Q(transaction_no__icontains=search)
                | Q(serials__serial_number__icontains=search)
            ).distinct()

        data = []

        for movement in movements:
            serials = movement.serials.filter(is_active=True).order_by("serial_number")

            if not serials.exists():
                continue

            stock = ComponentWarehouseStock.objects.filter(
                component=movement.component,
                warehouse=movement.from_warehouse,
            ).first()

            for s in serials:
                data.append(
                    {
                        "id": s.id,
                        "serial_number": s.serial_number,
                        "status": s.status,
                        "batch_number": s.batch_number or movement.batch_number,
                        "received_date": s.received_date,
                        "movement_id": movement.id,
                        "transaction_no": movement.transaction_no,
                        "component": movement.component_id,
                        "component_name": movement.component.component_name,
                        "warehouse": movement.from_warehouse_id,
                        "warehouse_name": (
                            movement.from_warehouse.name
                            if movement.from_warehouse
                            else None
                        ),
                        "source_warehouse": movement.from_warehouse_id,
                        "source_warehouse_name": (
                            movement.from_warehouse.name
                            if movement.from_warehouse
                            else None
                        ),
                        "destination_warehouse": movement.to_warehouse_id,
                        "destination_warehouse_name": (
                            movement.to_warehouse.name
                            if movement.to_warehouse
                            else None
                        ),
                        "quantity_issued": movement.quantity,
                        "unit_of_measure": stock.unit_of_measure if stock else None,
                        "transaction_date": movement.transaction_date,
                        "remarks": movement.remarks,
                    }
                )

        return Response(
            {
                "success": True,
                "message": "Component stock-out serials fetched successfully.",
                "count": len(data),
                "data": data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT STOCK MOVEMENT LIST
# ===============================================================
class ComponentStockMovementListAPIView(BaseAPIView):

    def get(self, request):

        queryset = (
            ComponentStockMovement.objects.filter(company=request.user)
            .select_related(
                "company",
                "component",
                "from_warehouse",
                "to_warehouse",
                "supplier",
            )
            .prefetch_related("serials")
            .order_by("-transaction_date", "-id")
        )

        component = request.query_params.get("component")
        if component:
            queryset = queryset.filter(component_id=component)

        movement_type = request.query_params.get("movement_type")
        if movement_type:
            queryset = queryset.filter(movement_type__iexact=movement_type)

        from_warehouse = request.query_params.get("from_warehouse")
        if from_warehouse:
            queryset = queryset.filter(from_warehouse_id=from_warehouse)

        to_warehouse = request.query_params.get("to_warehouse")
        if to_warehouse:
            queryset = queryset.filter(to_warehouse_id=to_warehouse)

        batch_number = request.query_params.get("batch_number")
        if batch_number:
            queryset = queryset.filter(batch_number__icontains=batch_number)

        transaction_no = request.query_params.get("transaction_no")
        if transaction_no:
            queryset = queryset.filter(transaction_no__icontains=transaction_no)

        date_from = request.query_params.get("date_from")
        if date_from:
            queryset = queryset.filter(transaction_date__date__gte=date_from)

        date_to = request.query_params.get("date_to")
        if date_to:
            queryset = queryset.filter(transaction_date__date__lte=date_to)

        search = request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                models.Q(component__component_name__icontains=search)
                | models.Q(component__component_code__icontains=search)
                | models.Q(remarks__icontains=search)
                | models.Q(batch_number__icontains=search)
                | models.Q(transaction_no__icontains=search)
                | models.Q(serials__serial_number__icontains=search)
            ).distinct()

        limit = request.query_params.get("limit")
        if limit:
            try:
                queryset = queryset[: int(limit)]
            except (TypeError, ValueError):
                pass

        data = []
        for mov in queryset:
            serials = [
                {
                    "id": s.id,
                    "serial_number": s.serial_number,
                    "status": s.status,
                    "batch_number": s.batch_number,
                    "warehouse": s.warehouse_id,
                    "warehouse_name": s.warehouse.name if s.warehouse else None,
                    "received_date": s.received_date,
                }
                for s in mov.serials.filter(is_active=True)
            ]

            data.append(
                {
                    "id": mov.id,
                    "transaction_no": mov.transaction_no,
                    "movement_type": mov.movement_type,
                    "component": mov.component_id,
                    "component_code": mov.component.component_code,
                    "component_name": mov.component.component_name,
                    "from_warehouse": mov.from_warehouse_id,
                    "from_warehouse_name": (
                        mov.from_warehouse.name if mov.from_warehouse else None
                    ),
                    "to_warehouse": mov.to_warehouse_id,
                    "to_warehouse_name": (
                        mov.to_warehouse.name if mov.to_warehouse else None
                    ),
                    "supplier": mov.supplier_id,
                    "supplier_name": mov.supplier.name if mov.supplier else None,
                    "po_number": mov.po_number,
                    "invoice_number": mov.invoice_number,
                    "quantity": mov.quantity,
                    "batch_number": mov.batch_number,
                    "transaction_date": mov.transaction_date,
                    "remarks": mov.remarks,
                    "created_at": mov.created_at,
                    "serials": serials,
                    "serial_count": len(serials),
                }
            )

        return Response(
            {
                "success": True,
                "message": "Component stock movements retrieved successfully.",
                "count": len(data),
                "data": data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT STOCK MOVEMENT RETRIEVE
# ===============================================================


class ComponentStockMovementRetrieveAPIView(BaseAPIView):

    def get(self, request, pk):

        movement = get_object_or_404(
            ComponentStockMovement.objects.select_related(
                "company",
                "component",
                "from_warehouse",
                "to_warehouse",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = ComponentStockMovementSerializer(
            movement,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Component stock movement retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CATEGORY DELETED LIST
# ===============================================================
class ComponentWarehouseStockDeletedListAPIView(BaseAPIView):

    def get(self, request):
        queryset = ComponentWarehouseStock.objects.filter(
            company=request.user,
            is_active=False,
        ).order_by("name")

        search = request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search)
                | models.Q(code__icontains=search)
                | models.Q(description__icontains=search)
            )

        serializer = ComponentWarehouseStockSerializer(
            queryset, many=True, context={"request": request}
        )
        return Response(
            {
                "success": True,
                "message": "Soft-deleted component categories retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT CATEGORY RESTORE
# ===============================================================
class ComponentWarehouseStockRestoreAPIView(BaseAPIView):

    def post(self, request, pk):
        try:
            category = ComponentWarehouseStock.objects.get(
                pk=pk,
                company=request.user,
                is_active=False,
            )
        except ComponentWarehouseStock.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Soft-deleted component category not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        category.is_active = True
        category.save(update_fields=["is_active"])

        return Response(
            {
                "success": True,
                "message": "Component category restored successfully.",
                "data": ComponentWarehouseStockSerializer(
                    category, context={"request": request}
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
# COMPONENT EXPORT VIEW
# =============================================================
class ComponentExportView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        company = request.user

        components = Component.objects.filter(company=company).select_related(
            "category"
        )

        warehouse_stocks = ComponentWarehouseStock.objects.filter(
            component__company=company
        ).select_related(
            "component",
            "warehouse",
            "department",
            "rack",
            "shelf",
        )

        stock_movements = ComponentStockMovement.objects.filter(
            company=company
        ).select_related(
            "component",
            "from_warehouse",
            "to_warehouse",
        )

        workbook = Workbook()

        # ==============================
        # COMPONENTS SHEET
        # ==============================

        component_sheet = workbook.active
        component_sheet.title = "Components"

        component_headers = [
            "id",
            "component_name",
            "component_code",
            "category_id",
            "category_name",
            "part_number",
            "manufacturer",
            "model_number",
            "description",
            "target_spec_rating",
            "responsible_engineer",
            "status",
            "is_active",
            "created_at",
            "updated_at",
        ]

        component_sheet.append(component_headers)

        for component in components:

            component_sheet.append(
                [
                    component.id,
                    component.component_name,
                    component.component_code,
                    component.category_id,
                    component.category.category_name if component.category else "",
                    component.part_number,
                    component.manufacturer,
                    component.model_number,
                    component.description,
                    component.target_spec_rating,
                    component.responsible_engineer,
                    component.status,
                    component.is_active,
                    component.created_at,
                    component.updated_at,
                ]
            )

        # ==============================
        # WAREHOUSE STOCKS SHEET
        # ==============================

        stock_sheet = workbook.create_sheet("Warehouse_Stocks")

        stock_headers = [
            "id",
            "component_id",
            "component_code",
            "component_name",
            "warehouse_id",
            "warehouse_name",
            "department_id",
            "department_name",
            "rack_id",
            "rack_name",
            "shelf_id",
            "shelf_name",
            "quantity",
            "reserved_quantity",
            "available_quantity",
            "reorder_level",
            "maximum_stock_level",
            "is_stock_low",
            "created_at",
            "updated_at",
        ]

        stock_sheet.append(stock_headers)

        for stock in warehouse_stocks:

            stock_sheet.append(
                [
                    stock.id,
                    stock.component_id,
                    stock.component.component_code,
                    stock.component.component_name,
                    stock.warehouse_id,
                    stock.warehouse.name if stock.warehouse else "",
                    stock.department_id,
                    stock.department.name if stock.department else "",
                    stock.rack_id,
                    stock.rack.name if stock.rack else "",
                    stock.shelf_id,
                    stock.shelf.name if stock.shelf else "",
                    stock.quantity,
                    stock.reserved_quantity,
                    stock.available_quantity,
                    stock.reorder_level,
                    stock.maximum_stock_level,
                    stock.is_stock_low,
                    stock.created_at,
                    stock.updated_at,
                ]
            )

        # ==============================
        # STOCK MOVEMENTS SHEET
        # ==============================

        movement_sheet = workbook.create_sheet("Stock_Movements")

        movement_headers = [
            "id",
            "component_id",
            "component_code",
            "component_name",
            "movement_type",
            "from_warehouse_id",
            "from_warehouse_name",
            "to_warehouse_id",
            "to_warehouse_name",
            "quantity",
            "batch_number",
            "transaction_date",
            "remarks",
            "created_at",
        ]

        movement_sheet.append(movement_headers)

        for movement in stock_movements:

            movement_sheet.append(
                [
                    movement.id,
                    movement.component_id,
                    movement.component.component_code,
                    movement.component.component_name,
                    movement.movement_type,
                    movement.from_warehouse_id,
                    movement.from_warehouse.name if movement.from_warehouse else "",
                    movement.to_warehouse_id,
                    movement.to_warehouse.name if movement.to_warehouse else "",
                    movement.quantity,
                    movement.batch_number,
                    movement.transaction_date,
                    movement.remarks,
                    movement.created_at,
                ]
            )

        # ==============================
        # AUTO COLUMN WIDTH
        # ==============================

        for sheet in workbook.worksheets:

            for column in sheet.columns:

                max_length = 0

                column_letter = column[0].column_letter

                for cell in column:

                    if cell.value is not None:

                        length = len(str(cell.value))

                        if length > max_length:
                            max_length = length

                sheet.column_dimensions[column_letter].width = min(max_length + 2, 40)

        response = HttpResponse(
            content_type=(
                "application/vnd.openxmlformats-officedocument." "spreadsheetml.sheet"
            )
        )

        response["Content-Disposition"] = 'attachment; filename="Component_Export.xlsx"'

        workbook.save(response)

        return response


# ==============================================================
# COMPONENT EXPORT VIEW
# ==============================================================


class ComponentImportView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        uploaded_file = request.FILES.get("file")

        if not uploaded_file:

            return Response(
                {
                    "success": False,
                    "message": "Excel file is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not uploaded_file.name.lower().endswith(".xlsx"):

            return Response(
                {
                    "success": False,
                    "message": "Only .xlsx Excel files are supported.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:

            workbook = load_workbook(uploaded_file, data_only=True)

        except Exception as e:

            return Response(
                {
                    "success": False,
                    "message": "Invalid Excel file.",
                    "error": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        required_sheets = [
            "Components",
            "Warehouse_Stocks",
            "Stock_Movements",
        ]

        for sheet_name in required_sheets:

            if sheet_name not in workbook.sheetnames:

                return Response(
                    {
                        "success": False,
                        "message": (f"Missing sheet: {sheet_name}"),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        company = request.user

        component_count = 0
        stock_count = 0
        movement_count = 0

        errors = []

        # ==================================================
        # COMPONENTS
        # ==================================================

        component_sheet = workbook["Components"]

        component_headers = [cell.value for cell in component_sheet[1]]

        for row_number, row in enumerate(
            component_sheet.iter_rows(min_row=2, values_only=True),
            start=2,
        ):

            if not any(row):
                continue

            data = dict(zip(component_headers, row))

            try:

                component_name = data.get("component_name")

                category_id = data.get("category_id")

                if not component_name:

                    raise ValueError("component_name is required.")

                if not category_id:

                    raise ValueError("category_id is required.")

                category = ComponentCategory.objects.filter(
                    id=int(category_id),
                    company=company,
                ).first()

                if not category:

                    raise ValueError(
                        "Category not found or does not belong to the company."
                    )

                component_id = data.get("id")

                if component_id:

                    component = Component.objects.filter(
                        id=int(component_id),
                        company=company,
                    ).first()

                    if not component:

                        raise ValueError(f"Component ID {component_id} not found.")

                else:

                    component = Component.objects.filter(
                        company=company,
                        component_name=component_name,
                    ).first()

                    if not component:

                        component = Component(company=company)

                component.category = category
                component.component_name = component_name
                component.part_number = data.get("part_number")
                component.manufacturer = data.get("manufacturer")
                component.model_number = data.get("model_number")
                component.description = data.get("description")
                component.target_spec_rating = data.get("target_spec_rating")
                component.responsible_engineer = data.get("responsible_engineer")
                component.status = data.get("status") or Component.Status.ACTIVE

                is_active = data.get("is_active")

                if is_active is not None:
                    if isinstance(is_active, str):
                        component.is_active = is_active.lower() == "true"
                    else:
                        component.is_active = bool(is_active)

                component.save()

                component_count += 1

            except Exception as e:

                errors.append(
                    {
                        "sheet": "Components",
                        "row": row_number,
                        "error": str(e),
                    }
                )

        # ==================================================
        # WAREHOUSE STOCKS
        # ==================================================

        stock_sheet = workbook["Warehouse_Stocks"]

        stock_headers = [cell.value for cell in stock_sheet[1]]

        for row_number, row in enumerate(
            stock_sheet.iter_rows(min_row=2, values_only=True),
            start=2,
        ):

            if not any(row):
                continue

            data = dict(zip(stock_headers, row))

            try:

                component_id = data.get("component_id")

                warehouse_id = data.get("warehouse_id")

                if not component_id:
                    raise ValueError("component_id is required.")

                if not warehouse_id:
                    raise ValueError("warehouse_id is required.")

                component = Component.objects.filter(
                    id=int(component_id),
                    company=company,
                ).first()

                if not component:
                    raise ValueError("Component not found.")

                warehouse = Warehouse.objects.filter(
                    id=int(warehouse_id),
                    company=company,
                ).first()

                if not warehouse:
                    raise ValueError(
                        "Warehouse not found or does not belong to the company."
                    )

                department = None
                rack = None
                shelf = None

                department_id = data.get("department_id")

                if department_id:

                    department = WarehouseDepartment.objects.filter(
                        id=int(department_id),
                        warehouse=warehouse,
                    ).first()

                    if not department:

                        raise ValueError(
                            "Department does not belong to the selected warehouse."
                        )

                rack_id = data.get("rack_id")

                if rack_id:

                    rack = Rack.objects.filter(
                        id=int(rack_id),
                        warehouse=warehouse,
                    ).first()

                    if not rack:

                        raise ValueError(
                            "Rack does not belong to the selected warehouse."
                        )

                shelf_id = data.get("shelf_id")

                if shelf_id:

                    if not rack:

                        raise ValueError("Rack is required when shelf is selected.")

                    shelf = Shelf.objects.filter(
                        id=int(shelf_id),
                        rack=rack,
                    ).first()

                    if not shelf:

                        raise ValueError("Shelf does not belong to the selected rack.")

                quantity = int(data.get("quantity") or 0)

                reserved_quantity = int(data.get("reserved_quantity") or 0)

                reorder_level = int(data.get("reorder_level") or 0)

                maximum_stock_level = int(data.get("maximum_stock_level") or 0)

                if reserved_quantity > quantity:

                    raise ValueError(
                        "Reserved quantity cannot be greater than quantity."
                    )

                if maximum_stock_level and reorder_level > maximum_stock_level:

                    raise ValueError(
                        "Reorder level cannot be greater than maximum stock level."
                    )

                stock, created = ComponentWarehouseStock.objects.update_or_create(
                    component=component,
                    warehouse=warehouse,
                    defaults={
                        "department": department,
                        "rack": rack,
                        "shelf": shelf,
                        "quantity": quantity,
                        "reserved_quantity": reserved_quantity,
                        "reorder_level": reorder_level,
                        "maximum_stock_level": maximum_stock_level,
                    },
                )

                stock_count += 1

            except Exception as e:

                errors.append(
                    {
                        "sheet": "Warehouse_Stocks",
                        "row": row_number,
                        "error": str(e),
                    }
                )

        # ==================================================
        # STOCK MOVEMENTS
        # ==================================================

        movement_sheet = workbook["Stock_Movements"]

        movement_headers = [cell.value for cell in movement_sheet[1]]

        for row_number, row in enumerate(
            movement_sheet.iter_rows(min_row=2, values_only=True),
            start=2,
        ):

            if not any(row):
                continue

            data = dict(zip(movement_headers, row))

            try:

                movement_id = data.get("id")

                component_id = data.get("component_id")

                movement_type = data.get("movement_type")

                quantity = data.get("quantity")

                if not component_id:
                    raise ValueError("component_id is required.")

                if not movement_type:
                    raise ValueError("movement_type is required.")

                if not quantity:
                    raise ValueError("quantity is required.")

                component = Component.objects.filter(
                    id=int(component_id),
                    company=company,
                ).first()

                if not component:

                    raise ValueError("Component not found.")

                from_warehouse = None
                to_warehouse = None

                from_warehouse_id = data.get("from_warehouse_id")

                to_warehouse_id = data.get("to_warehouse_id")

                if from_warehouse_id:

                    from_warehouse = Warehouse.objects.filter(
                        id=int(from_warehouse_id),
                        company=company,
                    ).first()

                    if not from_warehouse:

                        raise ValueError("Source warehouse not found.")

                if to_warehouse_id:

                    to_warehouse = Warehouse.objects.filter(
                        id=int(to_warehouse_id),
                        company=company,
                    ).first()

                    if not to_warehouse:

                        raise ValueError("Destination warehouse not found.")

                movement_data = {
                    "company": company,
                    "component": component,
                    "movement_type": movement_type,
                    "from_warehouse": from_warehouse,
                    "to_warehouse": to_warehouse,
                    "quantity": int(quantity),
                    "transaction_date": (
                        data.get("transaction_date") or timezone.now()
                    ),
                    "remarks": data.get("remarks"),
                }

                if movement_id:

                    movement = ComponentStockMovement.objects.filter(
                        id=int(movement_id),
                        company=company,
                    ).first()

                    if not movement:

                        raise ValueError(f"Movement ID {movement_id} not found.")

                    for field, value in movement_data.items():

                        setattr(movement, field, value)

                    movement.save()

                else:

                    ComponentStockMovement.objects.create(**movement_data)

                movement_count += 1

            except Exception as e:

                errors.append(
                    {
                        "sheet": "Stock_Movements",
                        "row": row_number,
                        "error": str(e),
                    }
                )

        if errors:

            transaction.set_rollback(True)

            return Response(
                {
                    "success": False,
                    "message": "Import failed. No data was imported.",
                    "errors": errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "message": "Component data imported successfully.",
                "data": {
                    "components": component_count,
                    "warehouse_stocks": stock_count,
                    "stock_movements": movement_count,
                },
            },
            status=status.HTTP_201_CREATED,
        )


# ========================================================
#                   COMPONET RECEIPT
# ========================================================
class ComponentReceiptAPIView(BaseAPIView):

    parser_classes = [MultiPartParser, FormParser]

    @transaction.atomic
    def post(self, request):
        data = request.data

        component_id = data.get("component")
        to_warehouse_id = data.get("to_warehouse") or data.get("destination_warehouse")
        quantity = data.get("quantity")
        transaction_date = data.get("transaction_date")

        if not all([component_id, to_warehouse_id, quantity]):
            return Response(
                {
                    "success": False,
                    "message": "component, to_warehouse and quantity are required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            quantity = int(quantity)
            if quantity <= 0:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "Quantity must be a positive integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        component = get_object_or_404(
            Component, pk=component_id, company=request.user, is_active=True
        )
        to_warehouse = get_object_or_404(
            Warehouse, pk=to_warehouse_id, company=request.user
        )

        supplier_id = data.get("supplier")
        po_number = data.get("po_number") or ""
        invoice_number = data.get("invoice_number") or ""
        batch_number = data.get("batch_number") or None
        remarks = data.get("remarks") or ""
        unit = data.get("unit") or data.get("unit_of_measure") or "PCS"

        department_id = data.get("department") or data.get("zone")
        rack_id = data.get("rack")
        shelf_id = data.get("shelf")

        serial_numbers = []
        if hasattr(data, "getlist"):
            serial_numbers = [s for s in data.getlist("serial_numbers") if s]
        if not serial_numbers:
            single = data.get("serial_number")
            if single:
                serial_numbers = [
                    s.strip() for s in str(single).split(",") if s.strip()
                ]

        if serial_numbers and len(serial_numbers) != quantity:
            return Response(
                {
                    "success": False,
                    "message": (
                        f"Number of serials ({len(serial_numbers)}) "
                        f"must match quantity ({quantity})."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        supplier = None
        if supplier_id:
            from suppliers.models import Supplier

            supplier = get_object_or_404(Supplier, pk=supplier_id, company=request.user)

        movement = ComponentStockMovement(
            company=request.user,
            component=component,
            movement_type=ComponentStockMovement.MovementType.STOCK_IN,
            to_warehouse=to_warehouse,
            from_warehouse=None,
            supplier=supplier,
            po_number=po_number,
            invoice_number=invoice_number,
            quantity=quantity,
            batch_number=batch_number,  # None → auto in save()
            transaction_date=transaction_date or timezone.now(),
            remarks=remarks,
        )

        if serial_numbers:
            movement._skip_create_serials = True

        movement.save()

        if serial_numbers:
            serials_to_create = [
                ComponentSerial(
                    company=request.user,
                    component=component,
                    warehouse=to_warehouse,
                    department_id=department_id,
                    rack_id=rack_id,
                    shelf_id=shelf_id,
                    stock_movement=movement,
                    serial_number=sn,
                    status=ComponentSerial.Status.AVAILABLE,
                    batch_number=movement.batch_number,
                    received_date=movement.transaction_date,
                    is_active=True,
                )
                for sn in serial_numbers
            ]
            ComponentSerial.objects.bulk_create(serials_to_create)
        else:
            if any([department_id, rack_id, shelf_id]):
                ComponentSerial.objects.filter(stock_movement=movement).update(
                    department_id=department_id,
                    rack_id=rack_id,
                    shelf_id=shelf_id,
                )

        stock = ComponentWarehouseStock.objects.filter(
            component=component, warehouse=to_warehouse
        ).first()

        if stock:
            update_fields = ["updated_at"]
            if department_id:
                stock.department_id = department_id
                update_fields.append("department")
            if rack_id:
                stock.rack_id = rack_id
                update_fields.append("rack")
            if shelf_id:
                stock.shelf_id = shelf_id
                update_fields.append("shelf")
            if unit and unit != stock.unit_of_measure:
                stock.unit_of_measure = unit
                update_fields.append("unit_of_measure")
            stock.save(update_fields=update_fields)

        documents = request.FILES.getlist("documents") or request.FILES.getlist(
            "document"
        )
        for doc in documents:
            ComponentDocument.objects.create(
                component=component,
                document_type=ComponentDocument.DocumentType.OTHER,
                document=doc,
                title=doc.name,
            )

        return Response(
            {
                "success": True,
                "message": f"Goods receipt created successfully. {quantity} units received.",
                "data": ComponentStockMovementSerializer(
                    movement, context={"request": request}
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===================================================
#               COMPONENT RETURN
# ===================================================
class ComponentReturnAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):
        data = request.data

        component_id = data.get("component")
        to_warehouse_id = data.get("to_warehouse") or data.get("destination_warehouse")
        department_id = data.get("department") or data.get("zone")
        rack_id = data.get("rack")
        shelf_id = data.get("shelf")
        quantity = data.get("quantity")
        transaction_date = data.get("transaction_date")

        missing = []
        if not component_id:
            missing.append("component")
        if not to_warehouse_id:
            missing.append("to_warehouse / destination_warehouse")
        if not department_id:
            missing.append("department")
        if not rack_id:
            missing.append("rack")
        if not shelf_id:
            missing.append("shelf")
        if not quantity:
            missing.append("quantity")

        if missing:
            return Response(
                {
                    "success": False,
                    "message": f"Required fields missing: {', '.join(missing)}.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            quantity = int(quantity)
            if quantity <= 0:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "Quantity must be a positive integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        component = get_object_or_404(
            Component, pk=component_id, company=request.user, is_active=True
        )
        to_warehouse = get_object_or_404(
            Warehouse, pk=to_warehouse_id, company=request.user
        )

        department = get_object_or_404(WarehouseDepartment, pk=department_id)
        if department.warehouse_id != to_warehouse.id:
            return Response(
                {
                    "success": False,
                    "message": "Department must belong to the destination warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        rack = get_object_or_404(Rack, pk=rack_id)
        if rack.warehouse_id != to_warehouse.id:
            return Response(
                {
                    "success": False,
                    "message": "Rack must belong to the destination warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        shelf = get_object_or_404(Shelf, pk=shelf_id)
        if shelf.rack_id != rack.id:
            return Response(
                {
                    "success": False,
                    "message": "Shelf must belong to the selected rack.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        from_warehouse_id = data.get("from_warehouse")
        batch_number = data.get("batch_number") or None
        remarks = data.get("remarks") or "Return / RMA"
        unit = data.get("unit") or data.get("unit_of_measure") or "PCS"

        serial_numbers = (
            data.getlist("serial_numbers") if hasattr(data, "getlist") else []
        )
        if len(serial_numbers) == 1 and "," in str(serial_numbers[0]):
            serial_numbers = [
                s.strip() for s in str(serial_numbers[0]).split(",") if s.strip()
            ]
        if not serial_numbers:
            single = data.get("serial_number")
            if single:
                serial_numbers = [
                    s.strip() for s in str(single).split(",") if s.strip()
                ]
            else:
                serial_numbers = []

        from_warehouse = None
        if from_warehouse_id:
            from_warehouse = get_object_or_404(
                Warehouse, pk=from_warehouse_id, company=request.user
            )

        if serial_numbers:
            serials = list(
                ComponentSerial.objects.select_for_update().filter(
                    company=request.user,
                    component=component,
                    serial_number__in=serial_numbers,
                    status=ComponentSerial.Status.ISSUED,
                    is_active=True,
                )
            )
            if len(serials) != len(set(serial_numbers)):
                found = {s.serial_number for s in serials}
                missing_serials = set(serial_numbers) - found
                return Response(
                    {
                        "success": False,
                        "message": (
                            "Some serials are not available for return "
                            "(must be ISSUED status)."
                        ),
                        "missing_or_invalid_serials": list(missing_serials),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if len(serials) != quantity:
                return Response(
                    {
                        "success": False,
                        "message": (
                            f"Quantity ({quantity}) does not match number of "
                            f"valid ISSUED serials ({len(serials)})."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            serials = list(
                ComponentSerial.objects.select_for_update()
                .filter(
                    company=request.user,
                    component=component,
                    status=ComponentSerial.Status.ISSUED,
                    is_active=True,
                )
                .order_by("id")[:quantity]
            )
            if len(serials) < quantity:
                return Response(
                    {
                        "success": False,
                        "message": (
                            f"Not enough ISSUED serials to return. "
                            f"Available: {len(serials)}, requested: {quantity}."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        movement = ComponentStockMovement(
            company=request.user,
            component=component,
            movement_type=ComponentStockMovement.MovementType.RETURN,
            from_warehouse=from_warehouse,
            to_warehouse=to_warehouse,
            quantity=quantity,
            batch_number=batch_number,
            transaction_date=transaction_date or timezone.now(),
            remarks=remarks,
        )
        movement._skip_create_serials = True
        movement.save()

        stock = ComponentWarehouseStock.objects.filter(
            component=component, warehouse=to_warehouse
        ).first()

        if stock:
            stock.department_id = department.id
            stock.rack_id = rack.id
            stock.shelf_id = shelf.id
            update_fields = ["department", "rack", "shelf", "updated_at"]
            if unit and unit != stock.unit_of_measure:
                stock.unit_of_measure = unit
                update_fields.append("unit_of_measure")
            stock.save(update_fields=update_fields)

        for serial in serials:
            serial.status = ComponentSerial.Status.AVAILABLE
            serial.warehouse = to_warehouse
            serial.department_id = department.id
            serial.rack_id = rack.id
            serial.shelf_id = shelf.id
            serial.stock_movement = movement
            serial.batch_number = movement.batch_number or serial.batch_number

        ComponentSerial.objects.bulk_update(
            serials,
            [
                "status",
                "warehouse",
                "department",
                "rack",
                "shelf",
                "stock_movement",
                "batch_number",
                "updated_at",
            ],
        )

        returned_serials = [
            {
                "id": s.id,
                "serial_number": s.serial_number,
                "status": s.status,
                "batch_number": s.batch_number,
            }
            for s in serials
        ]

        return Response(
            {
                "success": True,
                "message": (
                    f"Return recorded successfully. "
                    f"{quantity} units returned to {to_warehouse.name}."
                ),
                "data": {
                    **ComponentStockMovementSerializer(
                        movement, context={"request": request}
                    ).data,
                    "returned_serials": returned_serials,
                    "serial_count": len(returned_serials),
                },
            },
            status=status.HTTP_201_CREATED,
        )


# ======================================================
#           COMPONENT STOCK ADJUSTMENT
# ======================================================
class ComponentStockAdjustmentAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):
        data = request.data

        component_id = data.get("component")
        warehouse_id = data.get("warehouse") or data.get("to_warehouse")
        quantity = data.get("quantity")
        transaction_date = data.get("transaction_date")

        if not all([component_id, warehouse_id, quantity is not None]):
            return Response(
                {
                    "success": False,
                    "message": "component, warehouse and quantity are required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            quantity = int(quantity)
            if quantity == 0:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {
                    "success": False,
                    "message": "Quantity must be a non-zero integer (positive = increase, negative = decrease).",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        component = get_object_or_404(
            Component, pk=component_id, company=request.user, is_active=True
        )
        warehouse = get_object_or_404(Warehouse, pk=warehouse_id, company=request.user)

        remarks = data.get("remarks") or "Stock Adjustment / Physical Count"
        batch_number = data.get("batch_number") or None
        unit = data.get("unit") or data.get("unit_of_measure") or "PCS"
        department_id = data.get("department") or data.get("zone")
        rack_id = data.get("rack")
        shelf_id = data.get("shelf")

        if quantity > 0:
            movement = ComponentStockMovement(
                company=request.user,
                component=component,
                movement_type=ComponentStockMovement.MovementType.ADJUSTMENT,
                to_warehouse=warehouse,
                from_warehouse=None,
                quantity=abs(quantity),
                batch_number=batch_number,
                transaction_date=transaction_date or timezone.now(),
                remarks=remarks,
            )
        else:
            stock = ComponentWarehouseStock.objects.filter(
                component=component, warehouse=warehouse
            ).first()
            available = stock.available_quantity if stock else 0
            if available < abs(quantity):
                return Response(
                    {
                        "success": False,
                        "message": (
                            f"Insufficient stock. Available: {available}, "
                            f"requested decrease: {abs(quantity)}."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            movement = ComponentStockMovement(
                company=request.user,
                component=component,
                movement_type=ComponentStockMovement.MovementType.ADJUSTMENT,
                from_warehouse=warehouse,
                to_warehouse=None,
                quantity=abs(quantity),
                batch_number=batch_number,
                transaction_date=transaction_date or timezone.now(),
                remarks=remarks,
            )

        movement.save()

        stock = ComponentWarehouseStock.objects.filter(
            component=component, warehouse=warehouse
        ).first()
        if stock:
            update_fields = ["updated_at"]
            if department_id:
                stock.department_id = department_id
                update_fields.append("department")
            if rack_id:
                stock.rack_id = rack_id
                update_fields.append("rack")
            if shelf_id:
                stock.shelf_id = shelf_id
                update_fields.append("shelf")
            if unit and unit != stock.unit_of_measure:
                stock.unit_of_measure = unit
                update_fields.append("unit_of_measure")
            stock.save(update_fields=update_fields)

        action = "increased" if quantity > 0 else "decreased"
        return Response(
            {
                "success": True,
                "message": f"Stock adjustment successful. Quantity {action} by {abs(quantity)} units.",
                "data": ComponentStockMovementSerializer(
                    movement, context={"request": request}
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# ================================================================
#               COMPONENTS INTERNAL TRANSFER
# ================================================================
class ComponentInternalTransferAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):
        data = request.data

        component_id = data.get("component")
        from_warehouse_id = data.get("from_warehouse") or data.get("source_warehouse")
        to_warehouse_id = data.get("to_warehouse") or data.get("destination_warehouse")
        quantity = data.get("quantity")
        transaction_date = data.get("transaction_date")

        to_department_id = data.get("destination_department") or data.get(
            "to_department"
        )
        to_rack_id = data.get("destination_rack") or data.get("to_rack")
        to_shelf_id = data.get("destination_shelf") or data.get("to_shelf")

        missing = []
        if not component_id:
            missing.append("component")
        if not from_warehouse_id:
            missing.append("from_warehouse / source_warehouse")
        if not to_warehouse_id:
            missing.append("to_warehouse / destination_warehouse")
        if not quantity:
            missing.append("quantity")
        if not to_department_id:
            missing.append("destination_department")
        if not to_rack_id:
            missing.append("destination_rack")
        if not to_shelf_id:
            missing.append("destination_shelf")

        if missing:
            return Response(
                {
                    "success": False,
                    "message": f"Required fields missing: {', '.join(missing)}.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            quantity = int(quantity)
            if quantity <= 0:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "Quantity must be a positive integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if str(from_warehouse_id) == str(to_warehouse_id):
            return Response(
                {
                    "success": False,
                    "message": "Source and destination warehouse cannot be the same.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        component = get_object_or_404(
            Component, pk=component_id, company=request.user, is_active=True
        )
        from_warehouse = get_object_or_404(
            Warehouse, pk=from_warehouse_id, company=request.user
        )
        to_warehouse = get_object_or_404(
            Warehouse, pk=to_warehouse_id, company=request.user
        )

        transfer_reference = (
            data.get("transfer_reference") or data.get("reference") or ""
        )
        remarks = data.get("remarks") or ""
        unit = data.get("unit") or data.get("unit_of_measure") or "PCS"

        from_department_id = data.get("source_department") or data.get(
            "from_department"
        )
        from_rack_id = data.get("source_rack") or data.get("from_rack")
        from_shelf_id = data.get("source_shelf") or data.get("from_shelf")

        serial_numbers = []
        if hasattr(data, "getlist"):
            serial_numbers = [s for s in data.getlist("serial_numbers") if s]
        if not serial_numbers:
            single = data.get("serial_number")
            if single:
                serial_numbers = [
                    s.strip() for s in str(single).split(",") if s.strip()
                ]

        if serial_numbers and len(serial_numbers) != quantity:
            return Response(
                {
                    "success": False,
                    "message": (
                        f"Number of serials ({len(serial_numbers)}) "
                        f"must match quantity ({quantity})."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        movement = ComponentStockMovement(
            company=request.user,
            component=component,
            movement_type=ComponentStockMovement.MovementType.TRANSFER,
            from_warehouse=from_warehouse,
            to_warehouse=to_warehouse,
            quantity=quantity,
            transaction_date=transaction_date or timezone.now(),
            remarks=remarks
            or (
                f"Internal transfer from {from_warehouse.name} to {to_warehouse.name}"
                + (f" | Ref: {transfer_reference}" if transfer_reference else "")
            ),
        )

        if serial_numbers:
            movement._transfer_serial_numbers = serial_numbers

        movement.save()

        to_stock = ComponentWarehouseStock.objects.filter(
            component=component, warehouse=to_warehouse
        ).first()

        if to_stock:
            to_stock.department_id = to_department_id
            to_stock.rack_id = to_rack_id
            to_stock.shelf_id = to_shelf_id
            update_fields = ["department", "rack", "shelf", "updated_at"]
            if unit and unit != to_stock.unit_of_measure:
                to_stock.unit_of_measure = unit
                update_fields.append("unit_of_measure")
            to_stock.save(update_fields=update_fields)

        ComponentSerial.objects.filter(
            stock_movement=movement,
            warehouse=to_warehouse,
        ).update(
            department_id=to_department_id,
            rack_id=to_rack_id,
            shelf_id=to_shelf_id,
        )

        return Response(
            {
                "success": True,
                "message": (
                    f"Successfully transferred {quantity} units "
                    f"from {from_warehouse.name} to {to_warehouse.name}."
                ),
                "data": ComponentStockMovementSerializer(
                    movement, context={"request": request}
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===================================================
#  COMPONENT SERIAL LIST
# ===================================================

class ComponentSerialListAPIView(BaseAPIView):

    def get(self, request):
        company = get_user_company(request.user)

        serials = (
            ComponentSerial.objects.filter(
                company=company,
                is_active=True,
            )
            .select_related(
                "component",
                "warehouse",
                "department",
                "rack",
                "shelf",
                "stock_movement",
            )
            .order_by("-created_at")
        )

        status_param = request.query_params.get("status")
        if status_param:
            serials = serials.filter(status=status_param.upper())

        component_id = request.query_params.get("component")
        if component_id:
            serials = serials.filter(component_id=component_id)

        warehouse_id = request.query_params.get("warehouse")
        if warehouse_id:
            serials = serials.filter(warehouse_id=warehouse_id)

        batch_number = request.query_params.get("batch_number")
        if batch_number:
            serials = serials.filter(batch_number__icontains=batch_number)

        search = request.query_params.get("search")
        if search:
            serials = serials.filter(
                models.Q(serial_number__icontains=search)
                | models.Q(component__component_code__icontains=search)
                | models.Q(component__component_name__icontains=search)
                | models.Q(batch_number__icontains=search)
            )

        data = [
            {
                "id": s.id,
                "serial_number": s.serial_number,
                "status": s.status,
                "component": s.component_id,
                "component_code": s.component.component_code,
                "component_name": s.component.component_name,
                "warehouse": s.warehouse_id,
                "warehouse_name": s.warehouse.name if s.warehouse else None,
                "department": s.department_id,
                "department_name": s.department.name if s.department else None,
                "rack": s.rack_id,
                "rack_name": s.rack.name if s.rack else None,
                "shelf": s.shelf_id,
                "shelf_name": s.shelf.name if s.shelf else None,
                "batch_number": s.batch_number,
                "received_date": s.received_date,
                "stock_movement": s.stock_movement_id,
            }
            for s in serials
        ]

        return Response(
            {
                "success": True,
                "message": "Component serials retrieved successfully.",
                "count": len(data),
                "data": data,
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#   GOODS ISSUES API
# =======================================================
class ComponentGoodsIssueAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):
        data = request.data

        component_id = data.get("component")
        from_warehouse_id = data.get("from_warehouse") or data.get("warehouse")
        quantity = data.get("quantity")
        transaction_date = data.get("transaction_date")
        remarks = data.get("remarks") or "Issued to production"

        if not all([component_id, from_warehouse_id, quantity]):
            return Response(
                {
                    "success": False,
                    "message": "component, from_warehouse and quantity are required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            quantity = int(quantity)
            if quantity <= 0:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"success": False, "message": "Quantity must be a positive integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        component = get_object_or_404(
            Component, pk=component_id, company=request.user, is_active=True
        )
        from_warehouse = get_object_or_404(
            Warehouse, pk=from_warehouse_id, company=request.user
        )

        serial_numbers = []
        if hasattr(data, "getlist"):
            serial_numbers = [s for s in data.getlist("serial_numbers") if s]
        if len(serial_numbers) == 1 and "," in str(serial_numbers[0]):
            serial_numbers = [
                s.strip() for s in str(serial_numbers[0]).split(",") if s.strip()
            ]
        if not serial_numbers:
            single = data.get("serial_number")
            if single:
                serial_numbers = [
                    s.strip() for s in str(single).split(",") if s.strip()
                ]

        if serial_numbers and len(serial_numbers) != quantity:
            return Response(
                {
                    "success": False,
                    "message": (
                        f"Number of serials ({len(serial_numbers)}) "
                        f"must match quantity ({quantity})."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if serial_numbers:
            serials = list(
                ComponentSerial.objects.select_for_update().filter(
                    company=request.user,
                    component=component,
                    warehouse=from_warehouse,
                    serial_number__in=serial_numbers,
                    status=ComponentSerial.Status.AVAILABLE,
                    is_active=True,
                )
            )
            if len(serials) != len(set(serial_numbers)):
                found = {s.serial_number for s in serials}
                missing = set(serial_numbers) - found
                return Response(
                    {
                        "success": False,
                        "message": "Some serials are not AVAILABLE for issue.",
                        "missing_or_invalid_serials": list(missing),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            serials = list(
                ComponentSerial.objects.select_for_update()
                .filter(
                    company=request.user,
                    component=component,
                    warehouse=from_warehouse,
                    status=ComponentSerial.Status.AVAILABLE,
                    is_active=True,
                )
                .order_by("id")[:quantity]
            )
            if len(serials) < quantity:
                return Response(
                    {
                        "success": False,
                        "message": (
                            f"Not enough AVAILABLE serials. "
                            f"Found: {len(serials)}, requested: {quantity}."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        movement = ComponentStockMovement(
            company=request.user,
            component=component,
            movement_type=ComponentStockMovement.MovementType.STOCK_OUT,
            from_warehouse=from_warehouse,
            to_warehouse=None,
            quantity=quantity,
            transaction_date=transaction_date or timezone.now(),
            remarks=remarks,
        )
        movement.save()
        movement.refresh_from_db()

        for s in serials:
            s.status = ComponentSerial.Status.ISSUED
            s.stock_movement = movement

        ComponentSerial.objects.bulk_update(
            serials, ["status", "stock_movement", "updated_at"]
        )

        issued_serials = [
            {
                "id": s.id,
                "serial_number": s.serial_number,
                "status": s.status,
                "batch_number": s.batch_number,
            }
            for s in serials
        ]

        return Response(
            {
                "success": True,
                "message": f"Issued {quantity} units from {from_warehouse.name}.",
                "data": {
                    **ComponentStockMovementSerializer(
                        movement, context={"request": request}
                    ).data,
                    "issued_serials": issued_serials,
                    "serial_count": len(issued_serials),
                },
            },
            status=status.HTTP_201_CREATED,
        )


# ===================================================
#           RECENT WAREHOUSE TRANSACTIONS
# ===================================================
# class ComponentRecentTransactionsAPIView(BaseAPIView):

#     def get(self, request):
#         queryset = (
#             ComponentStockMovement.objects.filter(company=request.user)
#             .select_related(
#                 "component",
#                 "from_warehouse",
#                 "to_warehouse",
#                 "supplier",
#             )
#             .order_by("-transaction_date", "-id")
#         )

#         movement_type = request.query_params.get("movement_type")
#         if movement_type:
#             queryset = queryset.filter(movement_type__iexact=movement_type)

#         component = request.query_params.get("component")
#         if component:
#             queryset = queryset.filter(component_id=component)

#         warehouse = request.query_params.get("warehouse")
#         if warehouse:
#             queryset = queryset.filter(
#                 models.Q(from_warehouse_id=warehouse) | models.Q(to_warehouse_id=warehouse)
#             )

#         search = request.query_params.get("search")
#         if search:
#             queryset = queryset.filter(
#                 models.Q(component__component_name__icontains=search)
#                 | models.Q(component__component_code__icontains=search)
#                 | models.Q(batch_number__icontains=search)
#                 | models.Q(invoice_number__icontains=search)
#                 | models.Q(remarks__icontains=search)
#             )

#         limit = int(request.query_params.get("limit", 20))
#         queryset = queryset[:limit]

#         data = []
#         for mov in queryset:

#             if mov.movement_type == ComponentStockMovement.MovementType.STOCK_IN:
#                 from_text = mov.supplier.name if mov.supplier else "Supplier"
#             elif mov.from_warehouse:
#                 from_text = mov.from_warehouse.name
#             else:
#                 from_text = "—"

#             # Determine TO
#             if mov.to_warehouse:
#                 to_text = mov.to_warehouse.name
#             elif mov.movement_type == ComponentStockMovement.MovementType.STOCK_OUT:
#                 to_text = "Production / Issue"
#             else:
#                 to_text = "—"

#             status_map = {
#                 "STOCK_IN": "RECEIVED",
#                 "STOCK_OUT": "COMPLETED",
#                 "TRANSFER": "IN TRANSIT",
#                 "RETURN": "RETURNED",
#                 "ADJUSTMENT": "APPROVED",
#             }
#             status = status_map.get(mov.movement_type, mov.movement_type)

#             type_map = {
#                 "STOCK_IN": "INWARD",
#                 "STOCK_OUT": "ISSUE",
#                 "TRANSFER": "TRANSFER",
#                 "RETURN": "RETURN",
#                 "ADJUSTMENT": "ADJUSTMENT",
#             }
#             type_label = type_map.get(mov.movement_type, mov.movement_type)

#             data.append(
#                 {
#                     "id": mov.id,
#                     "date_time": mov.transaction_date,
#                     "type": type_label,
#                     "movement_type": mov.movement_type,
#                     "item": mov.component.component_code,
#                     "item_name": mov.component.component_name,
#                     "description": mov.component.component_name,
#                     "qty": mov.quantity,
#                     "unit": "NOS",
#                     "from": from_text,
#                     "to": to_text,
#                     "status": status,
#                     "batch_number": mov.batch_number,
#                     "invoice_number": mov.invoice_number,
#                     "remarks": mov.remarks,
#                 }
#             )

#         return Response(
#             {
#                 "success": True,
#                 "message": "Recent warehouse transactions retrieved successfully.",
#                 "count": len(data),
#                 "data": data,
#             },
#             status=status.HTTP_200_OK,
#         )
