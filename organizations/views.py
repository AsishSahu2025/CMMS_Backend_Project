from django.contrib.auth.hashers import check_password

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from .models import Company
from .serializers import CompanySerializer
from .authentication import CustomJWTAuthentication

# ==========================================================
#                           JWT TOKEN
# ==========================================================

def get_tokens_for_user(user):

    if not user:
        raise AuthenticationFailed(
            "Company not found."
        )

    refresh = RefreshToken.for_user(user)

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


# ==========================================================
#                       COMPANY REGISTER
# ==========================================================

class CompanyRegisterView(APIView):

    def post(self, request):

        serializer = CompanySerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Company registered successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


# ==========================================================
#                           LOGIN
# ==========================================================

class CompanyLoginView(APIView):

    def post(self, request):

        phone = request.data.get("phone")
        email = request.data.get("email")
        password = request.data.get("password")

        if (not phone and not email) or (phone and email):
            return Response(
                {
                    "success": False,
                    "message": "Provide either phone or email."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not password:
            return Response(
                {
                    "success": False,
                    "message": "Password is required."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if email:
            company = Company.objects.filter(email=email).first()
        else:
            company = Company.objects.filter(phone=phone).first()

        if not company:
            return Response(
                {
                    "success": False,
                    "message": "Company not found."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        if company.password != password:
            return Response(
                {
                    "success": False,
                    "message": "Invalid password."
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token = get_tokens_for_user(company)

        return Response(
            {
                "success": True,
                "message": "Login successful.",
                "token": token,
            },
            status=status.HTTP_200_OK,
        )

# ==========================================================
#                          PROFILE
# ==========================================================

class CompanyProfileView(APIView):

    authentication_classes = [CustomJWTAuthentication]

    def get(self, request):

        serializer = CompanySerializer(
            request.user
        )

        return Response(
            {
                "success": True,
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

# ===============================================================
#                           COMPANY LOGOUT
# ===============================================================
class CompanyLogoutView(APIView):
    authentication_classes = [CustomJWTAuthentication]

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()

            return Response(
                {
                    "success": True,
                    "message": "Logout successful."
                },
                status=status.HTTP_200_OK,
            )

        except Exception:
            return Response(
                {
                    "success": False,
                    "message": "Invalid refresh token."
                },
                status=status.HTTP_400_BAD_REQUEST,
            ) 