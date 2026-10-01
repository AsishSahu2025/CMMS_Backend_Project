from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import (
    RawMaterial,
    RawMaterialWarehouseStock,
    RawMaterialStockMovement,
)

from .serializers import (
    RawMaterialSerializer,
    RawMaterialWarehouseStockSerializer,
    RawMaterialStockMovementSerializer,
)


class RawMaterialListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = RawMaterial.objects.filter(company=request.user)

        search = request.query_params.get("search")
        material_type = request.query_params.get("material_type")
        unit = request.query_params.get("unit")
        is_active = request.query_params.get("is_active")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(code__icontains=search)
                | Q(material_type__icontains=search)
                | Q(grade__icontains=search)
                | Q(manufacturer__icontains=search)
                | Q(part_number__icontains=search)
                | Q(supplier__icontains=search)
            )

        if material_type:
            queryset = queryset.filter(material_type=material_type)

        if unit:
            queryset = queryset.filter(unit=unit)

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        serializer = RawMaterialSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Raw materials retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = RawMaterialSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Raw material created successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class RawMaterialDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        return RawMaterial.objects.filter(id=pk, company=request.user).first()

    def get(self, request, pk):
        raw_material = self.get_object(request, pk)

        if not raw_material:
            return Response(
                {
                    "success": False,
                    "message": "Raw material not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialSerializer(raw_material)

        return Response(
            {
                "success": True,
                "message": "Raw material retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        raw_material = self.get_object(request, pk)

        if not raw_material:
            return Response(
                {
                    "success": False,
                    "message": "Raw material not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialSerializer(raw_material, data=request.data)

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Raw material updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):
        raw_material = self.get_object(request, pk)

        if not raw_material:
            return Response(
                {
                    "success": False,
                    "message": "Raw material not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialSerializer(
            raw_material, data=request.data, partial=True
        )

        if serializer.is_valid():
            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Raw material updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        raw_material = self.get_object(request, pk)

        if not raw_material:
            return Response(
                {
                    "success": False,
                    "message": "Raw material not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        raw_material.delete()

        return Response(
            {
                "success": True,
                "message": "Raw material deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


class RawMaterialWarehouseStockListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = RawMaterialWarehouseStock.objects.filter(
            raw_material__company=request.user
        )

        raw_material = request.query_params.get("raw_material")
        warehouse = request.query_params.get("warehouse")

        if raw_material:
            queryset = queryset.filter(raw_material_id=raw_material)

        if warehouse:
            queryset = queryset.filter(warehouse_id=warehouse)

        serializer = RawMaterialWarehouseStockSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Raw material stocks retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = RawMaterialWarehouseStockSerializer(data=request.data)

        if serializer.is_valid():
            raw_material = serializer.validated_data["raw_material"]

            if raw_material.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot add stock for another company's raw material.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Raw material stock created successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material stock creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class RawMaterialWarehouseStockDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        return RawMaterialWarehouseStock.objects.filter(
            id=pk, raw_material__company=request.user
        ).first()

    def get(self, request, pk):
        stock = self.get_object(request, pk)

        if not stock:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialWarehouseStockSerializer(stock)

        return Response(
            {
                "success": True,
                "message": "Raw material stock retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        stock = self.get_object(request, pk)

        if not stock:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialWarehouseStockSerializer(stock, data=request.data)

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Raw material stock updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material stock update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def patch(self, request, pk):
        stock = self.get_object(request, pk)

        if not stock:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialWarehouseStockSerializer(
            stock, data=request.data, partial=True
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "success": True,
                    "message": "Raw material stock updated successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material stock update failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request, pk):
        stock = self.get_object(request, pk)

        if not stock:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        stock.delete()

        return Response(
            {
                "success": True,
                "message": "Raw material stock deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )


class RawMaterialStockMovementListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = RawMaterialStockMovement.objects.filter(company=request.user)

        raw_material = request.query_params.get("raw_material")
        movement_type = request.query_params.get("movement_type")

        if raw_material:
            queryset = queryset.filter(raw_material_id=raw_material)

        if movement_type:
            queryset = queryset.filter(movement_type=movement_type)

        serializer = RawMaterialStockMovementSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Raw material stock movements retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = RawMaterialStockMovementSerializer(data=request.data)

        if serializer.is_valid():
            raw_material = serializer.validated_data["raw_material"]

            if raw_material.company != request.user:
                return Response(
                    {
                        "success": False,
                        "message": "You cannot create movement for another company's raw material.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            serializer.save(company=request.user)

            return Response(
                {
                    "success": True,
                    "message": "Raw material stock movement created successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {
                "success": False,
                "message": "Raw material stock movement creation failed.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class RawMaterialStockMovementDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        return RawMaterialStockMovement.objects.filter(
            id=pk, company=request.user
        ).first()

    def get(self, request, pk):
        movement = self.get_object(request, pk)

        if not movement:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock movement not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RawMaterialStockMovementSerializer(movement)

        return Response(
            {
                "success": True,
                "message": "Raw material stock movement retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request, pk):
        movement = self.get_object(request, pk)

        if not movement:
            return Response(
                {
                    "success": False,
                    "message": "Raw material stock movement not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        movement.delete()

        return Response(
            {
                "success": True,
                "message": "Raw material stock movement deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )
