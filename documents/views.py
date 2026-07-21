from rest_framework import generics, filters
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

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

    def perform_create(self, serializer):
        serializer.save(company=self.request.user)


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
#                     RETRIEVE DOCUMENT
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


# ===============================================================
#                     DELETE DOCUMENT
# ===============================================================
class DocumentDeleteAPIView(BaseAPIView, generics.DestroyAPIView,):
    serializer_class = DocumentSerializer

    def get_queryset(self):
        return Document.objects.filter(
            company=self.request.user
        )
    