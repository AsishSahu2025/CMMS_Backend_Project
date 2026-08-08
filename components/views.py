from rest_framework.response import Response
from rest_framework import status
from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from organizations.authentication import CustomJWTAuthentication

from .models import (
    ComponentCategory,
    Component,
)
from .serializers import (
    ComponentCategorySerializer,
    ComponentSerializer,
)

from django.db import transaction
from bom.models import BOM, BOMItem


# ===============================================================
#                       BASE API VIEW
# ===============================================================
class BaseAPIView:
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]


# =========================================================================================================================
#                                                     COMPONENT CATEGORY
# =========================================================================================================================
# ===============================================================
#                       COMPONENT CATEGORY CREATE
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
                "message": "Component category cretaed successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
#                       COMPONENT CATEGORY LIST
# ===============================================================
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


# ===================================================================
#                    COMPONENT CATEGORY RETRIVE VIEW
# ===================================================================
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


# ================================================================
#                   COMPONENTS CATEGORY UPDATE VIEW
# ================================================================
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


# =================================================================
#                  COMPONENT CATEGORY DELETE VIEW
# =================================================================
class ComponentCategoryDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = ComponentCategorySerializer

    def get_queryset(self):
        return ComponentCategory.objects.filter(company=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        component_category_name = instance.component_category_name

        self.perform_destroy(instance)

        return Response(
            {
                "success": True,
                "message": f"Component category '{component_category_name}' deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ==========================================================================================================================
#                                                           COMPONENT
# ==========================================================================================================================


# ===============================================================
#                   COMPONENT5 CREATE VIEW
# ===============================================================
class ComponentCreateAPIView(BaseAPIView, generics.CreateAPIView):
    serializer_class = ComponentSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):

        # ==========================================================
        # 1. Validate Component Data
        # ==========================================================

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # ==========================================================
        # 2. Create Component
        # ==========================================================

        component = serializer.save(company=request.user)

        # ==========================================================
        # 3. BOM Configuration
        # ==========================================================

        create_bom = request.data.get("create_bom", False)
        bom_id = request.data.get("bom_id")

        bom = None

        # Convert create_bom to boolean
        create_bom = (
            str(create_bom).lower() == "true"
            if isinstance(create_bom, str)
            else bool(create_bom)
        )

        # ==========================================================
        # 4. If BOM Operation is Requested
        # ==========================================================

        if create_bom:

            # ------------------------------------------------------
            # CASE 1:
            # Add Component to Existing BOM
            # ------------------------------------------------------

            if bom_id:

                try:
                    bom = BOM.objects.get(
                        id=bom_id,
                        company=request.user,
                    )

                except BOM.DoesNotExist:
                    return Response(
                        {"success": False, "message": "BOM not found."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                # Make sure BOM product matches Component product
                if bom.product_id != component.product_id:

                    return Response(
                        {
                            "success": False,
                            "message": (
                                "The selected BOM does not belong "
                                "to the selected product."
                            ),
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            # ------------------------------------------------------
            # CASE 2:
            # Create New BOM / Get BOM By Product + Version
            # ------------------------------------------------------

            else:

                bom_version = request.data.get("bom_version", "1.0")

                bom_name = request.data.get("bom_name", f"{component.product.name} BOM")

                bom, created = BOM.objects.get_or_create(
                    company=request.user,
                    product=component.product,
                    version=bom_version,
                    defaults={
                        "bom_name": bom_name,
                        "status": "DRAFT",
                        "is_active": True,
                    },
                )

            # ======================================================
            # 5. Check Duplicate BOM Item
            # ======================================================

            if BOMItem.objects.filter(bom=bom, component=component).exists():

                return Response(
                    {
                        "success": False,
                        "message": (
                            "This component already exists " "in the selected BOM."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # ======================================================
            # 6. Create BOM Item
            # ======================================================

            BOMItem.objects.create(
                bom=bom,
                component=component,
                part_name=request.data.get("part_name", component.component_name),
                part_number=request.data.get("part_number"),
                manufacturer=request.data.get("manufacturer"),
                quantity=request.data.get("quantity", 1),
                unit=request.data.get("unit", "NOS"),
                unit_cost=request.data.get("unit_cost", 0),
                supplier=request.data.get("supplier"),
                lead_time=request.data.get("lead_time"),
                remarks=request.data.get("remarks"),
            )

        # ==========================================================
        # 7. Prepare Response
        # ==========================================================

        response_data = serializer.data

        if bom:

            response_data["bom_id"] = bom.id
            response_data["bom_name"] = bom.bom_name
            response_data["bom_version"] = bom.version

        # ==========================================================
        # 8. Final Response
        # ==========================================================

        return Response(
            {
                "success": True,
                "message": "Component created successfully.",
                "data": response_data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===========================================================
#                  COMPONENTS LIST VIEW
# ===========================================================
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
        "remarks",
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


# ===================================================================
#                    COMPONENT RETRIVE VIEW
# ===================================================================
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


# ================================================================
#                   COMPONENTS UPDATE VIEW
# ================================================================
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


# =================================================================
#                   COMPONENT DELETE VIEW
# =================================================================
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
                "message": f"Component '{component_name}' deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )
