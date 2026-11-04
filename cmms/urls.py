from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path("organization/", include("organizations.urls")),
    path("product/", include("products.urls")),
    path("component/", include("components.urls")),
    path("documents/", include("documents.urls")),
    path('suppliers/', include("suppliers.urls")),
    path('inventory/', include("inventory.urls")),
    path('warehouses/', include("warehouses.urls")),
    path("raw-materials/", include("raw_materials.urls")),
    path("bom/", include("bom.urls")),
    path("maintenance/", include("maintenance.urls")),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )           