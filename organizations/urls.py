from django.urls import path

from .views import (
    CompanyRegisterView,
    CompanyLoginView,
    CompanyProfileView,
    CompanyLogoutView
)

urlpatterns = [
    path("registration/", CompanyRegisterView.as_view(), name="company-registration",),
    path("login/", CompanyLoginView.as_view(), name="company-login",),
    path("logout/", CompanyLogoutView.as_view(), name="company-logout"),
    path("profile/", CompanyProfileView.as_view(), name="company-profile",),
]