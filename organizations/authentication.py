from rest_framework_simplejwt.authentication import JWTAuthentication  # type: ignore[import]
from rest_framework.exceptions import AuthenticationFailed  # type: ignore[import]
from .models import *

class CustomJWTAuthentication(JWTAuthentication):
   # def authenticate(self, request):
   #     return super().authenticate(request)
    
    def get_user(self, validated_token):
        user_id = validated_token.get("user_id")
        if user_id is None:
            raise AuthenticationFailed("Invalid token: user_id not found")

        try:
            user = Company.objects.get(id=user_id)
        except Company.DoesNotExist:
            raise AuthenticationFailed("User not found")

        return user