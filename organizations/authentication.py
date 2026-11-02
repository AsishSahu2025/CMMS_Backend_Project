from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import Company, Engineer


class CustomJWTAuthentication(JWTAuthentication):

    def get_user(self, validated_token):
        user_type = validated_token.get("user_type")

        if user_type == "engineer":
            engineer_id = validated_token.get("engineer_id")
            company_id = validated_token.get("company_id")

            if not engineer_id or not company_id:
                raise AuthenticationFailed("Invalid engineer token.")

            try:
                engineer = Engineer.objects.get(
                    id=engineer_id, company_id=company_id, is_active=True
                )
                return engineer

            except Engineer.DoesNotExist:
                raise AuthenticationFailed("Engineer not found or inactive.")

        elif user_type == "company":
            company_id = validated_token.get("company_id")

            if not company_id:
                raise AuthenticationFailed("Invalid company token.")

            try:
                return Company.objects.get(id=company_id)

            except Company.DoesNotExist:
                raise AuthenticationFailed("Company not found.")

        raise AuthenticationFailed("Invalid user type in token.")
