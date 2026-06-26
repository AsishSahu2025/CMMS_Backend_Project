from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.exceptions import AuthenticationFailed
from .models import *

class CustomJWTAuthentication(JWTAuthentication):

    def get_user(self, validated_token):
        user_id = validated_token.get("user_id")
       

        if user_id is None:
            raise AuthenticationFailed("Invalid token: user_id not found")

        try:
            user = Company.objects.get(id=user_id)
        except Company.DoesNotExist:
            raise AuthenticationFailed("User not found")

        return user