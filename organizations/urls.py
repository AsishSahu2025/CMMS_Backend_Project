from django.urls import path
from .views import *

urlpatterns = [
    path("registration/",CompanyRegisterViews.as_view()),
    path("login/",CompanyLoginViews.as_view()),
    path("profile/",ComapnyProfileView.as_view()), 
]
