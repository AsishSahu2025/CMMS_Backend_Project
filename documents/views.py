from django.db import models

from rest_framework import status
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import get_object_or_404

from django_filters.rest_framework import DjangoFilterBackend

from organizations.authentication import CustomJWTAuthentication

from .models import Document
from .serializers import DocumentSerializer


# ===============================================================
#                  BASE AUTHENTICATION VIEW
# ===============================================================
class BaseAPIView(APIView):
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]


# ===============================================================
#                       CREATE DOCUMENT
# ===============================================================
class DocumentCreateAPIView(BaseAPIView):

    def post(self, request):

        serializer = DocumentSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Document uploaded successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


# ===============================================================
#       LIST DOCUMENTS      FILTER + SEARCH + ORDERING
# ===============================================================
class DocumentListAPIView(BaseAPIView):

    def get(self, request):

        queryset = Document.objects.filter(company=request.user).select_related(
            "company",
            "content_type",
        )

        content_type = request.query_params.get("content_type")

        if content_type:
            queryset = queryset.filter(content_type_id=content_type)

        object_id = request.query_params.get("object_id")

        if object_id:
            queryset = queryset.filter(object_id=object_id)

        document_type = request.query_params.get("document_type")

        if document_type:
            queryset = queryset.filter(document_type__iexact=document_type)

        is_active = request.query_params.get("is_active")

        if is_active is not None:

            if is_active.lower() == "true":
                queryset = queryset.filter(is_active=True)

            elif is_active.lower() == "false":
                queryset = queryset.filter(is_active=False)

        search = request.query_params.get("search")

        if search:

            queryset = queryset.filter(
                models.Q(document_name__icontains=search)
                | models.Q(version__icontains=search)
                | models.Q(description__icontains=search)
            )

        ordering = request.query_params.get("ordering")

        allowed_ordering_fields = [
            "document_name",
            "version",
            "uploaded_at",
        ]

        if ordering:

            ordering_fields = ordering.split(",")

            valid_ordering_fields = []

            for field in ordering_fields:

                field_name = field.lstrip("-")

                if field_name in allowed_ordering_fields:
                    valid_ordering_fields.append(field)

            if valid_ordering_fields:
                queryset = queryset.order_by(*valid_ordering_fields)

            else:
                queryset = queryset.order_by("-uploaded_at")

        else:
            queryset = queryset.order_by("-uploaded_at")

        serializer = DocumentSerializer(queryset, many=True)

        return Response(
            {
                "success": True,
                "message": "Documents retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                     RETRIEVE DOCUMENT
# ===============================================================
class DocumentRetrieveAPIView(BaseAPIView):

    def get(self, request, pk):

        document = get_object_or_404(
            Document.objects.select_related(
                "company",
                "content_type",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = DocumentSerializer(document)

        return Response(
            {
                "success": True,
                "message": "Document retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                     UPDATE DOCUMENT
# ===============================================================
class DocumentUpdateAPIView(BaseAPIView):

    def put(self, request, pk):

        document = get_object_or_404(
            Document.objects.select_related(
                "company",
                "content_type",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = DocumentSerializer(
            document,
            data=request.data,
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Document updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )
    
    def patch(self, request, pk):

        document = get_object_or_404(
            Document.objects.select_related(
                "company",
                "content_type",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = DocumentSerializer(
            document,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Document updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                     DELETE DOCUMENT
# ===============================================================
class DocumentDeleteAPIView(BaseAPIView):

    def delete(self, request, pk):

        document = get_object_or_404(
            Document,
            pk=pk,
            company=request.user,
        )

        document_name = document.document_name
        document.delete()

        return Response(
            {
                "success": True,
                "message": f"Document '{document_name}' deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )
