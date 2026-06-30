from django.urls import path
from .views import *

urlpatterns = [
    path("products/", ProductAddAPIView.as_view(), name="product-add"),
]