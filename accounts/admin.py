from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    Role,
    User,
    Department,
    EmployeeProfile,
    LoginHistory,
    PasswordResetOTP
)


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "created_at",
    )
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        "id",
        "username",
        "email",
        "phone",
        "role",
        "is_active",
        "is_staff",
        "is_deleted",
        "created_at",
    )

    list_filter = (
        "role",
        "is_active",
        "is_staff",
        "is_superuser",
        "is_deleted",
    )

    search_fields = (
        "username",
        "email",
        "phone",
    )

    ordering = ("-created_at",)

    fieldsets = UserAdmin.fieldsets + (
        (
            "CMMS Information",
            {
                "fields": (
                    "role",
                    "phone",
                    "profile_image",
                    "is_deleted",
                )
            },
        ),
    )


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "created_at",
    )

    search_fields = ("name",)
    ordering = ("name",)


@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "employee_id",
        "user",
        "department",
        "designation",
        "joining_date",
    )

    list_filter = (
        "department",
        "designation",
        "joining_date",
    )

    search_fields = (
        "employee_id",
        "user__username",
        "user__email",
        "designation",
    )

    ordering = ("employee_id",)


@admin.register(LoginHistory)
class LoginHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "ip_address",
        "login_time",
    )

    list_filter = (
        "login_time",
    )

    search_fields = (
        "user__username",
        "ip_address",
    )

    ordering = ("-login_time",)

    readonly_fields = (
        "user",
        "ip_address",
        "user_agent",
        "login_time",
    )


@admin.register(PasswordResetOTP)
class PasswordResetOTPAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "otp",
        "is_verified",
        "expires_at",
        "created_at",
    )

    list_filter = (
        "is_verified",
        "created_at",
    )

    search_fields = (
        "user__username",
        "otp",
    )

    ordering = ("-created_at",)

    readonly_fields = (
        "created_at",
    )