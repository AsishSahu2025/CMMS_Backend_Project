import random
from django.contrib.auth.hashers import check_password
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import AuthenticationFailed, TokenError
from .models import Company, Engineer
from .serializers import CompanySerializer, EngineerSerializer
from .authentication import CustomJWTAuthentication
from django.core.mail import send_mail
from django.conf import settings
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from django.shortcuts import get_object_or_404

# ==========================================================
#                           JWT TOKEN
# ==========================================================


def get_tokens_for_company(company):
    if not company:
        raise AuthenticationFailed("Company not found.")

    refresh = RefreshToken()
    refresh["company_id"] = company.pk

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


# ==========================================================
#                       COMPANY REGISTER
# ==========================================================


class CompanyRegisterView(APIView):

    def post(self, request):

        serializer = CompanySerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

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

        if not phone and not email:
            return Response(
                {"success": False, "message": "Provide either phone or email."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if phone and email:
            return Response(
                {
                    "success": False,
                    "message": "Provide either phone or email, not both.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not password:
            return Response(
                {"success": False, "message": "Password is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if email:
            email = email.strip().lower()
            company = Company.objects.filter(email__iexact=email).first()
        else:
            phone = phone.strip()
            company = Company.objects.filter(phone=phone).first()

        if not company:
            return Response(
                {"success": False, "message": "Company not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if company.password != password:
            return Response(
                {"success": False, "message": "Invalid password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token = get_tokens_for_company(company)

        company_serializer = CompanySerializer(company)

        return Response(
            {
                "success": True,
                "message": "Login successful.",
                "token": token,
                "company": company_serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ===============================================================
#                       REFRESH ACCESS TOKEN
# ===============================================================


class CompanyRefreshTokenView(APIView):

    def post(self, request):

        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {
                    "success": False,
                    "message": "Refresh token is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            refresh = RefreshToken(refresh_token)

            company_id = refresh.get("company_id")

            if not company_id:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid refresh token.",
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            company = Company.objects.filter(id=company_id).first()

            if not company:
                return Response(
                    {
                        "success": False,
                        "message": "Company not found.",
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )

            access_token = refresh.access_token

            return Response(
                {
                    "success": True,
                    "message": "Access token refreshed successfully.",
                    "access": str(access_token),
                },
                status=status.HTTP_200_OK,
            )

        except TokenError:
            return Response(
                {
                    "success": False,
                    "message": "Invalid or expired refresh token.",
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )


# ==========================================================
#                          PROFILE
# ==========================================================


class CompanyProfileView(APIView):

    authentication_classes = [CustomJWTAuthentication]

    def get(self, request):

        serializer = CompanySerializer(request.user)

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
                {"success": True, "message": "Logout successful."},
                status=status.HTTP_200_OK,
            )

        except Exception:
            return Response(
                {"success": False, "message": "Invalid refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )


# ===================================================
#                   FORGOT PASSWORD
# ===================================================


class ForgotPasswordView(APIView):

    def post(self, request):

        email = request.data.get("email")

        if not email:
            return Response(
                {"success": False, "message": "Email is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        company = Company.objects.filter(email=email).first()

        if not company:
            return Response(
                {"success": False, "message": "Company not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        otp = str(random.randint(100000, 999999))

        company.reset_otp = otp
        company.save()

        send_mail(
            subject="Password Reset OTP",
            message=f"Your password reset OTP is {otp}.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[company.email],
        )

        return Response(
            {"success": True, "message": "OTP sent successfully."},
            status=status.HTTP_200_OK,
        )


# ====================================================
#                   RESET PASSWORD
# ====================================================


class ResetPasswordView(APIView):

    def post(self, request):

        email = request.data.get("email")
        otp = request.data.get("otp")
        new_password = request.data.get("new_password")
        confirm_password = request.data.get("confirm_password")

        if not email:
            return Response(
                {
                    "success": False,
                    "message": "Email is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not otp:
            return Response(
                {
                    "success": False,
                    "message": "OTP is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not new_password:
            return Response(
                {"success": False, "message": "New Password is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not confirm_password:
            return Response(
                {"success": False, "message": "Confirm password is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if new_password != confirm_password:
            return Response(
                {"success": False, "message": "Passwords do not match"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        company = Company.objects.filter(email=email).first()

        if not company:
            return Response(
                {"success": False, "message": "Company not found"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if company.reset_otp != otp:
            return Response(
                {"success": False, "message": "Invalid OTP."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        company.password = new_password

        company.reset_otp = None

        company.save()

        return Response(
            {"success": True, "message": "Password reset successfully."},
            status=status.HTTP_200_OK,
        )


class EngineerListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = (
            Engineer.objects.filter(company=request.user)
            .select_related("company", "service_provider")
            .order_by("-created_at")
        )

        engineer_type = request.query_params.get("engineer_type")
        if engineer_type:
            qs = qs.filter(engineer_type=engineer_type.upper())

        is_active = request.query_params.get("is_active")
        if is_active is not None:
            if is_active.lower() in ["true", "1"]:
                qs = qs.filter(is_active=True)
            elif is_active.lower() in ["false", "0"]:
                qs = qs.filter(is_active=False)
            else:
                return Response(
                    {
                        "success": False,
                        "message": "is_active must be true, false, 1 or 0.",
                        "data": None,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        service_provider_id = request.query_params.get("service_provider")
        if service_provider_id:
            qs = qs.filter(service_provider_id=service_provider_id)

        search = request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(phone__icontains=search)
                | Q(email__icontains=search)
                | Q(service_provider__name__icontains=search)
            )

        serializer = EngineerSerializer(
            qs,
            many=True,
            context={"company": request.user},
        )

        return Response(
            {
                "success": True,
                "message": "Engineers retrieved successfully.",
                "count": qs.count(),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = EngineerSerializer(
            data=request.data,
            context={"company": request.user},
        )

        serializer.is_valid(raise_exception=True)

        engineer = serializer.save(company=request.user)

        return Response(
            {
                "success": True,
                "message": "Engineer added successfully.",
                "data": EngineerSerializer(
                    engineer,
                    context={"company": request.user},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


class EngineerDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        engineer = get_object_or_404(
            Engineer.objects.select_related(
                "company",
                "service_provider",
            ),
            pk=pk,
            company=request.user,
        )

        serializer = EngineerSerializer(
            engineer,
            context={"company": request.user},
        )

        return Response(
            {
                "success": True,
                "message": "Engineer details retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )
