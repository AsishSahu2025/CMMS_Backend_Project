from django.db import models, transaction
from django.db.models import Q
from django.http import HttpResponse, request
from django.utils import timezone
from openpyxl import Workbook, load_workbook
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import MultiPartParser, FormParser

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

        queryset = ComponentCategory.objects.filter(company=request.user)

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
        )

        category_name = category.name

        category.delete()

        return Response(
            {
                "success": True,
                "message": f"Component category '{category_name}' deleted successfully.",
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

        queryset = (
            Component.objects.filter(company=request.user)
            .select_related(
                "company",
                "category",
            )
            .prefetch_related(
                "documents",
                "warehouse_stocks",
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

        search = request.query_params.get("search")

        if search:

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

            ordering_fields = ordering.split(",")

            valid_ordering_fields = []

            for field in ordering_fields:

                field_name = field.lstrip("-")

                if field_name in allowed_ordering_fields:
                    valid_ordering_fields.append(field)

            if valid_ordering_fields:
                queryset = queryset.order_by(*valid_ordering_fields)

            else:
                queryset = queryset.order_by("component_name")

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
        )

        component_name = component.component_name

        component.delete()

        return Response(
            {
                "success": True,
                "message": f"Component '{component_name}' deleted successfully.",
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
            component__company=request.user
        ).select_related(
            "component",
        )

        component = request.query_params.get("component")

        if component:
            queryset = queryset.filter(component_id=component)

        document_type = request.query_params.get("document_type")

        if document_type:
            queryset = queryset.filter(document_type__iexact=document_type)

        is_active = request.query_params.get("is_active")

        if is_active is not None:

            if is_active.lower() == "true":
                queryset = queryset.filter(is_active=True)

            elif is_active.lower() == "false":
                queryset = queryset.filter(is_active=False)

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
                "message": "Component documents retrieved successfully.",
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
        )

        document.delete()

        return Response(
            {
                "success": True,
                "message": "Component document deleted successfully.",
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

    def get(self, request, pk):

        stock = get_object_or_404(
            ComponentWarehouseStock.objects.select_related(
                "component",
                "warehouse",
                "department",
                "rack",
                "shelf",
            ),
            pk=pk,
            component__company=request.user,
            warehouse__company=request.user,
        )

        serializer = ComponentWarehouseStockSerializer(
            stock,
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
        )

        stock.delete()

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

    @transaction.atomic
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
                "to_warehouse",
            )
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
                | Q(reference_number__icontains=search)
            )

        data = []

        for movement in movements:

            stock = ComponentWarehouseStock.objects.filter(
                component=movement.component,
                warehouse=movement.to_warehouse,
            ).first()

            data.append(
                {
                    "movement_id": movement.id,
                    "component": movement.component.id,
                    "component_name": movement.component.component_name,
                    "component_code": movement.component.component_code,
                    "warehouse": movement.to_warehouse.id,
                    "warehouse_name": movement.to_warehouse.name,
                    "quantity_received": movement.quantity,
                    "unit_of_measure": stock.unit_of_measure if stock else None,
                    "current_quantity": stock.quantity if stock else 0,
                    "available_quantity": (stock.available_quantity if stock else 0),
                    "batch_number": movement.batch_number,
                    "reference_number": movement.reference_number,
                    "transaction_date": movement.transaction_date,
                    "remarks": movement.remarks,
                }
            )

        return Response(
            {
                "success": True,
                "message": "Component stock-in records fetched successfully.",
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

    @transaction.atomic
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
            )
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
                | Q(batch_number__icontains=search)
                | Q(reference_number__icontains=search)
            )

        data = []

        for movement in movements:

            stock = ComponentWarehouseStock.objects.filter(
                component=movement.component,
                warehouse=movement.from_warehouse,
            ).first()

            data.append(
                {
                    "movement_id": movement.id,
                    "component": movement.component.id,
                    "component_name": movement.component.component_name,
                    "component_code": movement.component.component_code,
                    "warehouse": (
                        movement.from_warehouse.id if movement.from_warehouse else None
                    ),
                    "warehouse_name": (
                        movement.from_warehouse.name
                        if movement.from_warehouse
                        else None
                    ),
                    "quantity_issued": movement.quantity,
                    "unit_of_measure": stock.unit_of_measure if stock else None,
                    "current_quantity": stock.quantity if stock else 0,
                    "available_quantity": (stock.available_quantity if stock else 0),
                    "batch_number": movement.batch_number,
                    "reference_number": movement.reference_number,
                    "transaction_date": movement.transaction_date,
                    "remarks": movement.remarks,
                }
            )

        return Response(
            {
                "success": True,
                "message": "Component stock-out records fetched successfully.",
                "count": len(data),
                "data": data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT STOCK MOVEMENT LIST
# FILTER + SEARCH + DATE FILTER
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
            )
            .order_by("-transaction_date")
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

        reference_number = request.query_params.get("reference_number")

        if reference_number:
            queryset = queryset.filter(reference_number__icontains=reference_number)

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
                | models.Q(reference_number__icontains=search)
            )

        serializer = ComponentStockMovementSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Component stock movements retrieved successfully.",
                "data": serializer.data,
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
            "reference_number",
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
                    movement.reference_number,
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


class ComponentSerialListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serials = (
            ComponentSerial.objects.filter(company=request.user)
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

        component_id = request.query_params.get("component")
        warehouse_id = request.query_params.get("warehouse")
        serial_status = request.query_params.get("status")
        is_active = request.query_params.get("is_active")
        search = request.query_params.get("search")

        if component_id:
            serials = serials.filter(component_id=component_id)

        if warehouse_id:
            serials = serials.filter(warehouse_id=warehouse_id)

        if serial_status:
            valid_statuses = ComponentSerial.Status.values

            if serial_status not in valid_statuses:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid status.",
                        "valid_statuses": valid_statuses,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serials = serials.filter(status=serial_status)

        if is_active is not None:
            if is_active.lower() not in ["true", "false"]:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid is_active value. Use true or false.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            serials = serials.filter(is_active=is_active.lower() == "true")

        if search:
            serials = serials.filter(
                Q(serial_number__icontains=search)
                | Q(batch_number__icontains=search)
                | Q(component__component_name__icontains=search)
                | Q(component__component_code__icontains=search)
            )

        serializer = ComponentSerialSerializer(
            serials,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Component serials retrieved successfully.",
                "count": serials.count(),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )
