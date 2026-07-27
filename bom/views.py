from requests import Response
from rest_framework import generics, status

from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from organizations.authentication import CustomJWTAuthentication
from .models import BOM, BOMItem
from .serializers import BOMSerializer, BOMItemSerializer


# ===============================================================
#                   BASE AUTHENTICATED VIEW
# ===============================================================

class BaseAPIView:
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]


# ===============================================================
#                             BOM
# ===============================================================

class BOMCreateAPIView(BaseAPIView, generics.CreateAPIView):
    serializer_class = BOMSerializer
    queryset = BOM.objects.all()

    def perform_create(self, serializer):
        serializer.save(company=self.request.user)


class BOMListAPIView(BaseAPIView, generics.ListAPIView):
    serializer_class = BOMSerializer

    filter_backends = (
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    )

    filterset_fields = (
        "product",
        "status",
        "is_active",
    )

    search_fields = (
        "bom_code",
        "bom_name",
        "description",
        "product__product_name",
    )

    ordering_fields = (
        "bom_code",
        "bom_name",
        "version",
        "created_at",
    )

    ordering = ("-created_at",)

    def get_queryset(self):
        return (
            BOM.objects.filter(company=self.request.user)
            .select_related(
                "company",
                "product",
            )
        )


class BOMRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):
        return (
            BOM.objects.filter(company=self.request.user)
            .select_related(
                "company",
                "product",
            )
        )


class BOMUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):
        return (
            BOM.objects.filter(company=self.request.user)
            .select_related(
                "company",
                "product",
            )
        )


class BOMDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):
        return BOM.objects.filter(
            company=self.request.user
        )


# ===============================================================
#                          BOM ITEMS
# ===============================================================

class BOMItemCreateAPIView(BaseAPIView, generics.CreateAPIView):
    serializer_class = BOMItemSerializer
    queryset = BOMItem.objects.all()


class BOMItemListAPIView(BaseAPIView, generics.ListAPIView):
    serializer_class = BOMItemSerializer

    filter_backends = (
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    )

    filterset_fields = (
        "bom",
        "component",
        "unit",
    )

    search_fields = (
        "bom__bom_code",
        "component__component_name",
        "component__component_code",
        "part_number",
        "manufacturer",
        "supplier",
        "remarks",
    )

    ordering_fields = (
        "sequence",
        "quantity",
        "unit_cost",
    )

    ordering = ("sequence",)

    def get_queryset(self):
        return (
            BOMItem.objects.filter(
                bom__company=self.request.user
            )
            .select_related(
                "bom",
                "component",
                "bom__product",
            )
        )


class BOMItemRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = BOMItemSerializer

    def get_queryset(self):
        return (
            BOMItem.objects.filter(
                bom__company=self.request.user
            )
            .select_related(
                "bom",
                "component",
                "bom__product",
            )
        )


class BOMItemUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = BOMItemSerializer

    def get_queryset(self):
        return (
            BOMItem.objects.filter(
                bom__company=self.request.user
            )
            .select_related(
                "bom",
                "component",
                "bom__product",
            )
        )


class BOMItemDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = BOMItemSerializer

    def get_queryset(self):
        return BOMItem.objects.filter(
            bom__company=self.request.user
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