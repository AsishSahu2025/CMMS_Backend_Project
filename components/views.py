from rest_framework.response import Response
from rest_framework import status
from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction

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


class BaseAPIView:
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]


# ===============================================================
# COMPONENT CATEGORY
# ===============================================================


class ComponentCategoryCreateAPIView(BaseAPIView, generics.CreateAPIView):
    serializer_class = ComponentCategorySerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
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


class ComponentCategoryListAPIView(BaseAPIView, generics.ListAPIView):
    serializer_class = ComponentCategorySerializer

    filter_backends = (
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    )

    filterset_fields = ("is_active",)

    search_fields = (
        "name",
        "code",
        "description",
    )

    ordering_fields = (
        "name",
        "code",
        "created_at",
    )

    ordering = ("name",)

    def get_queryset(self):
        return ComponentCategory.objects.filter(company=self.request.user)


class ComponentCategoryRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = ComponentCategorySerializer

    def get_queryset(self):
        return ComponentCategory.objects.filter(company=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)

        return Response(
            {
                "success": True,
                "message": "Component category retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ComponentCategoryUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = ComponentCategorySerializer

    def get_queryset(self):
        return ComponentCategory.objects.filter(company=self.request.user)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)

        instance = self.get_object()

        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial,
        )

        serializer.is_valid(raise_exception=True)

        self.perform_update(serializer)

        return Response(
            {
                "success": True,
                "message": "Component category updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ComponentCategoryDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = ComponentCategorySerializer

    def get_queryset(self):
        return ComponentCategory.objects.filter(company=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        category_name = getattr(
            instance,
            "name",
            str(instance),
        )

        self.perform_destroy(instance)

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
# COMPONENT CREATE
# ===============================================================


class ComponentCreateAPIView(BaseAPIView, generics.CreateAPIView):
    serializer_class = ComponentSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):

        # =======================================================
        # 1. Validate Component
        # =======================================================

        serializer = self.get_serializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        # =======================================================
        # 2. Create Component
        # =======================================================

        component = serializer.save(company=request.user)

        # =======================================================
        # 3. Create BOM Automatically
        # =======================================================

        bom_name = request.data.get("bom_name", f"{component.component_name} BOM")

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

        # =======================================================
        # 4. Prepare Response
        # =======================================================

        response_data = serializer.data

        response_data["bom"] = {
            "id": bom.id,
            "bom_name": bom.bom_name,
            "part_number": bom.part_number,
            "manufacturer": bom.manufacturer,
            "quantity": bom.quantity,
            "unit": bom.unit,
            "unit_cost": bom.unit_cost,
            "supplier": bom.supplier,
            "lead_time": bom.lead_time,
            "remarks": bom.remarks,
            "is_active": bom.is_active,
        }

        # =======================================================
        # 5. Final Response
        # =======================================================

        return Response(
            {
                "success": True,
                "message": ("Component and BOM created successfully."),
                "data": response_data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
# COMPONENT LIST
# ===============================================================


class ComponentListAPIView(BaseAPIView, generics.ListAPIView):
    serializer_class = ComponentSerializer

    filter_backends = (
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    )

    filterset_fields = (
        "product",
        "category",
        "priority",
        "status",
        "is_active",
    )

    search_fields = (
        "component_name",
        "responsible_engineer",
        "description",
    )

    ordering_fields = (
        "component_name",
        "priority",
        "status",
        "target_completion",
        "created_at",
    )

    ordering = ("component_name",)

    def get_queryset(self):
        return Component.objects.filter(company=self.request.user).select_related(
            "company",
            "product",
            "category",
        )


# ===============================================================
#                       COMPONENT RETRIEVE
# ===============================================================


class ComponentRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = ComponentSerializer

    def get_queryset(self):
        return Component.objects.filter(company=self.request.user).select_related(
            "company",
            "product",
            "category",
        )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()

        serializer = self.get_serializer(instance)

        return Response(
            {
                "success": True,
                "message": "Component retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                       COMPONENT UPDATE
# ===============================================================


class ComponentUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = ComponentSerializer

    def get_queryset(self):
        return Component.objects.filter(company=self.request.user).select_related(
            "company",
            "product",
            "category",
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)

        instance = self.get_object()

        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial,
        )

        serializer.is_valid(raise_exception=True)

        self.perform_update(serializer)

        return Response(
            {
                "success": True,
                "message": "Component updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                       COMPONENT DELETE
# ===============================================================


class ComponentDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = ComponentSerializer

    def get_queryset(self):
        return Component.objects.filter(company=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        component_name = instance.component_name

        self.perform_destroy(instance)

        return Response(
            {
                "success": True,
                "message": (f"Component '{component_name}' " "deleted successfully."),
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                       BOM LIST
# ===============================================================


class BOMListAPIView(BaseAPIView, generics.ListAPIView):
    serializer_class = BOMSerializer

    filter_backends = (
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    )

    filterset_fields = (
        "component",
        "is_active",
    )

    search_fields = (
        "bom_name",
        "part_number",
        "manufacturer",
        "supplier",
    )

    ordering_fields = (
        "bom_name",
        "quantity",
        "unit_cost",
        "created_at",
    )

    ordering = ("bom_name",)

    def get_queryset(self):
        return BOM.objects.filter(company=self.request.user).select_related(
            "company",
            "component",
        )


# ===============================================================
#                       BOM RETRIEVE
# ===============================================================


class BOMRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):
        return BOM.objects.filter(company=self.request.user).select_related(
            "company",
            "component",
        )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()

        serializer = self.get_serializer(instance)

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


class BOMUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):
        return BOM.objects.filter(company=self.request.user).select_related(
            "company",
            "component",
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)

        instance = self.get_object()

        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial,
        )

        serializer.is_valid(raise_exception=True)

        self.perform_update(serializer)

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


class BOMDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):
        return BOM.objects.filter(company=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        bom_name = instance.bom_name

        self.perform_destroy(instance)

        return Response(
            {
                "success": True,
                "message": (f"BOM '{bom_name}' " "deleted successfully."),
            },
            status=status.HTTP_200_OK,
        )
