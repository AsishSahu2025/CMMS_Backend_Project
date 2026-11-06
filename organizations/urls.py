from django.urls import path

from .views import (
    CompanyRefreshTokenView,
    CompanyRegisterView,
    CompanyLoginView,
    CompanyProfileView,
    CompanyLogoutView,
    ForgotPasswordView,
    ResetPasswordView,
    EngineerDetailAPIView,
    EngineerListCreateAPIView,
    EngineerLoginView,
    EngineerLogoutView,
    EngineerRefreshTokenView,
    EngineerForgotPasswordView,
    EngineerResetPasswordView,
)

urlpatterns = [
    path("registration/", CompanyRegisterView.as_view(), name="company-registration"),
    path("login/", CompanyLoginView.as_view(), name="company-login"),
    path("logout/", CompanyLogoutView.as_view(), name="company-logout"),
    path("profile/", CompanyProfileView.as_view(), name="company-profile"),
    path("refresh/", CompanyRefreshTokenView.as_view(), name="company-refresh-token"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="forgot-password"),
    path("reset-password/", ResetPasswordView.as_view(), name="reset-password"),

    path("engineers/", EngineerListCreateAPIView.as_view(), name="engineer-list-create"),
    path("engineers/<int:pk>/", EngineerDetailAPIView.as_view(), name="engineer-detail"),
    path("engineer/login/", EngineerLoginView.as_view(), name="engineer-login"),
    path("engineer/logout/", EngineerLogoutView.as_view(), name="engineer-logout"),
    path("engineer/refresh/", EngineerRefreshTokenView.as_view(), name="engineer-refresh-token"),
    path("engineer/forgot-password/", EngineerForgotPasswordView.as_view(), name="engineer-forgot-password"),
    path("engineer/reset-password/", EngineerResetPasswordView.as_view(), name="engineer-reset-password"),
]