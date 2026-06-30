from django.urls import path
from .views import *

urlpatterns = [
    path("company-reg/",CompanyRegisterViews.as_view()),
    path("company-login/",CompanyLoginViews.as_view()),
    path("company-profile/",ComapnyProfileView.as_view()), 
]
