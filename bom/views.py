from io import BytesIO

from django.db import transaction
from django.http import HttpResponse
from reportlab.platypus import SimpleDocTemplate
from rest_framework import generics
from rest_framework.views import APIView, Response
from rest_framework.permissions import IsAuthenticated

from bom.serializers import BOMSerializer
from organizations.authentication import CustomJWTAuthentication
from .models import BOM

# ===============================================================
# BASE API VIEW
# ===============================================================


class BaseAPIView:
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]


# ===============================================================
# BOM CREATE API
# ===============================================================


class BOMCreateAPIView(BaseAPIView, generics.CreateAPIView):
    serializer_class = BOMSerializer

    @transaction.atomic
    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        component = serializer.validated_data["component"]

        # -------------------------------------------------------
        # Check component belongs to logged-in company
        # -------------------------------------------------------

        if component.company_id != request.user.id:

            return Response(
                {
                    "success": False,
                    "message": "You cannot create BOM for this component.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------------
        # Check BOM already exists for component
        # -------------------------------------------------------

        if BOM.objects.filter(component=component).exists():

            return Response(
                {
                    "success": False,
                    "message": "BOM already exists for this component.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------------
        # Create BOM
        # -------------------------------------------------------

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
# BOM LIST API
# ===============================================================


class BOMListAPIView(BaseAPIView, generics.ListAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):

        queryset = BOM.objects.filter(company=self.request.user).select_related(
            "component",
            "component__product",
            "component__category",
        )

        # -------------------------------------------------------
        # Filter by Product
        #
        # GET /api/bom/?product=8
        # -------------------------------------------------------

        product_id = self.request.query_params.get("product")

        if product_id:
            queryset = queryset.filter(component__product_id=product_id)

        # -------------------------------------------------------
        # Filter by Category
        #
        # GET /api/bom/?category=6
        # -------------------------------------------------------

        category_id = self.request.query_params.get("category")

        if category_id:
            queryset = queryset.filter(component__category_id=category_id)

        # -------------------------------------------------------
        # Filter by Product + Category
        #
        # GET /api/bom/?product=8&category=6
        # -------------------------------------------------------

        return queryset


# ===============================================================
# BOM RETRIEVE API
# ===============================================================


class BOMRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):

        return BOM.objects.filter(company=self.request.user).select_related(
            "component",
            "component__product",
            "component__category",
        )


# ===============================================================
# BOM UPDATE API
# ===============================================================


class BOMUpdateAPIView(BaseAPIView, generics.UpdateAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):

        return BOM.objects.filter(company=self.request.user).select_related(
            "component",
            "component__product",
            "component__category",
        )

    @transaction.atomic
    def update(self, request, *args, **kwargs):

        partial = kwargs.pop("partial", False)

        instance = self.get_object()

        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial,
        )

        serializer.is_valid(raise_exception=True)

        # -------------------------------------------------------
        # Get component
        # -------------------------------------------------------

        component = serializer.validated_data.get(
            "component",
            instance.component,
        )

        # -------------------------------------------------------
        # Check component belongs to company
        # -------------------------------------------------------

        if component.company_id != request.user.id:

            return Response(
                {
                    "success": False,
                    "message": ("You cannot assign this component " "to the BOM."),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------------
        # Check another BOM already exists
        # -------------------------------------------------------

        if BOM.objects.filter(component=component).exclude(id=instance.id).exists():

            return Response(
                {
                    "success": False,
                    "message": ("This component already has a BOM."),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # -------------------------------------------------------
        # Update BOM
        # -------------------------------------------------------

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


class BOMDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = BOMSerializer

    def get_queryset(self):

        return BOM.objects.filter(company=self.request.user)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):

        instance = self.get_object()

        instance.delete()

        return Response(
            {
                "success": True,
                "message": "BOM deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                       BOM DOWNLOAD API
# ===============================================================
class BOMDownloadPDFAPIView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        # ======================================================
        # 1. Get BOM
        # ======================================================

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
                status=404,
            )

        # ======================================================
        # 2. Create PDF Buffer
        # ======================================================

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

        # ======================================================
        # 3. Styles
        # ======================================================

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

        # ======================================================
        # 4. Title
        # ======================================================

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

        elements.append(Spacer(1, 5))

        # ======================================================
        # 5. BOM Information
        # ======================================================

        bom_data = [
            ["BOM Name", bom.bom_name],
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
            colWidths=[45 * mm, 125 * mm],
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

        # ======================================================
        # 6. Build PDF
        # ======================================================

        doc.build(elements)

        # ======================================================
        # 7. Return PDF Response
        # ======================================================

        buffer.seek(0)

        response = HttpResponse(
            buffer.getvalue(),
            content_type="application/pdf",
        )

        filename = f"{bom.bom_name.replace(' ', '_')}.pdf"

        response["Content-Disposition"] = f'attachment; filename="{filename}"'

        return response
