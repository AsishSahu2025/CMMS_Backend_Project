from django.http import HttpResponse, response
from rest_framework.response import Response
from rest_framework import status

from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from organizations.authentication import CustomJWTAuthentication
from .models import BOM, BOMItem
from .serializers import BOMSerializer, BOMItemSerializer

from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet

from rest_framework.views import APIView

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


# ===============================================================
#                            BOM LIST
# ===============================================================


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
        "bom_name",
        "product__name",
    )

    ordering_fields = (
        "bom_name",
        "version",
        "created_at",
    )

    ordering = ("-created_at",)

    def get_queryset(self):
        queryset = BOM.objects.filter(company=self.request.user).select_related(
            "company",
            "product",
        )

        # Product-wise BOM filtering
        product_id = self.request.query_params.get("product")

        if product_id:
            queryset = queryset.filter(product_id=product_id)

        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        product_id = request.query_params.get("product")

        if product_id:
            message = "BOM list retrieved successfully for the selected product."
        else:
            message = "BOM list retrieved successfully."

        return Response(
            {
                "success": True,
                "message": message,
                "product_id": product_id,
                "count": queryset.count(),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                           BOM RETRIEVE
# ===============================================================
class BOMRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):
        return (
            BOM.objects.filter(company=self.request.user)
            .select_related(
                "company",
                "product",
            )
            .prefetch_related(
                "items__component",
                "items__component__category",
            )
        )

    def retrieve(self, request, *args, **kwargs):

        instance = self.get_object()

        serializer = self.get_serializer(instance)

        return Response(
            {
                "success": True,
                "message": "BOM details retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                           BOM UPDATE
# ===============================================================
class BOMUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):
        return BOM.objects.filter(company=self.request.user).select_related(
            "company",
            "product",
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
#                           BOM DELETE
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
            {"success": True, "message": f"BOM '{bom_name}' deleted successfully."},
            status=status.HTTP_200_OK,
        )


# =================================================================================================================
#                                                   BOM ITEMS
# =================================================================================================================


class BOMItemCreateAPIView(BaseAPIView, generics.CreateAPIView):
    serializer_class = BOMItemSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "BOM item created successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
#                           BOM ITEM LIST
# ===============================================================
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
        return BOMItem.objects.filter(bom__company=self.request.user).select_related(
            "bom",
            "component",
            "bom__product",
        )


# ==================================================================
#                          BOM ITEM RETRIEVE
# ==================================================================
class BOMItemRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = BOMItemSerializer

    def get_queryset(self):
        return BOMItem.objects.filter(bom__company=self.request.user).select_related(
            "bom",
            "component",
            "bom__product",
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


# ==============================================================
#                          BOM ITEM UPDATE
# ==============================================================
class BOMItemUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = BOMItemSerializer

    def get_queryset(self):
        return BOMItem.objects.filter(bom__company=self.request.user).select_related(
            "bom",
            "component",
            "bom__product",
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


# ==============================================================
#                          BOM ITEM DELETE
# ==============================================================
class BOMItemDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = BOMItemSerializer

    def get_queryset(self):
        return BOMItem.objects.filter(bom__company=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        bom_item_name = instance.bom_item_name

        self.perform_destroy(instance)

        return Response(
            {
                "success": True,
                "message": f"BOM '{bom_item_name}' deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                          BOM DOWNLOAD PDF
# =============================================================
class BOMDownloadPDFAPIView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        try:
            bom = BOM.objects.prefetch_related("items__component").get(
                pk=pk, company=request.user
            )
        except BOM.DoesNotExist:
            return Response("BOM not found.", status=404)

        response = HttpResponse(content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{bom.bom_name}.pdf"'

        document = SimpleDocTemplate(response)
        styles = getSampleStyleSheet()

        elements = []

        elements.append(Paragraph("<b>BILL OF MATERIALS</b>", styles["Title"]))
        elements.append(
            Paragraph(f"<b>Product:</b> {bom.product.name}", styles["Normal"])
        )
        elements.append(Paragraph(f"<b>BOM Name:</b> {bom.bom_name}", styles["Normal"]))
        elements.append(Paragraph(f"<b>Version:</b> {bom.version}", styles["Normal"]))
        elements.append(Paragraph(f"<b>Status:</b> {bom.status}", styles["Normal"]))
        elements.append(Paragraph("<br/>", styles["Normal"]))

        data = [
            [
                "Sl",
                "Component",
                "Part No",
                "Manufacturer",
                "Qty",
                "Unit",
                "Unit Cost",
                "Total",
            ]
        ]

        for index, item in enumerate(bom.items.all(), start=1):
            data.append(
                [
                    index,
                    item.component.component_name,
                    item.part_number or "",
                    item.manufacturer or "",
                    item.quantity,
                    item.unit,
                    item.unit_cost,
                    item.total_cost,
                ]
            )

        data.append(
            [
                "",
                "",
                "",
                "",
                "",
                "",
                "Grand Total",
                bom.total_amount,
            ]
        )

        table = Table(data)

        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d6efd")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 1, colors.grey),
                    ("BACKGROUND", (0, 1), (-1, -2), colors.beige),
                    ("BACKGROUND", (-2, -1), (-1, -1), colors.lightgrey),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (-2, -1), (-1, -1), "Helvetica-Bold"),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
                ]
            )
        )

        elements.append(table)

        document.build(elements)

        return response
