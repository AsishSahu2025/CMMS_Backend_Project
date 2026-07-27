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

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "BOM created successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )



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


class BOMDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):
        return BOM.objects.filter(
            company=self.request.user
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        bom_name = instance.bom_name
    
        self.perform_destroy(instance)
    
        return Response(
            {
                "success": True,
                "message": f"BOM '{bom_name}' deleted successfully."
            },
            status=status.HTTP_200_OK
        )   

# =================================================================================================================
#                                                   BOM ITEMS
# =================================================================================================================

class BOMItemCreateAPIView(BaseAPIView, generics.CreateAPIView):
    serializer_class = BOMItemSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "BOM items created successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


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

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)

        return Response(
            {
                "success": True,
                "message": "BOM items retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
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
                "message": "BOM items updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class BOMItemDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = BOMItemSerializer

    def get_queryset(self):
        return BOMItem.objects.filter(
            bom__company=self.request.user
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        bom_item_name = instance.bom_item_name
    
        self.perform_destroy(instance)
    
        return Response(
            {
                "success": True,
                "message": f"BOM '{bom_item_name}' deleted successfully."
            },
            status=status.HTTP_200_OK
        )   