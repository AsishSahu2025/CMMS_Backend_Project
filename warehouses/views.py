from django.db import models
from django.http import HttpResponse

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404

from openpyxl import Workbook

from .models import Warehouse, WarehouseDepartment, Rack
from .serializers import (
    WarehouseSerializer,
    WarehouseDepartmentSerializer,
    RackSerializer,
)


# =======================================================
#                    CREATE WAREHOUSE
# =======================================================
class WarehouseCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = WarehouseSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Warehouse created successfully.",
                "data": WarehouseSerializer(
                    serializer.instance,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =======================================================
#                    GET WAREHOUSES
#          SEARCH + STATUS + TYPE FILTER
# =======================================================
class WarehouseListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        queryset = (
            Warehouse.objects.filter(company=request.user)
            .select_related(
                "company",
                "warehouse_type",
            )
            .order_by("-created_at")
        )

        # -------------------------------------------------
        # WAREHOUSE TYPE FILTER
        # -------------------------------------------------
        warehouse_type = request.query_params.get("warehouse_type")

        if warehouse_type:
            queryset = queryset.filter(warehouse_type_id=warehouse_type)

        # -------------------------------------------------
        # STATUS FILTER
        # -------------------------------------------------
        is_active = request.query_params.get("is_active")

        if is_active is not None:

            if is_active.lower() == "true":
                queryset = queryset.filter(is_active=True)

            elif is_active.lower() == "false":
                queryset = queryset.filter(is_active=False)

        # -------------------------------------------------
        # SEARCH
        # -------------------------------------------------
        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search)
                | models.Q(address__icontains=search)
                | models.Q(warehouse_type__name__icontains=search)
            )

        serializer = WarehouseSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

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
            Warehouse.objects.select_related(
                "company",
                "warehouse_type",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = WarehouseSerializer(
            warehouse,
            context={"request": request},
        )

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
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        warehouse = serializer.save()

        return Response(
            {
                "success": True,
                "message": "Warehouse updated successfully.",
                "data": WarehouseSerializer(
                    warehouse,
                    context={"request": request},
                ).data,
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
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        warehouse = serializer.save()

        return Response(
            {
                "success": True,
                "message": "Warehouse updated successfully.",
                "data": WarehouseSerializer(
                    warehouse,
                    context={"request": request},
                ).data,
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
                "message": (f"Warehouse '{warehouse_name}' " "deleted successfully."),
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#                    EXPORT WAREHOUSE
# =======================================================
class WarehouseExportAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        warehouses = (
            Warehouse.objects.filter(company=request.user)
            .select_related(
                "warehouse_type",
            )
            .order_by("-created_at")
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
                    (warehouse.warehouse_type.name if warehouse.warehouse_type else ""),
                    warehouse.is_active,
                    warehouse.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                    warehouse.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
                ]
            )

        # -------------------------------------------------
        # AUTO COLUMN WIDTH
        # -------------------------------------------------
        for column in worksheet.columns:

            max_length = 0

            column_letter = column[0].column_letter

            for cell in column:

                if cell.value is not None:

                    max_length = max(
                        max_length,
                        len(str(cell.value)),
                    )

            worksheet.column_dimensions[column_letter].width = min(
                max_length + 2,
                40,
            )

        response = HttpResponse(
            content_type=(
                "application/vnd.openxmlformats-officedocument." "spreadsheetml.sheet"
            )
        )

        response["Content-Disposition"] = 'attachment; filename="warehouses.xlsx"'

        workbook.save(response)

        return response


# =============================================================
#                 CREATE WAREHOUSE DEPARTMENT
# =============================================================
class WarehouseDepartmentCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = WarehouseDepartmentSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        department = serializer.save()

        return Response(
            {
                "success": True,
                "message": ("Warehouse department " "created successfully."),
                "data": WarehouseDepartmentSerializer(
                    department,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =============================================================
#                 LIST WAREHOUSE DEPARTMENTS
#           SEARCH + WAREHOUSE + STATUS FILTER
# =============================================================
class WarehouseDepartmentListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        queryset = (
            WarehouseDepartment.objects.filter(warehouse__company=request.user)
            .select_related(
                "warehouse",
                "warehouse__company",
            )
            .order_by("warehouse__name", "name")
        )

        # -------------------------------------------------
        # WAREHOUSE FILTER
        # -------------------------------------------------
        warehouse = request.query_params.get("warehouse")

        if warehouse:

            queryset = queryset.filter(warehouse_id=warehouse)

        # -------------------------------------------------
        # STATUS FILTER
        # -------------------------------------------------
        is_active = request.query_params.get("is_active")

        if is_active is not None:

            if is_active.lower() == "true":

                queryset = queryset.filter(is_active=True)

            elif is_active.lower() == "false":

                queryset = queryset.filter(is_active=False)

        # -------------------------------------------------
        # SEARCH
        # -------------------------------------------------
        search = request.query_params.get("search")

        if search:

            queryset = queryset.filter(
                models.Q(name__icontains=search)
                | models.Q(description__icontains=search)
                | models.Q(warehouse__name__icontains=search)
            )

        serializer = WarehouseDepartmentSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": ("Warehouse departments " "retrieved successfully."),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                GET SINGLE WAREHOUSE DEPARTMENT
# =============================================================
class WarehouseDepartmentDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        department = get_object_or_404(
            WarehouseDepartment.objects.select_related(
                "warehouse",
                "warehouse__company",
            ),
            pk=pk,
            warehouse__company=request.user,
        )

        serializer = WarehouseDepartmentSerializer(
            department,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": ("Warehouse department " "retrieved successfully."),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                UPDATE WAREHOUSE DEPARTMENT
# =============================================================
class WarehouseDepartmentUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):

        department = get_object_or_404(
            WarehouseDepartment,
            pk=pk,
            warehouse__company=request.user,
        )

        serializer = WarehouseDepartmentSerializer(
            department,
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        department = serializer.save()

        return Response(
            {
                "success": True,
                "message": ("Warehouse department " "updated successfully."),
                "data": WarehouseDepartmentSerializer(
                    department,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):

        department = get_object_or_404(
            WarehouseDepartment,
            pk=pk,
            warehouse__company=request.user,
        )

        serializer = WarehouseDepartmentSerializer(
            department,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        department = serializer.save()

        return Response(
            {
                "success": True,
                "message": ("Warehouse department " "updated successfully."),
                "data": WarehouseDepartmentSerializer(
                    department,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                DELETE WAREHOUSE DEPARTMENT
# =============================================================
class WarehouseDepartmentDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):

        department = get_object_or_404(
            WarehouseDepartment,
            pk=pk,
            warehouse__company=request.user,
        )

        department_name = department.name

        department.delete()

        return Response(
            {
                "success": True,
                "message": (
                    f"Warehouse department "
                    f"'{department_name}' "
                    "deleted successfully."
                ),
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                         CREATE RACK
# =============================================================
class RackCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = RackSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        rack = serializer.save(
            company=request.user,
        )

        return Response(
            {
                "success": True,
                "message": "Rack created successfully.",
                "data": RackSerializer(
                    rack,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


# =============================================================
#                          LIST RACKS
# =============================================================
class RackListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        queryset = (
            Rack.objects.filter(company=request.user)
            .select_related(
                "company",
                "warehouse",
            )
            .order_by("name")
        )

        # -------------------------------------------------
        # WAREHOUSE FILTER
        # -------------------------------------------------
        warehouse = request.query_params.get("warehouse")

        if warehouse:

            queryset = queryset.filter(warehouse_id=warehouse)

        # -------------------------------------------------
        # STATUS FILTER
        # -------------------------------------------------
        is_active = request.query_params.get("is_active")

        if is_active is not None:

            if is_active.lower() == "true":

                queryset = queryset.filter(is_active=True)

            elif is_active.lower() == "false":

                queryset = queryset.filter(is_active=False)

        # -------------------------------------------------
        # SEARCH
        # -------------------------------------------------
        search = request.query_params.get("search")

        if search:

            queryset = queryset.filter(
                models.Q(name__icontains=search)
                | models.Q(code__icontains=search)
                | models.Q(description__icontains=search)
                | models.Q(warehouse__name__icontains=search)
            )

        serializer = RackSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Racks retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                        RETRIEVE RACK
# =============================================================
class RackRetrieveAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        rack = get_object_or_404(
            Rack.objects.select_related(
                "company",
                "warehouse",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = RackSerializer(
            rack,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Rack details retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                         UPDATE RACK
# =============================================================
class RackUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):

        rack = get_object_or_404(
            Rack,
            pk=pk,
            company=request.user,
        )

        serializer = RackSerializer(
            rack,
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        rack = serializer.save()

        return Response(
            {
                "success": True,
                "message": "Rack updated successfully.",
                "data": RackSerializer(
                    rack,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):

        rack = get_object_or_404(
            Rack,
            pk=pk,
            company=request.user,
        )

        serializer = RackSerializer(
            rack,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        rack = serializer.save()

        return Response(
            {
                "success": True,
                "message": "Rack updated successfully.",
                "data": RackSerializer(
                    rack,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_200_OK,
        )


# =============================================================
#                         DELETE RACK
# =============================================================
class RackDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):

        rack = get_object_or_404(
            Rack,
            pk=pk,
            company=request.user,
        )

        rack_name = rack.name

        rack.delete()

        return Response(
            {
                "success": True,
                "message": f"Rack '{rack_name}' deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )
