from rest_framework import serializers

from maintenance.models import ServiceProvider
from .models import Company, Engineer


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

class EngineerSerializer(serializers.ModelSerializer):

    service_provider = serializers.PrimaryKeyRelatedField(
        queryset=ServiceProvider.objects.none(),
        required=False,
        allow_null=True,
    )

    password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
    )

    profile_photo_url = serializers.SerializerMethodField()

    class Meta:
        model = Engineer
        fields = [
            "id",
            "name",
            "phone",
            "email",
            "password",
            "profile_photo",
            "profile_photo_url",
            "engineer_type",
            "service_provider",
            "is_active",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "profile_photo_url",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        company = self.context.get("company")

        if company:
            self.fields["service_provider"].queryset = (
                ServiceProvider.objects.filter(
                    company=company,
                    is_active=True,
                )
            )

    def get_profile_photo_url(self, obj):
        request = self.context.get("request")

        if obj.profile_photo:
            url = obj.profile_photo.url

            if request:
                return request.build_absolute_uri(url)

            return url

        return None

    def validate_phone(self, value):
        if not value:
            return value

        company = self.context["company"]

        qs = Engineer.objects.filter(
            company=company,
            phone=value,
        )

        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError(
                "An engineer with this phone number already exists."
            )

        return value

    def validate_email(self, value):
        if not value:
            return value

        company = self.context["company"]

        qs = Engineer.objects.filter(
            company=company,
            email__iexact=value,
        )

        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError(
                "An engineer with this email already exists."
            )

        return value

    def validate(self, attrs):
        request = self.context.get("request")
        company = self.context["company"]

        if isinstance(request.user, Engineer):
            restricted_fields = {
                "password",
                "engineer_type",
                "service_provider",
                "is_active",
            }

            submitted_fields = set(self.initial_data.keys())
            restricted_submitted = (
                submitted_fields & restricted_fields
            )

            if restricted_submitted:
                raise serializers.ValidationError({
                    field: "You are not allowed to update this field."
                    for field in restricted_submitted
                })

        if attrs.get("password") == "":
            attrs.pop("password", None)

        engineer_type = attrs.get(
            "engineer_type",
            getattr(self.instance, "engineer_type", None),
        )

        service_provider = attrs.get(
            "service_provider",
            getattr(self.instance, "service_provider", None),
        )

        if engineer_type == Engineer.EngineerType.IN_HOUSE:
            if service_provider:
                raise serializers.ValidationError({
                    "service_provider": (
                        "Service provider is not allowed "
                        "for an in-house engineer."
                    )
                })

        elif engineer_type == Engineer.EngineerType.THIRD_PARTY:
            if not service_provider:
                raise serializers.ValidationError({
                    "service_provider": (
                        "Service provider is required "
                        "for a third-party engineer."
                    )
                })

            if service_provider.company_id != company.id:
                raise serializers.ValidationError({
                    "service_provider": (
                        "Service provider does not belong "
                        "to your company."
                    )
                })

        return attrs
