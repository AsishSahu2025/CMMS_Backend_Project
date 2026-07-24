from rest_framework.response import Response
from rest_framework import status
from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from organizations.authentication import CustomJWTAuthentication

from .models import (ComponentCategory,Component,)
from .serializers import (ComponentCategorySerializer,ComponentSerializer,)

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

    filterset_fields = (
        "is_active",
    )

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
        return ComponentCategory.objects.filter(
            company=self.request.user
        )

# ===================================================================
#                    COMPONENT CATEGORY RETRIVE VIEW
# ===================================================================
class ComponentCategoryRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = ComponentCategorySerializer

    def get_queryset(self):
        return ComponentCategory.objects.filter(
            company=self.request.user
        )
    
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
        return ComponentCategory.objects.filter(
            company=self.request.user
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
        return ComponentCategory.objects.filter(
            company=self.request.user
        )
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        component_category_name = instance.component_category_name

        self.perform_destroy(instance)

        return Response(
            {
                "success": True,
                "message": f"Component category '{component_category_name}' deleted successfully."
            },
            status=status.HTTP_200_OK
        )

# ==========================================================================================================================
#                                                           COMPONENT
# ==========================================================================================================================

# ===============================================================
#                   COMPONENT5 CREATE VIEW
# ===============================================================
class ComponentCreateAPIView(BaseAPIView, generics.CreateAPIView):
    serializer_class = ComponentSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Document uploaded successfully.",
                "data": serializer.data,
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
        "component_type",
        "priority",
        "status",
        "is_active",
    )

    search_fields = (
        "component_name",
        "component_code",
        "responsible_engineer",
        "remarks",
    )

    ordering_fields = (
        "component_name",
        "component_code",
        "priority",
        "status",
        "target_completion",
        "created_at",
    )

    ordering = ("component_name",)

    def get_queryset(self):
        return Component.objects.filter(
            company=self.request.user
        ).select_related(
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
        return Component.objects.filter(
            company=self.request.user
        ).select_related(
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
        return Component.objects.filter(
            company=self.request.user
        ).select_related(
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
        return Component.objects.filter(
            company=self.request.user
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        component_name = instance.component_name

        self.perform_destroy(instance)

        return Response(
            {
                "success": True,
                "message": f"Component '{component_name}' deleted successfully."
            },
            status=status.HTTP_200_OK
        )
    