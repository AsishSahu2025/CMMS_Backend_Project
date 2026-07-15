from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from organizations.authentication import CustomJWTAuthentication

from .models import (
    ComponentCategory,
    Component,
    ComponentDocument,
)

from .serializers import (
    ComponentCategorySerializer,
    ComponentSerializer,
    ComponentDocumentSerializer,
)


# ===============================================================
#                   BASE AUTHENTICATED VIEW
# ===============================================================

class BaseAPIView:
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]


# ===============================================================
#                  COMPONENT CATEGORIES
# ===============================================================

class ComponentCategoryCreateAPIView(BaseAPIView, generics.CreateAPIView):
    queryset = ComponentCategory.objects.all()
    serializer_class = ComponentCategorySerializer

    def perform_create(self, serializer):
        serializer.save(company=self.request.user)


class ComponentCategoryListAPIView(BaseAPIView, generics.ListAPIView):
    serializer_class = ComponentCategorySerializer

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "is_active",
    ]

    search_fields = [
        "name",
        "code",
        "description",
    ]

    ordering_fields = [
        "name",
        "code",
        "created_at",
    ]

    ordering = ["name"]

    def get_queryset(self):
        return (
            ComponentCategory.objects.filter(company=self.request.user)
            .select_related("company")
        )


class ComponentCategoryRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = ComponentCategorySerializer

    def get_queryset(self):
        return (
            ComponentCategory.objects.filter(company=self.request.user)
            .select_related("company")
        )


class ComponentCategoryUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = ComponentCategorySerializer

    def get_queryset(self):
        return (
            ComponentCategory.objects.filter(company=self.request.user)
            .select_related("company")
        )


class ComponentCategoryDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = ComponentCategorySerializer

    def get_queryset(self):
        return ComponentCategory.objects.filter(company=self.request.user)


# ===============================================================
#                         COMPONENTS
# ===============================================================

class ComponentCreateAPIView(BaseAPIView, generics.CreateAPIView):
    queryset = Component.objects.all()
    serializer_class = ComponentSerializer

    def perform_create(self, serializer):
        serializer.save(company=self.request.user)


class ComponentListAPIView(BaseAPIView, generics.ListAPIView):
    serializer_class = ComponentSerializer

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "product",
        "category",
        "component_type",
        "priority",
        "status",
        "is_active",
    ]

    search_fields = [
        "component_name",
        "component_code",
        "manufacturer",
        "part_number",
        "remarks",
    ]

    ordering_fields = [
        "component_name",
        "component_code",
        "quantity",
        "priority",
        "status",
        "created_at",
    ]

    ordering = ["component_name"]

    def get_queryset(self):
        return (
            Component.objects.filter(company=self.request.user)
            .select_related(
                "company",
                "product",
                "category",
            )
        )


class ComponentRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = ComponentSerializer

    def get_queryset(self):
        return (
            Component.objects.filter(company=self.request.user)
            .select_related(
                "company",
                "product",
                "category",
            )
        )


class ComponentUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = ComponentSerializer

    def get_queryset(self):
        return (
            Component.objects.filter(company=self.request.user)
            .select_related(
                "company",
                "product",
                "category",
            )
        )


class ComponentDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = ComponentSerializer

    def get_queryset(self):
        return Component.objects.filter(company=self.request.user)


# ===============================================================
#                  COMPONENT DOCUMENTS
# ===============================================================

class ComponentDocumentCreateAPIView(BaseAPIView, generics.CreateAPIView):
    queryset = ComponentDocument.objects.all()
    serializer_class = ComponentDocumentSerializer

    def perform_create(self, serializer):
        serializer.save(company=self.request.user)


class ComponentDocumentListAPIView(BaseAPIView, generics.ListAPIView):
    serializer_class = ComponentDocumentSerializer

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "component",
        "document_type",
        "is_active",
    ]

    search_fields = [
        "document_name",
        "description",
        "version",
    ]

    ordering_fields = [
        "document_name",
        "version",
        "uploaded_at",
    ]

    ordering = ["-uploaded_at"]

    def get_queryset(self):
        return (
            ComponentDocument.objects.filter(company=self.request.user)
            .select_related(
                "company",
                "component",
            )
        )


class ComponentDocumentRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = ComponentDocumentSerializer

    def get_queryset(self):
        return (
            ComponentDocument.objects.filter(company=self.request.user)
            .select_related(
                "company",
                "component",
            )
        )


class ComponentDocumentUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = ComponentDocumentSerializer

    def get_queryset(self):
        return (
            ComponentDocument.objects.filter(company=self.request.user)
            .select_related(
                "company",
                "component",
            )
        )


class ComponentDocumentDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = ComponentDocumentSerializer

    def get_queryset(self):
        return ComponentDocument.objects.filter(company=self.request.user)