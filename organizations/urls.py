from django.urls import path

from .views import (
    CompanyRefreshTokenView,
    CompanyRegisterView,
    CompanyLoginView,
    CompanyProfileView,
    CompanyLogoutView,
    EngineerDetailAPIView,
    EngineerListCreateAPIView
)

urlpatterns = [
    path("registration/", CompanyRegisterView.as_view(), name="company-registration",),
    path("login/", CompanyLoginView.as_view(), name="company-login",),
    path("logout/", CompanyLogoutView.as_view(), name="company-logout"),
    path("profile/", CompanyProfileView.as_view(), name="company-profile",),
    path("refresh/", CompanyRefreshTokenView.as_view(), name="company-refresh-token",),
    path("engineers/",EngineerListCreateAPIView.as_view(),name="engineer-list-create",),
    path("engineers/<int:pk>/",EngineerDetailAPIView.as_view(),name="engineer-detail",),
]