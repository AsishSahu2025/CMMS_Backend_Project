from rest_framework import generics
from .models import ComponentCategory, Component
from .serializers import ComponentCategorySerializer, ComponentSerializer

# ===============================================================
#                       COMPONENT CATEGORIES
# ===============================================================
class ComponentCategoryCreateAPIView(generics.CreateAPIView):
    queryset = ComponentCategory.objects.all()
    serializer_class = ComponentCategorySerializer

class ComponentCategoryListAPIView(generics.ListAPIView):
    queryset = ComponentCategory.objects.all()
    serializer_class = ComponentCategorySerializer

class ComponentCategoryRetrieveAPIView(generics.RetrieveAPIView):
    queryset = ComponentCategory.objects.all()
    serializer_class = ComponentCategorySerializer

class ComponentCategoryUpdateAPIView(generics.UpdateAPIView):
    queryset = ComponentCategory.objects.all()
    serializer_class = ComponentCategorySerializer

class ComponentCategoryDeleteAPIView(generics.DestroyAPIView):
    queryset = ComponentCategory.objects.all()
    serializer_class = ComponentCategorySerializer

# ===============================================================
#                           COMPONENTS
# ===============================================================

class ComponentCreateAPIView(generics.CreateAPIView):
    queryset = Component.objects.all()
    serializer_class = ComponentSerializer

class ComponentListAPIView(generics.ListAPIView):
    queryset = Component.objects.all()
    serializer_class = ComponentSerializer

class ComponentRetrieveAPIView(generics.RetrieveAPIView):
    queryset = Component.objects.all()
    serializer_class = ComponentSerializer

class ComponentUpdateAPIView(generics.UpdateAPIView):
    queryset = Component.objects.all()
    serializer_class = ComponentSerializer

class ComponentDeleteAPIView(generics.DestroyAPIView):
    queryset = Component.objects.all()
    serializer_class = ComponentSerializer

