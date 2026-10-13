from django.db.models import Q
from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import (
    WarehouseType,
    Warehouse,
    WarehouseDocument,
    WarehouseDepartment,
    Rack,
    Shelf,
    Bin,
)

from .serializers import (
    WarehouseTypeSerializer,
    WarehouseSerializer,
    WarehouseDocumentSerializer,
    WarehouseDepartmentSerializer,
    RackSerializer,
    ShelfSerializer,
    BinSerializer,
)


# ==========================================================
#                  WAREHOUSE TYPE LIST / CREATE
# ==========================================================
class WarehouseTypeListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = WarehouseType.objects.filter(company=request.user,  is_active=True,).order_by("name")

        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )

        is_active = request.query_params.get("is_active")

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        serializer = WarehouseTypeSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Warehouse types retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = WarehouseTypeSerializer(
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            warehouse_type = serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Warehouse type created successfully.",
                    "data": WarehouseTypeSerializer(
                        warehouse_type,
                        context={"request": request},
                    ).data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse type creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


# ==========================================================
#                  WAREHOUSE TYPE DETAIL
# ==========================================================
class WarehouseTypeDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        try:
            return WarehouseType.objects.get(
                pk=pk,
                company=request.user,
            )
        except WarehouseType.DoesNotExist:
            return None

    def get(self, request, pk):
        warehouse_type = self.get_object(request, pk)

        if not warehouse_type:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse type not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseTypeSerializer(
            warehouse_type,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Warehouse type retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        warehouse_type = self.get_object(request, pk)

        if not warehouse_type:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse type not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseTypeSerializer(
            warehouse_type,
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Warehouse type updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse type update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):
        warehouse_type = self.get_object(request, pk)

        if not warehouse_type:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse type not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseTypeSerializer(
            warehouse_type,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Warehouse type updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse type update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        warehouse_type = self.get_object(request, pk)

        if not warehouse_type:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse type not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        warehouse_type.delete()

        return Response(
            {
                "success": True,
                "message": "Warehouse type deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ==========================================================
#                  WAREHOUSE LIST / CREATE
# ==========================================================
class WarehouseListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get(self, request):
        queryset = (
            Warehouse.objects.filter(
                company=request.user,
                is_active=True,
            )
            .select_related("company", "warehouse_type")
            .order_by("-created_at")
        )

        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(code__icontains=search)
                | Q(address__icontains=search)
                | Q(city__icontains=search)
                | Q(district__icontains=search)
                | Q(state__icontains=search)
                | Q(pin_code__icontains=search)
                | Q(manager_name__icontains=search)
            )

        warehouse_type = request.query_params.get("warehouse_type")

        if warehouse_type:
            queryset = queryset.filter(warehouse_type_id=warehouse_type)

        warehouse_status = request.query_params.get("status")

        if warehouse_status:
            queryset = queryset.filter(status=warehouse_status)

        is_active = request.query_params.get("is_active")

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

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

    def post(self, request):
        serializer = WarehouseSerializer(
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            warehouse = serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Warehouse created successfully.",
                    "data": WarehouseSerializer(
                        warehouse,
                        context={"request": request},
                    ).data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


# ==========================================================
#                  WAREHOUSE DETAIL
# ==========================================================
class WarehouseDetailView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get_object(self, request, pk):
        try:
            return Warehouse.objects.select_related(
                "company",
                "warehouse_type",
            ).get(
                pk=pk,
                company=request.user,
            )
        except Warehouse.DoesNotExist:
            return None

    def get(self, request, pk):
        warehouse = self.get_object(request, pk)

        if not warehouse:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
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

    def put(self, request, pk):
        warehouse = self.get_object(request, pk)

        if not warehouse:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseSerializer(
            warehouse,
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Warehouse updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):
        warehouse = self.get_object(request, pk)

        if not warehouse:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseSerializer(
            warehouse,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Warehouse updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        warehouse = self.get_object(request, pk)

        if not warehouse:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        warehouse.delete()

        return Response(
            {
                "success": True,
                "message": "Warehouse deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ==========================================================
#                WAREHOUSE DOCUMENT LIST / CREATE
# ==========================================================
class WarehouseDocumentListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get(self, request):
        queryset = (
            WarehouseDocument.objects.filter(
                warehouse__company=request.user,
                is_active=True,
                warehouse__is_active=True,
            )
            .select_related("warehouse")
            .order_by("-created_at")
        )

        warehouse_id = request.query_params.get("warehouse")

        if warehouse_id:
            queryset = queryset.filter(warehouse_id=warehouse_id)

        document_type = request.query_params.get("document_type")

        if document_type:
            queryset = queryset.filter(document_type=document_type)

        serializer = WarehouseDocumentSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Warehouse documents retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        warehouse_id = request.data.get("warehouse")

        if not warehouse_id:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            warehouse = Warehouse.objects.get(
                id=warehouse_id,
                company=request.user,
                is_active=True,
            )
        except Warehouse.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseDocumentSerializer(
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            document = serializer.save(warehouse=warehouse)

            return Response(
                {
                    "success": True,
                    "message": "Warehouse document uploaded successfully.",
                    "data": WarehouseDocumentSerializer(
                        document,
                        context={"request": request},
                    ).data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse document upload failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


# ==========================================================
#                WAREHOUSE DOCUMENT DETAIL
# ==========================================================
class WarehouseDocumentDetailView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get_object(self, request, pk):
        try:
            return WarehouseDocument.objects.select_related("warehouse").get(
                pk=pk,
                warehouse__company=request.user,
            )
        except WarehouseDocument.DoesNotExist:
            return None

    def get(self, request, pk):
        document = self.get_object(request, pk)

        if not document:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse document not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseDocumentSerializer(
            document,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Warehouse document retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        document = self.get_object(request, pk)

        if not document:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse document not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseDocumentSerializer(
            document,
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Warehouse document updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse document update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):
        document = self.get_object(request, pk)

        if not document:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse document not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseDocumentSerializer(
            document,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Warehouse document updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse document update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        document = self.get_object(request, pk)

        if not document:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse document not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        document.delete()

        return Response(
            {
                "success": True,
                "message": "Warehouse document deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ==========================================================
#          WAREHOUSE DEPARTMENT / ZONE LIST / CREATE
# ==========================================================
class WarehouseDepartmentListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get(self, request):
        queryset = (
            WarehouseDepartment.objects.filter(
                warehouse__company=request.user,
                warehouse__is_active=True,
                is_active=True,
            )
            .select_related("warehouse")
            .order_by("name")
        )

        warehouse_id = request.query_params.get("warehouse")

        if warehouse_id:
            queryset = queryset.filter(warehouse_id=warehouse_id)

        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(code__icontains=search)
                | Q(description__icontains=search)
            )

        is_active = request.query_params.get("is_active")

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        serializer = WarehouseDepartmentSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Warehouse departments retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        warehouse_id = request.data.get("warehouse")

        if not warehouse_id:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            warehouse = Warehouse.objects.get(
                id=warehouse_id,
                company=request.user,
                is_active=True,
            )
        except Warehouse.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseDepartmentSerializer(
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            department = serializer.save(warehouse=warehouse)

            return Response(
                {
                    "success": True,
                    "message": "Warehouse department created successfully.",
                    "data": WarehouseDepartmentSerializer(
                        department,
                        context={"request": request},
                    ).data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse department creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


# ==========================================================
#          WAREHOUSE DEPARTMENT / ZONE DETAIL
# ==========================================================
class WarehouseDepartmentDetailView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get_object(self, request, pk):
        try:
            return WarehouseDepartment.objects.select_related("warehouse").get(
                pk=pk,
                warehouse__company=request.user,
            )
        except WarehouseDepartment.DoesNotExist:
            return None

    def get(self, request, pk):
        department = self.get_object(request, pk)

        if not department:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse department not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseDepartmentSerializer(
            department,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Warehouse department retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        department = self.get_object(request, pk)

        if not department:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse department not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseDepartmentSerializer(
            department,
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Warehouse department updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse department update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):
        department = self.get_object(request, pk)

        if not department:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse department not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WarehouseDepartmentSerializer(
            department,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Warehouse department updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Warehouse department update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        department = self.get_object(request, pk)

        if not department:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse department not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        department.delete()

        return Response(
            {
                "success": True,
                "message": "Warehouse department deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )

# =========================================================
#         WAREHOUSE DEPARTMENT LIST BY WAREHOUSE
# =========================================================
class WarehouseDepartmentListView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, warehouse_id):
        try:
            warehouse = Warehouse.objects.get(
                id=warehouse_id,
                company=request.user,
                is_active=True,
            )
        except Warehouse.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        departments = WarehouseDepartment.objects.filter(
            warehouse=warehouse,
            is_active=True,
        ).order_by("-created_at")

        serializer = WarehouseDepartmentSerializer(
            departments,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Warehouse department list retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ==========================================================
#                     RACK LIST / CREATE
# ==========================================================
class RackListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get(self, request):
        queryset = (
            Rack.objects.filter(
                company=request.user,
                is_active=True,
                warehouse__is_active=True,
            )
            .select_related("company", "warehouse", "department")
            .order_by("warehouse", "name")
        )

        warehouse_id = request.query_params.get("warehouse")

        if warehouse_id:
            queryset = queryset.filter(warehouse_id=warehouse_id)

        department_id = request.query_params.get("department")

        if department_id:
            queryset = queryset.filter(department_id=department_id)

        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(code__icontains=search)
                | Q(description__icontains=search)
            )

        is_active = request.query_params.get("is_active")

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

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

    def post(self, request):
        warehouse_id = request.data.get("warehouse")

        if not warehouse_id:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            warehouse = Warehouse.objects.get(
                id=warehouse_id,
                company=request.user,
                is_active=True,
            )
        except Warehouse.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Warehouse not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        data = request.data.copy()

        data["company"] = request.user.id

        serializer = RackSerializer(
            data=data,
            context={"request": request},
        )

        if serializer.is_valid():
            rack = serializer.save(
                company=request.user,
                warehouse=warehouse,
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

        return Response(
            {
                "success": False,
                "message": "Rack creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


# ==========================================================
#                     RACK DETAIL
# ==========================================================
class RackDetailView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get_object(self, request, pk):
        try:
            return Rack.objects.select_related(
                "company",
                "warehouse",
                "department",
            ).get(
                pk=pk,
                company=request.user,
            )
        except Rack.DoesNotExist:
            return None

    def get(self, request, pk):
        rack = self.get_object(request, pk)

        if not rack:
            return Response(
                {
                    "success": False,
                    "message": "Rack not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RackSerializer(
            rack,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Rack retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        rack = self.get_object(request, pk)

        if not rack:
            return Response(
                {
                    "success": False,
                    "message": "Rack not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RackSerializer(
            rack,
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Rack updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Rack update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):
        rack = self.get_object(request, pk)

        if not rack:
            return Response(
                {
                    "success": False,
                    "message": "Rack not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RackSerializer(
            rack,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Rack updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Rack update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        rack = self.get_object(request, pk)

        if not rack:
            return Response(
                {
                    "success": False,
                    "message": "Rack not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        rack.delete()

        return Response(
            {
                "success": True,
                "message": "Rack deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ==========================================================
#                     SHELF LIST / CREATE
# ==========================================================
class ShelfListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get(self, request):
        queryset = (
            Shelf.objects.filter(
                company=request.user,
                is_active=True,
                rack__is_active=True,
            )
            .select_related("company", "rack", "rack__warehouse")
            .order_by("rack", "name")
        )

        rack_id = request.query_params.get("rack")

        if rack_id:
            queryset = queryset.filter(rack_id=rack_id)

        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(code__icontains=search)
                | Q(description__icontains=search)
            )

        is_active = request.query_params.get("is_active")

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        serializer = ShelfSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Shelves retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        rack_id = request.data.get("rack")

        if not rack_id:
            return Response(
                {
                    "success": False,
                    "message": "Rack is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            rack = Rack.objects.get(
                id=rack_id,
                company=request.user,
            )
        except Rack.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Rack not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        data = request.data.copy()

        data["company"] = request.user.id

        serializer = ShelfSerializer(
            data=data,
            context={"request": request},
        )

        if serializer.is_valid():
            shelf = serializer.save(
                company=request.user,
                rack=rack,
            )

            return Response(
                {
                    "success": True,
                    "message": "Shelf created successfully.",
                    "data": ShelfSerializer(
                        shelf,
                        context={"request": request},
                    ).data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Shelf creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


# ==========================================================
#                     SHELF DETAIL
# ==========================================================
class ShelfDetailView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get_object(self, request, pk):
        try:
            return Shelf.objects.select_related(
                "company",
                "rack",
                "rack__warehouse",
            ).get(
                pk=pk,
                company=request.user,
            )
        except Shelf.DoesNotExist:
            return None

    def get(self, request, pk):
        shelf = self.get_object(request, pk)

        if not shelf:
            return Response(
                {
                    "success": False,
                    "message": "Shelf not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ShelfSerializer(
            shelf,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Shelf retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        shelf = self.get_object(request, pk)

        if not shelf:
            return Response(
                {
                    "success": False,
                    "message": "Shelf not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ShelfSerializer(
            shelf,
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Shelf updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Shelf update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):
        shelf = self.get_object(request, pk)

        if not shelf:
            return Response(
                {
                    "success": False,
                    "message": "Shelf not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ShelfSerializer(
            shelf,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Shelf updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Shelf update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        shelf = self.get_object(request, pk)

        if not shelf:
            return Response(
                {
                    "success": False,
                    "message": "Shelf not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        shelf.delete()

        return Response(
            {
                "success": True,
                "message": "Shelf deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ==========================================================
#                      BIN LIST / CREATE
# ==========================================================
class BinListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get(self, request):
        queryset = (
            Bin.objects.filter(
                company=request.user,
                is_active=True,
                shelf__is_active=True,
            )
            .select_related(
                "company",
                "shelf",
                "shelf__rack",
                "shelf__rack__warehouse",
            )
            .order_by("shelf", "name")
        )

        shelf_id = request.query_params.get("shelf")

        if shelf_id:
            queryset = queryset.filter(shelf_id=shelf_id)

        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(code__icontains=search)
                | Q(description__icontains=search)
            )

        is_active = request.query_params.get("is_active")

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        serializer = BinSerializer(
            queryset,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Bins retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        shelf_id = request.data.get("shelf")

        if not shelf_id:
            return Response(
                {
                    "success": False,
                    "message": "Shelf is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            shelf = Shelf.objects.get(
                id=shelf_id,
                company=request.user,
            )
        except Shelf.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "message": "Shelf not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        data = request.data.copy()

        data["company"] = request.user.id

        serializer = BinSerializer(
            data=data,
            context={"request": request},
        )

        if serializer.is_valid():
            bin_object = serializer.save(
                company=request.user,
                shelf=shelf,
            )

            return Response(
                {
                    "success": True,
                    "message": "Bin created successfully.",
                    "data": BinSerializer(
                        bin_object,
                        context={"request": request},
                    ).data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Bin creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


# ==========================================================
#                       BIN DETAIL
# ==========================================================
class BinDetailView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get_object(self, request, pk):
        try:
            return Bin.objects.select_related(
                "company",
                "shelf",
                "shelf__rack",
                "shelf__rack__warehouse",
            ).get(
                pk=pk,
                company=request.user,
            )
        except Bin.DoesNotExist:
            return None

    def get(self, request, pk):
        bin_object = self.get_object(request, pk)

        if not bin_object:
            return Response(
                {
                    "success": False,
                    "message": "Bin not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = BinSerializer(
            bin_object,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "Bin retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        bin_object = self.get_object(request, pk)

        if not bin_object:
            return Response(
                {
                    "success": False,
                    "message": "Bin not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = BinSerializer(
            bin_object,
            data=request.data,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Bin updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Bin update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):
        bin_object = self.get_object(request, pk)

        if not bin_object:
            return Response(
                {
                    "success": False,
                    "message": "Bin not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = BinSerializer(
            bin_object,
            data=request.data,
            partial=True,
            context={"request": request},
        )

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Bin updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Bin update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        bin_object = self.get_object(request, pk)

        if not bin_object:
            return Response(
                {
                    "success": False,
                    "message": "Bin not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        bin_object.delete()

        return Response(
            {
                "success": True,
                "message": "Bin deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


# ==========================================================
#                 WAREHOUSE EXPORT
# ==========================================================


class WarehouseExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = Warehouse.objects.filter(company=request.user).select_related(
            "company",
            "warehouse_type",
        )

        search = request.query_params.get("search")
        warehouse_type = request.query_params.get("warehouse_type")
        warehouse_status = request.query_params.get("status")
        is_active = request.query_params.get("is_active")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(code__icontains=search)
                | Q(address__icontains=search)
                | Q(city__icontains=search)
                | Q(district__icontains=search)
                | Q(state__icontains=search)
                | Q(pin_code__icontains=search)
                | Q(manager_name__icontains=search)
            )

        if warehouse_type:
            queryset = queryset.filter(warehouse_type_id=warehouse_type)

        if warehouse_status:
            queryset = queryset.filter(status=warehouse_status)

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Warehouses"

        headers = [
            "ID",
            "Company",
            "Warehouse Type",
            "Warehouse Name",
            "Warehouse Code",
            "Status",
            "Parent Warehouse",
            "Business Unit",
            "Address",
            "City",
            "District",
            "State",
            "PIN Code",
            "Country",
            "Latitude",
            "Longitude",
            "Geofence Radius",
            "Manager Name",
            "Manager Employee ID",
            "Manager Mobile",
            "Manager Email",
            "Alternate Contact Name",
            "Alternate Contact Mobile",
            "Total Area",
            "Storage Capacity",
            "Current Utilization",
            "Number of Racks",
            "Number of Bins",
            "Inventory Categories Allowed",
            "Batch Tracking",
            "Serial Tracking",
            "Lot Tracking",
            "Issue Method",
            "Minimum Stock Control",
            "Reorder Control",
            "Negative Stock Allowed",
            "Receiving Enabled",
            "Dispatch Enabled",
            "Warehouse Transfer Enabled",
            "Customer Dispatch Enabled",
            "Return Receiving Enabled",
            "Manufacturing Issue Enabled",
            "Active",
            "Created At",
            "Updated At",
        ]

        worksheet.append(headers)

        for warehouse in queryset:
            worksheet.append(
                [
                    warehouse.id,
                    warehouse.company.company_name if warehouse.company else "",
                    warehouse.warehouse_type.name if warehouse.warehouse_type else "",
                    warehouse.name,
                    warehouse.code,
                    warehouse.get_status_display(),
                    warehouse.business_unit,
                    warehouse.address,
                    warehouse.city,
                    warehouse.district,
                    warehouse.state,
                    warehouse.pin_code,
                    warehouse.country,
                    warehouse.latitude,
                    warehouse.longitude,
                    warehouse.geofence_radius,
                    warehouse.manager_name,
                    warehouse.manager_employee_id,
                    warehouse.manager_mobile,
                    warehouse.manager_email,
                    warehouse.alternate_contact_name,
                    warehouse.alternate_contact_mobile,
                    warehouse.total_area,
                    warehouse.storage_capacity,
                    warehouse.current_utilization,
                    warehouse.number_of_racks,
                    warehouse.number_of_bins,
                    ", ".join(warehouse.inventory_categories_allowed or []),
                    "Yes" if warehouse.batch_tracking else "No",
                    "Yes" if warehouse.serial_tracking else "No",
                    "Yes" if warehouse.lot_tracking else "No",
                    warehouse.get_issue_method_display(),
                    "Yes" if warehouse.minimum_stock_control else "No",
                    "Yes" if warehouse.reorder_control else "No",
                    "Yes" if warehouse.negative_stock_allowed else "No",
                    "Yes" if warehouse.receiving_enabled else "No",
                    "Yes" if warehouse.dispatch_enabled else "No",
                    "Yes" if warehouse.warehouse_transfer_enabled else "No",
                    "Yes" if warehouse.customer_dispatch_enabled else "No",
                    "Yes" if warehouse.return_receiving_enabled else "No",
                    "Yes" if warehouse.manufacturing_issue_enabled else "No",
                    "Yes" if warehouse.is_active else "No",
                    (
                        warehouse.created_at.strftime("%Y-%m-%d %H:%M:%S")
                        if warehouse.created_at
                        else ""
                    ),
                    (
                        warehouse.updated_at.strftime("%Y-%m-%d %H:%M:%S")
                        if warehouse.updated_at
                        else ""
                    ),
                ]
            )
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter

            for cell in column:
                if cell.value is not None:
                    max_length = max(max_length, len(str(cell.value)))

            worksheet.column_dimensions[column_letter].width = min(max_length + 2, 40)

        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions

        output = BytesIO()
        workbook.save(output)
        output.seek(0)

        response = HttpResponse(
            output.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        response["Content-Disposition"] = 'attachment; filename="warehouses.xlsx"'

        return response
