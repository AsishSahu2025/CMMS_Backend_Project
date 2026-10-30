from django.urls import path
from .views import (
    MaintenanceOverviewAPIView,
    MaintenanceTicketListCreateAPIView,
    MaintenanceTicketDetailAPIView,
    AssignEngineerAPIView,
    ServiceProviderDetailAPIView,
    ServiceProviderListCreateAPIView,
    TicketVisitCheckInAPIView,
    TicketVisitCheckOutAPIView,
    TicketAddUpdateAPIView,
    TicketAttachmentListCreateAPIView,
    TicketSparePartListCreateAPIView,
    ResolveTicketAPIView,
)

urlpatterns = [
    path("overview/", MaintenanceOverviewAPIView.as_view(), name="maintenance-overview"),
    path("tickets/", MaintenanceTicketListCreateAPIView.as_view(), name="maintenance-ticket-list-create"),
    path("tickets/<int:pk>/", MaintenanceTicketDetailAPIView.as_view(), name="maintenance-ticket-detail"),
    path("tickets/<int:pk>/assign-engineer/", AssignEngineerAPIView.as_view(), name="maintenance-assign-engineer"),
    path("tickets/<int:pk>/check-in/", TicketVisitCheckInAPIView.as_view(), name="maintenance-check-in"),
    path("tickets/<int:pk>/check-out/", TicketVisitCheckOutAPIView.as_view(), name="maintenance-check-out"),
    path("tickets/<int:pk>/updates/", TicketAddUpdateAPIView.as_view(), name="maintenance-add-update"),
    path("tickets/<int:pk>/attachments/", TicketAttachmentListCreateAPIView.as_view(), name="maintenance-attachments"),
    path("tickets/<int:pk>/spare-parts/", TicketSparePartListCreateAPIView.as_view(), name="maintenance-spare-parts"),
    path("tickets/<int:pk>/resolve/", ResolveTicketAPIView.as_view(), name="maintenance-resolve"),
    path("service-providers/", ServiceProviderListCreateAPIView.as_view(), name="service-provider-list-create",),
    path("service-providers/<int:pk>/", ServiceProviderDetailAPIView.as_view(), name="service-provider-detail",),
]