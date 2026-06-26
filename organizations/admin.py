from django.contrib import admin
from .models import *

# Register your models here.
@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['id',"company_name","email","phone","password","created_at","updated_at"]