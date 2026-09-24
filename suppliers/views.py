from django.db import models

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404

from .models import Supplier
from .serializers import SupplierSerializer

# =======================================================
#                    CREATE SUPPLIER
# =======================================================


class SupplierCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = SupplierSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Supplier created successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


# =======================================================
#    GET SUPPLIERS    SEARCH + ACTIVE/INACTIVE FILTER
# =======================================================


class SupplierListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        queryset = Supplier.objects.filter(company=request.user).order_by("-created_at")

        is_active = request.query_params.get("is_active")

        if is_active is not None:

            if is_active.lower() == "true":
                queryset = queryset.filter(is_active=True)

            elif is_active.lower() == "false":
                queryset = queryset.filter(is_active=False)

        search = request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search)
                | models.Q(email__icontains=search)
                | models.Q(phone__icontains=search)
            )

        serializer = SupplierSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Suppliers retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#                    GET SINGLE SUPPLIER
# =======================================================


class SupplierDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        supplier = get_object_or_404(
            Supplier,
            pk=pk,
            company=request.user,
        )

        serializer = SupplierSerializer(supplier)

        return Response(
            {
                "success": True,
                "message": "Supplier retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#                    UPDATE SUPPLIER
# =======================================================


class SupplierUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):

        supplier = get_object_or_404(
            Supplier,
            pk=pk,
            company=request.user,
        )

        serializer = SupplierSerializer(
            supplier,
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Supplier updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):

        supplier = get_object_or_404(
            Supplier,
            pk=pk,
            company=request.user,
        )

        serializer = SupplierSerializer(
            supplier,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Supplier updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# =======================================================
#                    DELETE SUPPLIER
# =======================================================


class SupplierDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):

        supplier = get_object_or_404(
            Supplier,
            pk=pk,
            company=request.user,
        )

        supplier_name = supplier.name

        supplier.delete()

        return Response(
            {
                "success": True,
                "message": f"Supplier '{supplier_name}' deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )
