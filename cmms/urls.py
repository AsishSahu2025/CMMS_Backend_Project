from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path("organization/", include("organizations.urls")),
    path("product/", include("products.urls")),
    path("component/", include("components.urls")),
    path("bom/", include("bom.urls")),
    path("documents/", include("documents.urls")),
]
