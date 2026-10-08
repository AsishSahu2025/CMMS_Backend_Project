from rest_framework import serializers
from .models import Company


class CompanySerializer(serializers.ModelSerializer):

    class Meta:
        model = Company
        exclude = ("reset_otp",)
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
        )

    def validate_company_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError("Company name is required.")

        return value

    def validate_email(self, value):
        value = value.strip().lower()

        if not value:
            raise serializers.ValidationError("Email is required.")

        queryset = Company.objects.filter(email__iexact=value)

        if self.instance:
            queryset = queryset.exclude(id=self.instance.id)

        if queryset.exists():
            raise serializers.ValidationError("Email already exists.")

        return value

    def validate_phone(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError("Phone number is required.")

        if not value.isdigit():
            raise serializers.ValidationError("Phone number must contain only digits.")

        if len(value) != 10:
            raise serializers.ValidationError("Phone number must be exactly 10 digits.")

        queryset = Company.objects.filter(phone=value)

        if self.instance:
            queryset = queryset.exclude(id=self.instance.id)

        if queryset.exists():
            raise serializers.ValidationError("Phone number already exists.")

        return value

    def validate_password(self, value):
        if not value:
            raise serializers.ValidationError("Password is required.")

        if len(value) < 8:
            raise serializers.ValidationError("Password must be at least 8 characters.")

        return value
