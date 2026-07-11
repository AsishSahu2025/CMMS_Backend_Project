from rest_framework import generics
from .models import ComponentCategory, Component, ComponentDocument
from .serializers import ComponentCategorySerializer, ComponentDocumentSerializer, ComponentSerializer
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, filters

# ===============================================================
#                       COMPONENT CATEGORIES
# ===============================================================
class ComponentCategoryCreateAPIView(generics.CreateAPIView):
    queryset = ComponentCategory.objects.all()
    serializer_class = ComponentCategorySerializer

class ComponentCategoryListAPIView(generics.ListAPIView):
    queryset = ComponentCategory.objects.all()
    serializer_class = ComponentCategorySerializer

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "company",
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

class ComponentCategoryRetrieveAPIView(generics.RetrieveAPIView):
    queryset = ComponentCategory.objects.all()
    serializer_class = ComponentCategorySerializer

class ComponentCategoryUpdateAPIView(generics.UpdateAPIView):
    queryset = ComponentCategory.objects.all()
    serializer_class = ComponentCategorySerializer

class ComponentCategoryDeleteAPIView(generics.DestroyAPIView):
    queryset = ComponentCategory.objects.all()
    serializer_class = ComponentCategorySerializer

# ===============================================================
#                           COMPONENTS
# ===============================================================

class ComponentCreateAPIView(generics.CreateAPIView):
    queryset = Component.objects.all()
    serializer_class = ComponentSerializer

class ComponentListAPIView(generics.ListAPIView):
    queryset = Component.objects.all()
    serializer_class = ComponentSerializer

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "company",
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

class ComponentRetrieveAPIView(generics.RetrieveAPIView):
    queryset = Component.objects.all()
    serializer_class = ComponentSerializer

class ComponentUpdateAPIView(generics.UpdateAPIView):
    queryset = Component.objects.all()
    serializer_class = ComponentSerializer

class ComponentDeleteAPIView(generics.DestroyAPIView):
    queryset = Component.objects.all()
    serializer_class = ComponentSerializer

# ===============================================================
#                       COMPONENT DOCUMENTS
# ===============================================================
class ComponentDocumentCreateAPIView(generics.CreateAPIView):
    queryset = ComponentDocument.objects.all()
    serializer_class = ComponentDocumentSerializer

class ComponentDocumentListAPIView(generics.ListAPIView):
    queryset = ComponentDocument.objects.all()
    serializer_class = ComponentDocumentSerializer

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "company",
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

class ComponentDocumentRetrieveAPIView(generics.RetrieveAPIView):
    queryset = ComponentDocument.objects.all()
    serializer_class = ComponentDocumentSerializer

class ComponentDocumentUpdateAPIView(generics.UpdateAPIView):
    queryset = ComponentDocument.objects.all()
    serializer_class = ComponentDocumentSerializer

class ComponentDocumentDeleteAPIView(generics.DestroyAPIView):
    queryset = ComponentDocument.objects.all()
    serializer_class = ComponentDocumentSerializer