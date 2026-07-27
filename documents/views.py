from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, status
from rest_framework.response import Response
from organizations.authentication import CustomJWTAuthentication

from .models import Document
from .serializers import DocumentSerializer


# ===============================================================
#                  BASE AUTHENTICATION VIEW
# ===============================================================
class BaseAPIView:
    authentication_classes = [CustomJWTAuthentication]
    permission_classes = [IsAuthenticated]

# ===============================================================
#                       CREATE DOCUMENT
# ===============================================================
class DocumentCreateAPIView(BaseAPIView, generics.CreateAPIView):
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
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
#                       LIST DOCUMENTS
# ===============================================================
class DocumentListAPIView(BaseAPIView, generics.ListAPIView):

    serializer_class = DocumentSerializer

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "content_type",
        "object_id",
        "document_type",
        "is_active",
    ]

    search_fields = [
        "document_name",
        "version",
        "description",
    ]

    ordering_fields = [
        "document_name",
        "version",
        "uploaded_at",
    ]

    ordering = [
        "-uploaded_at",
    ]

    def get_queryset(self):
        return (
            Document.objects.filter(
                company=self.request.user
            )
            .select_related(
                "company",
                "content_type",
            )
        )

# ===============================================================
#                     RETRIVE DOCUMENT
# ===============================================================
class DocumentRetrieveAPIView(BaseAPIView, generics.RetrieveAPIView,):
    serializer_class = DocumentSerializer

    def get_queryset(self):
        return (
            Document.objects.filter(
                company=self.request.user
            )
            .select_related(
                "company",
                "content_type",
            )
        )
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)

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
class DocumentUpdateAPIView(BaseAPIView, generics.UpdateAPIView,):
    serializer_class = DocumentSerializer

    def get_queryset(self):
        return (
            Document.objects.filter(
                company=self.request.user
            )
            .select_related(
                "company",
                "content_type",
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
                "message": "Document updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )
    
# ===============================================================
#                     DELETE DOCUMENT
# ===============================================================
class DocumentDeleteAPIView(BaseAPIView, generics.DestroyAPIView):
    serializer_class = DocumentSerializer

    def get_queryset(self):
        return Document.objects.filter(
            company=self.request.user
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        document_name = instance.document_name

        self.perform_destroy(instance)

        return Response(
            {
                "success": True,
                "message": f"Document '{document_name}' deleted successfully."
            },
            status=status.HTTP_200_OK
        )
    