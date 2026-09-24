from io import BytesIO

from django.db import transaction
from django.http import HttpResponse

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import get_object_or_404

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from organizations.authentication import CustomJWTAuthentication

from .models import BOM
from .serializers import BOMSerializer

# ===============================================================
# BASE API VIEW
# ===============================================================


class BaseAPIView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]


# ===============================================================
# BOM CREATE API
# ===============================================================


class BOMCreateAPIView(BaseAPIView):

    @transaction.atomic
    def post(self, request):
        serializer = BOMSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        component = serializer.validated_data.get("component")

        if component.company_id != request.user.id:
            return Response(
                {
                    "success": False,
                    "message": "You cannot create BOM for this component.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if BOM.objects.filter(component=component).exists():
            return Response(
                {
                    "success": False,
                    "message": "BOM already exists for this component.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        bom = serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "BOM created successfully.",
                "data": BOMSerializer(bom).data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
# BOM LIST API                  PRODUCT + CATEGORY FILTER
# ===============================================================
class BOMListAPIView(BaseAPIView):

    def get(self, request):
        queryset = BOM.objects.filter(company=request.user).select_related(
            "component",
            "component__product",
            "component__category",
        )

        product_id = request.query_params.get("product")

        if product_id:
            queryset = queryset.filter(component__product_id=product_id)

        category_id = request.query_params.get("category")

        if category_id:
            queryset = queryset.filter(component__category_id=category_id)

        serializer = BOMSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "BOMs retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# BOM RETRIEVE API
# ===============================================================


class BOMRetrieveAPIView(BaseAPIView):

    def get(self, request, pk):
        bom = get_object_or_404(
            BOM.objects.select_related(
                "component",
                "component__product",
                "component__category",
            ),
            id=pk,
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
# BOM UPDATE API
# ===============================================================
class BOMUpdateAPIView(BaseAPIView):

    @transaction.atomic
    def put(self, request, pk):
        bom = get_object_or_404(
            BOM.objects.select_related(
                "component",
                "component__product",
                "component__category",
            ),
            id=pk,
            company=request.user,
        )

        serializer = BOMSerializer(
            bom,
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        component = serializer.validated_data.get(
            "component",
            bom.component,
        )

        if component.company_id != request.user.id:
            return Response(
                {
                    "success": False,
                    "message": "You cannot assign this component to the BOM.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if BOM.objects.filter(component=component).exclude(id=bom.id).exists():
            return Response(
                {
                    "success": False,
                    "message": "This component already has a BOM.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        bom = serializer.save()

        return Response(
            {
                "success": True,
                "message": "BOM updated successfully.",
                "data": BOMSerializer(bom).data,
            },
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def patch(self, request, pk):
        bom = get_object_or_404(
            BOM.objects.select_related(
                "component",
                "component__product",
                "component__category",
            ),
            id=pk,
            company=request.user,
        )

        serializer = BOMSerializer(
            bom,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)

        component = serializer.validated_data.get(
            "component",
            bom.component,
        )

        if component.company_id != request.user.id:
            return Response(
                {
                    "success": False,
                    "message": "You cannot assign this component to the BOM.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if BOM.objects.filter(component=component).exclude(id=bom.id).exists():
            return Response(
                {
                    "success": False,
                    "message": "This component already has a BOM.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        bom = serializer.save()

        return Response(
            {
                "success": True,
                "message": "BOM updated successfully.",
                "data": BOMSerializer(bom).data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
# BOM DELETE API
# ===============================================================
class BOMDeleteAPIView(BaseAPIView):

    @transaction.atomic
    def delete(self, request, pk):
        bom = get_object_or_404(
            BOM,
            id=pk,
            company=request.user,
        )

        bom.delete()

        return Response(
            {
                "success": True,
                "message": "BOM deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                       BOM DOWNLOAD PDF API
# ===============================================================
class BOMDownloadPDFAPIView(BaseAPIView):

    def get(self, request, pk):
        try:
            bom = BOM.objects.select_related(
                "component",
                "component__product",
                "component__category",
            ).get(
                id=pk,
                company=request.user,
            )

        except BOM.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "BOM not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        buffer = BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=15 * mm,
            leftMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
        )

        elements = []

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "BOMTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            fontSize=18,
            spaceAfter=15,
        )

        heading_style = ParagraphStyle(
            "Heading",
            parent=styles["Heading2"],
            fontSize=12,
            spaceBefore=10,
            spaceAfter=8,
        )

        normal_style = ParagraphStyle(
            "NormalCustom",
            parent=styles["Normal"],
            fontSize=9,
        )

        elements.append(
            Paragraph(
                "BILL OF MATERIALS",
                title_style,
            )
        )

        elements.append(
            Paragraph(
                f"<b>{bom.bom_name}</b>",
                heading_style,
            )
        )

        elements.append(
            Spacer(
                1,
                5,
            )
        )

        bom_data = [
            [
                "BOM Name",
                bom.bom_name,
            ],
            [
                "Component",
                bom.component.component_name,
            ],
            [
                "Product",
                bom.component.product.name,
            ],
            [
                "Category",
                bom.component.category.name,
            ],
            [
                "Part Number",
                bom.part_number or "-",
            ],
            [
                "Manufacturer",
                bom.manufacturer or "-",
            ],
            [
                "Quantity",
                str(bom.quantity),
            ],
            [
                "Unit",
                bom.get_unit_display(),
            ],
            [
                "Unit Cost",
                f"{bom.unit_cost:.2f}",
            ],
            [
                "Total Cost",
                f"{bom.total_cost:.2f}",
            ],
            [
                "Supplier",
                bom.supplier or "-",
            ],
            [
                "Lead Time",
                bom.lead_time or "-",
            ],
            [
                "Remarks",
                bom.remarks or "-",
            ],
            [
                "Status",
                "Active" if bom.is_active else "Inactive",
            ],
        ]

        table = Table(
            bom_data,
            colWidths=[
                45 * mm,
                125 * mm,
            ],
        )

        table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (0, -1),
                        colors.HexColor("#E5EAF0"),
                    ),
                    (
                        "FONTNAME",
                        (0, 0),
                        (0, -1),
                        "Helvetica-Bold",
                    ),
                    (
                        "FONTNAME",
                        (1, 0),
                        (1, -1),
                        "Helvetica",
                    ),
                    (
                        "FONTSIZE",
                        (0, 0),
                        (-1, -1),
                        9,
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.grey,
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "TOP",
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                ]
            )
        )

        elements.append(table)

        doc.build(elements)

        buffer.seek(0)

        response = HttpResponse(
            buffer.getvalue(),
            content_type="application/pdf",
        )

        filename = f"{bom.bom_name.replace(' ', '_')}.pdf"

        response["Content-Disposition"] = f'attachment; filename="{filename}"'

        return response
