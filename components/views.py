from django.db import models, transaction
from django.utils import timezone

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import MultiPartParser, FormParser

from organizations.authentication import CustomJWTAuthentication
from warehouses.models import Warehouse

from .models import (
    ComponentCategory,
    Component,
    ComponentDocument,
    ComponentWarehouseStock,
    ComponentStockMovement,
)

from .serializers import (
    ComponentCategorySerializer,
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

    def post(self, request):

        serializer = ComponentSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Component created successfully.",
                "data": serializer.data,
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

        priority = request.query_params.get("priority")

        if priority:
            queryset = queryset.filter(priority__iexact=priority)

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
            "priority",
            "status",
            "target_completion",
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

    def put(self, request, pk):

        component = get_object_or_404(
            Component,
            pk=pk,
            company=request.user,
        )

        serializer = ComponentSerializer(
            component,
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Component updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):

        component = get_object_or_404(
            Component,
            pk=pk,
            company=request.user,
        )

        serializer = ComponentSerializer(
            component,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Component updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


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
                | models.Q(description__icontains=search)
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

    def post(self, request):

        serializer = ComponentWarehouseStockSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        component = serializer.validated_data.get("component")
        warehouse = serializer.validated_data.get("warehouse")

        if component.company_id != request.user.id:

            return Response(
                {
                    "success": False,
                    "message": "Component does not belong to your company.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if warehouse.company_id != request.user.id:

            return Response(
                {
                    "success": False,
                    "message": "Warehouse does not belong to your company.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        stock = serializer.save()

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
# COMPONENT WAREHOUSE STOCK LIST
# FILTER + SEARCH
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
    def post(self, request):

        component_id = request.data.get("component")
        warehouse_id = request.data.get("warehouse")
        quantity = request.data.get("quantity")
        unit = request.data.get("unit")
        transaction_date = request.data.get("transaction_date")
        remarks = request.data.get("remarks")

        if not component_id:
            return Response(
                {
                    "success": False,
                    "message": "Component is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not warehouse_id:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            return Response(
                {
                    "success": False,
                    "message": "Quantity must be a valid number.",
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

        component = get_object_or_404(
            Component,
            pk=component_id,
            company=request.user,
        )

        warehouse = get_object_or_404(
            Warehouse,
            pk=warehouse_id,
            company=request.user,
        )

        (
            stock,
            created,
        ) = ComponentWarehouseStock.objects.select_for_update().get_or_create(
            component=component,
            warehouse=warehouse,
            defaults={
                "quantity": 0,
                "reserved_quantity": 0,
            },
        )

        stock.quantity += quantity
        stock.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )

        if not transaction_date:
            transaction_date = timezone.now()

        movement = ComponentStockMovement.objects.create(
            company=request.user,
            component=component,
            movement_type=ComponentStockMovement.MovementType.STOCK_IN,
            to_warehouse=warehouse,
            quantity=quantity,
            unit=unit or component.unit_of_measure,
            transaction_date=transaction_date,
            remarks=remarks,
        )

        return Response(
            {
                "success": True,
                "message": "Component stock received successfully.",
                "data": {
                    "movement_id": movement.id,
                    "component": component.id,
                    "component_name": component.component_name,
                    "component_code": component.component_code,
                    "warehouse": warehouse.id,
                    "warehouse_name": warehouse.name,
                    "quantity_received": quantity,
                    "current_quantity": stock.quantity,
                    "available_quantity": stock.available_quantity,
                    "unit": movement.unit,
                    "batch_number": movement.batch_number,
                    "reference_number": movement.reference_number,
                    "transaction_date": movement.transaction_date,
                },
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
# COMPONENT STOCK OUT
# ONE WAREHOUSE
# ===============================================================


class ComponentStockOutAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):

        component_id = request.data.get("component")
        warehouse_id = request.data.get("warehouse")
        quantity = request.data.get("quantity")
        unit = request.data.get("unit")
        transaction_date = request.data.get("transaction_date")
        remarks = request.data.get("remarks")

        if not component_id:
            return Response(
                {
                    "success": False,
                    "message": "Component is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not warehouse_id:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            return Response(
                {
                    "success": False,
                    "message": "Quantity must be a valid number.",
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

        component = get_object_or_404(
            Component,
            pk=component_id,
            company=request.user,
        )

        warehouse = get_object_or_404(
            Warehouse,
            pk=warehouse_id,
            company=request.user,
        )

        stock = (
            ComponentWarehouseStock.objects.select_for_update()
            .filter(
                component=component,
                warehouse=warehouse,
            )
            .first()
        )

        if not stock:
            return Response(
                {
                    "success": False,
                    "message": "Component stock does not exist in the selected warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if stock.available_quantity < quantity:
            return Response(
                {
                    "success": False,
                    "message": "Insufficient available component stock.",
                    "available_quantity": stock.available_quantity,
                    "requested_quantity": quantity,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        stock.quantity -= quantity

        stock.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )

        if not transaction_date:
            transaction_date = timezone.now()

        movement = ComponentStockMovement.objects.create(
            company=request.user,
            component=component,
            movement_type=ComponentStockMovement.MovementType.STOCK_OUT,
            from_warehouse=warehouse,
            quantity=quantity,
            unit=unit or component.unit_of_measure,
            transaction_date=transaction_date,
            remarks=remarks,
        )

        return Response(
            {
                "success": True,
                "message": "Component stock issued successfully.",
                "data": {
                    "movement_id": movement.id,
                    "component": component.id,
                    "component_name": component.component_name,
                    "component_code": component.component_code,
                    "warehouse": warehouse.id,
                    "warehouse_name": warehouse.name,
                    "quantity_issued": quantity,
                    "current_quantity": stock.quantity,
                    "available_quantity": stock.available_quantity,
                    "unit": movement.unit,
                    "batch_number": movement.batch_number,
                    "reference_number": movement.reference_number,
                    "transaction_date": movement.transaction_date,
                },
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
# COMPONENT STOCK RETURN
# ONE WAREHOUSE
# ===============================================================


class ComponentStockReturnAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):

        component_id = request.data.get("component")
        warehouse_id = request.data.get("warehouse")
        quantity = request.data.get("quantity")
        unit = request.data.get("unit")
        transaction_date = request.data.get("transaction_date")
        remarks = request.data.get("remarks")

        if not component_id:
            return Response(
                {
                    "success": False,
                    "message": "Component is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not warehouse_id:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            return Response(
                {
                    "success": False,
                    "message": "Quantity must be a valid number.",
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

        component = get_object_or_404(
            Component,
            pk=component_id,
            company=request.user,
        )

        warehouse = get_object_or_404(
            Warehouse,
            pk=warehouse_id,
            company=request.user,
        )

        (
            stock,
            created,
        ) = ComponentWarehouseStock.objects.select_for_update().get_or_create(
            component=component,
            warehouse=warehouse,
            defaults={
                "quantity": 0,
                "reserved_quantity": 0,
            },
        )

        stock.quantity += quantity

        stock.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )

        if not transaction_date:
            transaction_date = timezone.now()

        movement = ComponentStockMovement.objects.create(
            company=request.user,
            component=component,
            movement_type=ComponentStockMovement.MovementType.RETURN,
            to_warehouse=warehouse,
            quantity=quantity,
            unit=unit or component.unit_of_measure,
            transaction_date=transaction_date,
            remarks=remarks,
        )

        return Response(
            {
                "success": True,
                "message": "Component stock returned successfully.",
                "data": {
                    "movement_id": movement.id,
                    "component": component.id,
                    "component_name": component.component_name,
                    "component_code": component.component_code,
                    "warehouse": warehouse.id,
                    "warehouse_name": warehouse.name,
                    "quantity_returned": quantity,
                    "current_quantity": stock.quantity,
                    "available_quantity": stock.available_quantity,
                    "unit": movement.unit,
                    "batch_number": movement.batch_number,
                    "reference_number": movement.reference_number,
                    "transaction_date": movement.transaction_date,
                },
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
# COMPONENT STOCK TRANSFER
# TWO WAREHOUSES
# ===============================================================


class ComponentStockTransferAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):

        component_id = request.data.get("component")
        from_warehouse_id = request.data.get("from_warehouse")
        to_warehouse_id = request.data.get("to_warehouse")
        quantity = request.data.get("quantity")
        unit = request.data.get("unit")
        transaction_date = request.data.get("transaction_date")
        remarks = request.data.get("remarks")

        if not component_id:
            return Response(
                {
                    "success": False,
                    "message": "Component is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not from_warehouse_id:
            return Response(
                {
                    "success": False,
                    "message": "Source warehouse is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not to_warehouse_id:
            return Response(
                {
                    "success": False,
                    "message": "Destination warehouse is required.",
                },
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

        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            return Response(
                {
                    "success": False,
                    "message": "Quantity must be a valid number.",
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

        component = get_object_or_404(
            Component,
            pk=component_id,
            company=request.user,
        )

        from_warehouse = get_object_or_404(
            Warehouse,
            pk=from_warehouse_id,
            company=request.user,
        )

        to_warehouse = get_object_or_404(
            Warehouse,
            pk=to_warehouse_id,
            company=request.user,
        )

        source_stock = (
            ComponentWarehouseStock.objects.select_for_update()
            .filter(
                component=component,
                warehouse=from_warehouse,
            )
            .first()
        )

        if not source_stock:
            return Response(
                {
                    "success": False,
                    "message": "Component stock does not exist in the source warehouse.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if source_stock.available_quantity < quantity:
            return Response(
                {
                    "success": False,
                    "message": "Insufficient available component stock.",
                    "available_quantity": source_stock.available_quantity,
                    "requested_quantity": quantity,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        destination_stock = (
            ComponentWarehouseStock.objects.select_for_update()
            .filter(
                component=component,
                warehouse=to_warehouse,
            )
            .first()
        )

        if not destination_stock:

            destination_stock = ComponentWarehouseStock.objects.create(
                component=component,
                warehouse=to_warehouse,
                quantity=0,
                reserved_quantity=0,
            )

        source_stock.quantity -= quantity

        source_stock.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )

        destination_stock.quantity += quantity

        destination_stock.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )

        if not transaction_date:
            transaction_date = timezone.now()

        movement = ComponentStockMovement.objects.create(
            company=request.user,
            component=component,
            movement_type=ComponentStockMovement.MovementType.TRANSFER,
            from_warehouse=from_warehouse,
            to_warehouse=to_warehouse,
            quantity=quantity,
            unit=unit or component.unit_of_measure,
            transaction_date=transaction_date,
            remarks=remarks,
        )

        return Response(
            {
                "success": True,
                "message": "Component stock transferred successfully.",
                "data": {
                    "movement_id": movement.id,
                    "component": component.id,
                    "component_name": component.component_name,
                    "component_code": component.component_code,
                    "from_warehouse": from_warehouse.id,
                    "from_warehouse_name": from_warehouse.name,
                    "to_warehouse": to_warehouse.id,
                    "to_warehouse_name": to_warehouse.name,
                    "quantity": quantity,
                    "unit": movement.unit,
                    "source_current_quantity": source_stock.quantity,
                    "source_available_quantity": source_stock.available_quantity,
                    "destination_current_quantity": destination_stock.quantity,
                    "destination_available_quantity": destination_stock.available_quantity,
                    "batch_number": movement.batch_number,
                    "reference_number": movement.reference_number,
                    "transaction_date": movement.transaction_date,
                },
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# COMPONENT STOCK ADJUSTMENT
# ONE WAREHOUSE
# ===============================================================


class ComponentStockAdjustmentAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):

        component_id = request.data.get("component")
        warehouse_id = request.data.get("warehouse")
        quantity = request.data.get("quantity")
        adjustment_type = request.data.get("adjustment_type")
        unit = request.data.get("unit")
        transaction_date = request.data.get("transaction_date")
        remarks = request.data.get("remarks")

        if not component_id:
            return Response(
                {
                    "success": False,
                    "message": "Component is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not warehouse_id:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if adjustment_type not in ["INCREASE", "DECREASE"]:
            return Response(
                {
                    "success": False,
                    "message": "Adjustment type must be INCREASE or DECREASE.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            return Response(
                {
                    "success": False,
                    "message": "Quantity must be a valid number.",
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

        component = get_object_or_404(
            Component,
            pk=component_id,
            company=request.user,
        )

        warehouse = get_object_or_404(
            Warehouse,
            pk=warehouse_id,
            company=request.user,
        )

        stock = (
            ComponentWarehouseStock.objects.select_for_update()
            .filter(
                component=component,
                warehouse=warehouse,
            )
            .first()
        )

        if not stock:
            if adjustment_type == "DECREASE":
                return Response(
                    {
                        "success": False,
                        "message": "Component stock does not exist in the selected warehouse.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            stock = ComponentWarehouseStock.objects.create(
                component=component,
                warehouse=warehouse,
                quantity=0,
                reserved_quantity=0,
            )

        if adjustment_type == "DECREASE":

            if stock.available_quantity < quantity:
                return Response(
                    {
                        "success": False,
                        "message": "Insufficient available stock for adjustment.",
                        "available_quantity": stock.available_quantity,
                        "requested_quantity": quantity,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            stock.quantity -= quantity

        else:

            stock.quantity += quantity

        stock.save(
            update_fields=[
                "quantity",
                "updated_at",
            ]
        )

        if not transaction_date:
            transaction_date = timezone.now()

        movement = ComponentStockMovement.objects.create(
            company=request.user,
            component=component,
            movement_type=ComponentStockMovement.MovementType.ADJUSTMENT,
            to_warehouse=warehouse if adjustment_type == "INCREASE" else None,
            from_warehouse=warehouse if adjustment_type == "DECREASE" else None,
            quantity=quantity,
            unit=unit or component.unit_of_measure,
            transaction_date=transaction_date,
            remarks=remarks,
        )

        return Response(
            {
                "success": True,
                "message": "Component stock adjusted successfully.",
                "data": {
                    "movement_id": movement.id,
                    "component": component.id,
                    "component_name": component.component_name,
                    "component_code": component.component_code,
                    "warehouse": warehouse.id,
                    "warehouse_name": warehouse.name,
                    "adjustment_type": adjustment_type,
                    "quantity": quantity,
                    "current_quantity": stock.quantity,
                    "available_quantity": stock.available_quantity,
                    "unit": movement.unit,
                    "batch_number": movement.batch_number,
                    "reference_number": movement.reference_number,
                    "transaction_date": movement.transaction_date,
                },
            },
            status=status.HTTP_201_CREATED,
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
