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


# ===============================================================
#                       BASE API VIEW
# ===============================================================

class BaseAPIView:
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]


# ===============================================================
#                       COMPONENT CATEGORY
# ===============================================================

class ComponentCategoryCreateAPIView(BaseAPIView, generics.CreateAPIView):
    serializer_class = ComponentCategorySerializer

    def perform_create(self, serializer):
        serializer.save(company=self.request.user)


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


class ComponentCategoryRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = ComponentCategorySerializer

    def get_queryset(self):
        return ComponentCategory.objects.filter(
            company=self.request.user
        )


class ComponentCategoryUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = ComponentCategorySerializer

    def get_queryset(self):
        return ComponentCategory.objects.filter(
            company=self.request.user
        )


class ComponentCategoryDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = ComponentCategorySerializer

    def get_queryset(self):
        return ComponentCategory.objects.filter(
            company=self.request.user
        )


# ===============================================================
#                           COMPONENT
# ===============================================================

class ComponentCreateAPIView(BaseAPIView, generics.CreateAPIView):
    serializer_class = ComponentSerializer

    def perform_create(self, serializer):
        serializer.save(company=self.request.user)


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


class ComponentDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = ComponentSerializer

    def get_queryset(self):
        return Component.objects.filter(
            company=self.request.user
        )
