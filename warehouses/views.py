from django.db import models
from django.http import HttpResponse

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404

from openpyxl import Workbook

from .models import Warehouse
from .serializers import WarehouseSerializer


# =======================================================
#                    CREATE WAREHOUSE
# =======================================================
class WarehouseCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = WarehouseSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Warehouse created successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


# =======================================================
#                    GET WAREHOUSES
#              SEARCH + STATUS FILTER
# =======================================================
class WarehouseListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        queryset = Warehouse.objects.filter(company=request.user).order_by(
            "-created_at"
        )

        warehouse_status = request.query_params.get("status")

        if warehouse_status:
            queryset = queryset.filter(status=warehouse_status.upper())

        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search) | models.Q(address__icontains=search)
            )

        # Serialize queryset
        serializer = WarehouseSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Warehouses retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#                   GET SINGLE WAREHOUSE
# =======================================================
class WarehouseDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        warehouse = get_object_or_404(
            Warehouse,
            pk=pk,
            company=request.user,
        )

        serializer = WarehouseSerializer(warehouse)

        return Response(
            {
                "success": True,
                "message": "Warehouse retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#                    UPDATE WAREHOUSE
# =======================================================
class WarehouseUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):

        warehouse = get_object_or_404(
            Warehouse,
            pk=pk,
            company=request.user,
        )

        serializer = WarehouseSerializer(
            warehouse,
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Warehouse updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):

        warehouse = get_object_or_404(
            Warehouse,
            pk=pk,
            company=request.user,
        )

        serializer = WarehouseSerializer(
            warehouse,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Warehouse updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#                    DELETE WAREHOUSE
# =======================================================
class WarehouseDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):

        warehouse = get_object_or_404(
            Warehouse,
            pk=pk,
            company=request.user,
        )

        warehouse_name = warehouse.name

        warehouse.delete()

        return Response(
            {
                "success": True,
                "message": f"Warehouse '{warehouse_name}' deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ================================================
#               EXPORT WAREHOUSE
# ================================================
class WarehouseExportAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        warehouses = Warehouse.objects.filter(company=request.user).order_by(
            "-created_at"
        )

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Warehouses"

        headers = [
            "id",
            "name",
            "address",
            "warehouse_type",
            "is_active",
            "created_at",
            "updated_at",
        ]

        worksheet.append(headers)

        for warehouse in warehouses:
            worksheet.append(
                [
                    warehouse.id,
                    warehouse.name,
                    warehouse.address or "",
                    warehouse.get_warehouse_type_display(),
                    warehouse.is_active,
                    warehouse.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                    warehouse.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
                ]
            )

        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter

            for cell in column:
                if cell.value is not None:
                    max_length = max(max_length, len(str(cell.value)))

            worksheet.column_dimensions[column_letter].width = min(max_length + 2, 40)

        response = HttpResponse(
            content_type=(
                "application/vnd.openxmlformats-officedocument." "spreadsheetml.sheet"
            )
        )

        response["Content-Disposition"] = 'attachment; filename="warehouses.xlsx"'

        workbook.save(response)

        return response
