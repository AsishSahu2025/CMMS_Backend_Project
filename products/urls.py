from django.urls import path
from .views import *

urlpatterns = [
    path("add_product/", ProductAddAPIView.as_view()),
    path("edit_product/<product_uid>/", ProductUpdateView.as_view()),
]