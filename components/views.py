from django.db import models, transaction

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404

from organizations.authentication import CustomJWTAuthentication

from .models import (
    ComponentCategory,
    Component,
)

from .serializers import (
    ComponentCategorySerializer,
    ComponentSerializer,
)

from bom.models import BOM
from bom.serializers import BOMSerializer

# ===============================================================
# BASE API VIEW
# ===============================================================


class BaseAPIView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]


# ===============================================================
#                 COMPONENT CATEGORY CREATE
# ===============================================================


class ComponentCategoryCreateAPIView(BaseAPIView):

    def post(self, request):

        serializer = ComponentCategorySerializer(data=request.data)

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
#      COMPONENT CATEGORY LIST - FILTER + SEARCH + ORDERING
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

        serializer = ComponentCategorySerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Component categories retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                 COMPONENT CATEGORY RETRIEVE
# ===============================================================


class ComponentCategoryRetrieveAPIView(BaseAPIView):

    def get(self, request, pk):

        category = get_object_or_404(
            ComponentCategory,
            pk=pk,
            company=request.user,
        )

        serializer = ComponentCategorySerializer(category)

        return Response(
            {
                "success": True,
                "message": "Component category retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                 COMPONENT CATEGORY UPDATE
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
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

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
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Component category updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                 COMPONENT CATEGORY DELETE
# ===============================================================


class ComponentCategoryDeleteAPIView(BaseAPIView):

    def delete(self, request, pk):

        category = get_object_or_404(
            ComponentCategory,
            pk=pk,
            company=request.user,
        )

        category_name = getattr(
            category,
            "name",
            str(category),
        )

        category.delete()

        return Response(
            {
                "success": True,
                "message": (
                    f"Component category '{category_name}' " "deleted successfully."
                ),
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#         COMPONENT CREATE - COMPONENT + BOM TRANSACTION
# ===============================================================


class ComponentCreateAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):

        serializer = ComponentSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        component = serializer.save(company=request.user)

        bom_name = request.data.get(
            "bom_name",
            f"{component.component_name} BOM",
        )

        bom = BOM.objects.create(
            company=request.user,
            component=component,
            bom_name=bom_name,
            part_number=request.data.get("part_number"),
            manufacturer=request.data.get("manufacturer"),
            quantity=request.data.get("quantity", 1),
            unit=request.data.get("unit", "NOS"),
            unit_cost=request.data.get("unit_cost", 0),
            supplier=request.data.get("supplier"),
            lead_time=request.data.get("lead_time"),
            remarks=request.data.get("remarks"),
            is_active=True,
        )

        response_data = serializer.data

        response_data["bom"] = {
            "id": bom.id,
            "bom_name": bom.bom_name,
            "part_number": bom.part_number,
            "manufacturer": bom.manufacturer,
            "quantity": bom.quantity,
            "unit": bom.unit,
            "unit_cost": bom.unit_cost,
            "total_cost": getattr(bom, "total_cost", None),
            "supplier": bom.supplier,
            "lead_time": bom.lead_time,
            "remarks": bom.remarks,
            "is_active": bom.is_active,
        }

        return Response(
            {
                "success": True,
                "message": "Component and BOM created successfully.",
                "data": response_data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
#        COMPONENT LIST - FILTER + SEARCH + ORDERING
# ===============================================================


class ComponentListAPIView(BaseAPIView):

    def get(self, request):

        queryset = Component.objects.filter(company=request.user).select_related(
            "company",
            "product",
            "category",
            "warehouse",
        )

        product = request.query_params.get("product")

        if product:
            queryset = queryset.filter(product_id=product)

        category = request.query_params.get("category")

        if category:
            queryset = queryset.filter(category_id=category)

        warehouse = request.query_params.get("warehouse")

        if warehouse:
            queryset = queryset.filter(warehouse_id=warehouse)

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
                | models.Q(responsible_engineer__icontains=search)
                | models.Q(description__icontains=search)
                | models.Q(warehouse__name__icontains=search)
                | models.Q(product__name__icontains=search)
                | models.Q(category__name__icontains=search)
            )

        ordering = request.query_params.get("ordering")

        allowed_ordering_fields = [
            "component_name",
            "priority",
            "status",
            "target_completion",
            "created_at",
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
#                     COMPONENT RETRIEVE
# ===============================================================


class ComponentRetrieveAPIView(BaseAPIView):

    def get(self, request, pk):

        component = get_object_or_404(
            Component.objects.select_related(
                "company",
                "product",
                "category",
                "warehouse",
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
#                     COMPONENT UPDATE
# ===============================================================


class ComponentUpdateAPIView(BaseAPIView):

    def put(self, request, pk):

        component = get_object_or_404(
            Component.objects.select_related(
                "company",
                "product",
                "category",
                "warehouse",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = ComponentSerializer(
            component,
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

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
            Component.objects.select_related(
                "company",
                "product",
                "category",
                "warehouse",
            ),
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

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Component updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                     COMPONENT DELETE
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
                "message": (f"Component '{component_name}' " "deleted successfully."),
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#           BOM LIST - FILTER + SEARCH + ORDERING
# ===============================================================


class BOMListAPIView(BaseAPIView):

    def get(self, request):

        queryset = BOM.objects.filter(company=request.user).select_related(
            "company",
            "component",
        )

        component = request.query_params.get("component")

        if component:
            queryset = queryset.filter(component_id=component)

        is_active = request.query_params.get("is_active")

        if is_active is not None:

            if is_active.lower() == "true":
                queryset = queryset.filter(is_active=True)

            elif is_active.lower() == "false":
                queryset = queryset.filter(is_active=False)

        search = request.query_params.get("search")

        if search:

            queryset = queryset.filter(
                models.Q(bom_name__icontains=search)
                | models.Q(part_number__icontains=search)
                | models.Q(manufacturer__icontains=search)
                | models.Q(supplier__icontains=search)
            )

        ordering = request.query_params.get("ordering")

        allowed_ordering_fields = [
            "bom_name",
            "quantity",
            "unit_cost",
            "created_at",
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

                queryset = queryset.order_by("bom_name")

        else:

            queryset = queryset.order_by("bom_name")

        serializer = BOMSerializer(
            queryset,
            many=True,
        )

        return Response(
            {
                "success": True,
                "message": "BOMs retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                       BOM RETRIEVE
# ===============================================================


class BOMRetrieveAPIView(BaseAPIView):

    def get(self, request, pk):

        bom = get_object_or_404(
            BOM.objects.select_related(
                "company",
                "component",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = BOMSerializer(bom)

        return Response(
            {
                "success": True,
                "message": "BOM retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                       BOM UPDATE
# ===============================================================


class BOMUpdateAPIView(BaseAPIView):

    def put(self, request, pk):

        bom = get_object_or_404(
            BOM.objects.select_related(
                "company",
                "component",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = BOMSerializer(
            bom,
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "BOM updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):

        bom = get_object_or_404(
            BOM.objects.select_related(
                "company",
                "component",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = BOMSerializer(
            bom,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "BOM updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                       BOM DELETE
# ===============================================================


class BOMDeleteAPIView(BaseAPIView):

    def delete(self, request, pk):

        bom = get_object_or_404(
            BOM,
            pk=pk,
            company=request.user,
        )

        bom_name = bom.bom_name

        bom.delete()

        return Response(
            {
                "success": True,
                "message": (f"BOM '{bom_name}' " "deleted successfully."),
            },
            status=status.HTTP_200_OK,
        )
