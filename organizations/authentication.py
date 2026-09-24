from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import Company


class CustomJWTAuthentication(JWTAuthentication):

    def get_user(self, validated_token):

        company_id = validated_token.get("company_id")

        if company_id is None:
            raise AuthenticationFailed(
                "Invalid token."
            )

        try:
            return Company.objects.get(id=company_id)

        except Company.DoesNotExist:
            raise AuthenticationFailed(
                "Company not found."
            )