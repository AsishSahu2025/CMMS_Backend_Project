import random
import secrets
import string

from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import AuthenticationFailed, TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .authentication import CustomJWTAuthentication
from .models import Company, Engineer
from .serializers import CompanySerializer, EngineerSerializer
from datetime import timedelta
from django.utils import timezone

# ==========================================================
#                           HELPERS
# ==========================================================


def generate_plain_password(length=10):
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def get_tokens_for_company(company):
    if not company:
        raise AuthenticationFailed("Company not found.")

    refresh = RefreshToken()
    refresh["user_type"] = "company"
    refresh["company_id"] = company.pk

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


def get_tokens_for_engineer(engineer):
    if not engineer:
        raise AuthenticationFailed("Engineer not found.")

    refresh = RefreshToken()
    refresh["user_type"] = "engineer"
    refresh["engineer_id"] = engineer.pk
    refresh["company_id"] = engineer.company_id

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


def get_user_company(user):
    if isinstance(user, Engineer):
        return user.company
    return user


# ==========================================================
#                       COMPANY REGISTER
# ==========================================================


class CompanyRegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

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
#                       COMPANY LOGIN
# ==========================================================


class CompanyLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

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
                "user_type": "company",
                "token": token,
                "company": company_serializer.data,
            },
            status=status.HTTP_200_OK,
        )


# ==========================================================
#                       ENGINEER LOGIN
# ==========================================================


class EngineerLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        phone = request.data.get("phone")
        email = request.data.get("email")
        password = request.data.get("password")

        if not phone and not email:
            return Response(
                {
                    "success": False,
                    "message": "Provide either phone or email.",
                },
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
                {
                    "success": False,
                    "message": "Password is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        qs = Engineer.objects.filter(is_active=True).select_related("company")

        if email:
            email = email.strip().lower()
            engineer = qs.filter(email__iexact=email).order_by("-id").first()
        else:
            phone = phone.strip()
            engineer = qs.filter(phone=phone).order_by("-id").first()

        if not engineer:
            return Response(
                {
                    "success": False,
                    "message": "Engineer not found.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        if not engineer.password or engineer.password != password:
            return Response(
                {
                    "success": False,
                    "message": "Invalid password.",
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token = get_tokens_for_engineer(engineer)

        return Response(
            {
                "success": True,
                "message": "Engineer login successful.",
                "user_type": "engineer",
                "token": token,
                "engineer": {
                    "id": engineer.id,
                    "name": engineer.name,
                    "email": engineer.email,
                    "phone": engineer.phone,
                    "engineer_type": engineer.engineer_type,
                    "company_id": engineer.company_id,
                    "company_name": engineer.company.company_name,
                },
            },
            status=status.HTTP_200_OK,
        )


# ==========================================================
#                      ENGINEER LOGOUT
# ==========================================================


class EngineerLogoutView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {
                    "success": False,
                    "message": "Refresh token is required.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)

            if token.get("user_type") != "engineer":
                return Response(
                    {
                        "success": False,
                        "message": "Invalid engineer refresh token.",
                        "data": None,
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            if not token.get("engineer_id") or not token.get("company_id"):
                return Response(
                    {
                        "success": False,
                        "message": "Invalid engineer refresh token payload.",
                        "data": None,
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            token.blacklist()

            return Response(
                {
                    "success": True,
                    "message": "Engineer logout successful.",
                    "data": None,
                },
                status=status.HTTP_200_OK,
            )

        except TokenError:
            return Response(
                {
                    "success": False,
                    "message": "Invalid or expired refresh token.",
                    "data": None,
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )


# =============================================================
#                       ENGINEER REFRESH TOKEN
# =============================================================


class EngineerRefreshTokenView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {
                    "success": False,
                    "message": "Refresh token is required.",
                    "data": None,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            refresh = RefreshToken(refresh_token)

            if refresh.get("user_type") != "engineer":
                return Response(
                    {
                        "success": False,
                        "message": "Invalid engineer refresh token.",
                        "data": None,
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            engineer_id = refresh.get("engineer_id")
            company_id = refresh.get("company_id")

            if not engineer_id or not company_id:
                return Response(
                    {
                        "success": False,
                        "message": "Invalid refresh token payload.",
                        "data": None,
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            engineer = Engineer.objects.filter(
                id=engineer_id,
                company_id=company_id,
                is_active=True,
            ).first()

            if not engineer:
                return Response(
                    {
                        "success": False,
                        "message": "Engineer not found or inactive.",
                        "data": None,
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            return Response(
                {
                    "success": True,
                    "message": "Engineer access token refreshed successfully.",
                    "data": {
                        "access": str(refresh.access_token),
                    },
                },
                status=status.HTTP_200_OK,
            )

        except TokenError:
            return Response(
                {
                    "success": False,
                    "message": "Invalid or expired refresh token.",
                    "data": None,
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )


# ===============================================================
#                       COMPANY REFRESH ACCESS TOKEN
# ===============================================================


class CompanyRefreshTokenView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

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

            if refresh.get("user_type") != "company":
                return Response(
                    {
                        "success": False,
                        "message": "Invalid company refresh token.",
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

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

            return Response(
                {
                    "success": True,
                    "message": "Access token refreshed successfully.",
                    "access": str(refresh.access_token),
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
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if isinstance(request.user, Engineer):
            return Response(
                {
                    "success": False,
                    "message": "Only company can access this profile.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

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
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if isinstance(request.user, Engineer):
            return Response(
                {
                    "success": False,
                    "message": "Only company can use this logout endpoint.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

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
            token = RefreshToken(refresh_token)

            if token.get("user_type") != "company":
                return Response(
                    {
                        "success": False,
                        "message": "Invalid company refresh token.",
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            if token.get("company_id") != request.user.id:
                return Response(
                    {
                        "success": False,
                        "message": "Refresh token does not belong to this company.",
                    },
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            token.blacklist()

            return Response(
                {"success": True, "message": "Logout successful."},
                status=status.HTTP_200_OK,
            )

        except TokenError:
            return Response(
                {"success": False, "message": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )


# ===================================================
#                   FORGOT PASSWORD
# ===================================================


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        email = request.data.get("email")

        if not email:
            return Response(
                {"success": False, "message": "Email is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = email.strip().lower()
        company = Company.objects.filter(email__iexact=email).first()

        if company:
            otp = str(random.randint(100000, 999999))
            company.reset_otp = otp
            company.save(update_fields=["reset_otp"])

            try:
                send_mail(
                    subject="Password Reset OTP",
                    message=f"Your password reset OTP is {otp}.",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[company.email],
                )
            except Exception:
                pass

        return Response(
            {
                "success": True,
                "message": "If the email exists, an OTP has been sent.",
            },
            status=status.HTTP_200_OK,
        )


# ====================================================
#                   RESET PASSWORD
# ====================================================


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        email = request.data.get("email")
        otp = request.data.get("otp")
        new_password = request.data.get("new_password")
        confirm_password = request.data.get("confirm_password")

        if not email:
            return Response(
                {"success": False, "message": "Email is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not otp:
            return Response(
                {"success": False, "message": "OTP is required."},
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

        email = email.strip().lower()
        company = Company.objects.filter(email__iexact=email).first()

        if not company:
            return Response(
                {"success": False, "message": "Invalid email or OTP."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not company.reset_otp or company.reset_otp != otp:
            return Response(
                {"success": False, "message": "Invalid email or OTP."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        company.password = new_password
        company.reset_otp = None
        company.save(update_fields=["password", "reset_otp"])

        return Response(
            {"success": True, "message": "Password reset successfully."},
            status=status.HTTP_200_OK,
        )


# ==========================================================
#                       ENGINEER CRUD
# ==========================================================


class EngineerListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Only company can list engineers
        if isinstance(request.user, Engineer):
            return Response(
                {
                    "success": False,
                    "message": "Only company can list engineers.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        company = get_user_company(request.user)

        qs = (
            Engineer.objects.filter(company=company)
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
            context={"company": company, "request": request},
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
        # Only company can create engineers
        if isinstance(request.user, Engineer):
            return Response(
                {
                    "success": False,
                    "message": "Only company can create engineers.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        company = get_user_company(request.user)

        data = (
            request.data.copy()
            if hasattr(request.data, "copy")
            else dict(request.data)
        )

        # Use secure random password
        plain_password = generate_plain_password()
        data["password"] = plain_password

        serializer = EngineerSerializer(
            data=data,
            context={"company": company, "request": request},
        )
        serializer.is_valid(raise_exception=True)
        engineer = serializer.save(company=company)

        return Response(
            {
                "success": True,
                "message": "Engineer added successfully.",
                "data": EngineerSerializer(
                    engineer,
                    context={"company": company, "request": request},
                ).data,
                "generated_password": plain_password,
            },
            status=status.HTTP_201_CREATED,
        )

# =========================================================
#                      ENGINEER DETAIL
# =========================================================
class EngineerDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser,
    ]

    def get(self, request, pk):
        company = get_user_company(request.user)

        engineer = get_object_or_404(
            Engineer.objects.select_related(
                "company",
                "service_provider",
            ),
            pk=pk,
            company=company,
        )

        if (
            isinstance(request.user, Engineer)
            and request.user.id != engineer.id
        ):
            return Response(
                {
                    "success": False,
                    "message": "You can only view your own profile.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = EngineerSerializer(
            engineer,
            context={
                "company": company,
                "request": request,
            },
        )

        return Response(
            {
                "success": True,
                "message": "Engineer details retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        company = get_user_company(request.user)

        engineer = get_object_or_404(
            Engineer,
            pk=pk,
            company=company,
        )

        if (
            isinstance(request.user, Engineer)
            and request.user.id != engineer.id
        ):
            return Response(
                {
                    "success": False,
                    "message": "You can only update your own profile.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = EngineerSerializer(
            engineer,
            data=request.data,
            partial=True,
            context={
                "company": company,
                "request": request,
            },
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            {
                "success": True,
                "message": "Engineer profile updated successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request, pk):
        return self.put(request, pk)


# ========================================================
#                     ENGINEER FORGOT PASSWORD
# ========================================================

class EngineerForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        email = request.data.get("email")

        if not email:
            return Response(
                {
                    "success": False,
                    "message": "Email is required.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        email = email.strip().lower()

        engineer = Engineer.objects.filter(
            email__iexact=email,   
            is_active=True
        ).order_by("-id").first()

        if engineer:
            otp = str(random.randint(100000, 999999))

            engineer.reset_otp = otp
            engineer.reset_otp_created_at = timezone.now()
            engineer.save(
                update_fields=[
                    "reset_otp",
                    "reset_otp_created_at"
                ]
            )

            try:
                send_mail(
                    subject="Engineer Password Reset OTP",
                    message=(
                        f"Hello {engineer.name},\n\n"
                        f"Your password reset OTP is: {otp}\n\n"
                        "This OTP is valid for 10 minutes."
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[engineer.email],
                    fail_silently=False
                )
            except Exception:
                pass

        return Response(
            {
                "success": True,
                "message": "If the email exists, an OTP has been sent.",
                "data": None
            },
            status=status.HTTP_200_OK
        )

# =========================================================
#                     ENGINEER RESET PASSWORD
# =========================================================

class EngineerResetPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        email = request.data.get("email")
        otp = request.data.get("otp")
        new_password = request.data.get("new_password")
        confirm_password = request.data.get("confirm_password")

        if not all([email, otp, new_password, confirm_password]):
            return Response(
                {
                    "success": False,
                    "message": "Email, OTP, new password and confirm password are required.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if new_password != confirm_password:
            return Response(
                {
                    "success": False,
                    "message": "New password and confirm password do not match.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        email = email.strip().lower()

        engineer = Engineer.objects.filter(
            email__iexact=email,
            is_active=True
        ).order_by("-id").first()

        if not engineer or not engineer.reset_otp:
            return Response(
                {
                    "success": False,
                    "message": "Invalid email or OTP.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if engineer.reset_otp != str(otp).strip():
            return Response(
                {
                    "success": False,
                    "message": "Invalid OTP.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if not engineer.reset_otp_created_at:
            return Response(
                {
                    "success": False,
                    "message": "OTP is invalid. Please request a new OTP.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if timezone.now() > engineer.reset_otp_created_at + timedelta(minutes=10):
            engineer.reset_otp = None
            engineer.reset_otp_created_at = None
            engineer.save(
                update_fields=[
                    "reset_otp",
                    "reset_otp_created_at"
                ]
            )

            return Response(
                {
                    "success": False,
                    "message": "OTP has expired. Please request a new OTP.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        engineer.password = new_password
        engineer.reset_otp = None
        engineer.reset_otp_created_at = None
        engineer.save(
            update_fields=[
                "password",
                "reset_otp",
                "reset_otp_created_at"
            ]
        )

        return Response(
            {
                "success": True,
                "message": "Engineer password reset successfully.",
                "data": None
            },
            status=status.HTTP_200_OK
        )

# =========================================================
#                     ENGINEER FORGOT PASSWORD
# =========================================================
class EngineerForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        email = request.data.get("email")

        if not email:
            return Response(
                {
                    "success": False,
                    "message": "Email is required.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        email = email.strip().lower()

        engineer = Engineer.objects.filter(
            email__iexact=email,
            is_active=True
        ).order_by("-id").first()

        if engineer:
            otp = str(random.randint(100000, 999999))

            engineer.reset_otp = otp
            engineer.reset_otp_created_at = timezone.now()
            engineer.save(
                update_fields=[
                    "reset_otp",
                    "reset_otp_created_at"
                ]
            )

            try:
                send_mail(
                    subject="Engineer Password Reset OTP",
                    message=(
                        f"Hello {engineer.name},\n\n"
                        f"Your password reset OTP is: {otp}\n\n"
                        "This OTP is valid for 10 minutes."
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[engineer.email],
                    fail_silently=False
                )
            except Exception:
                pass

        return Response(
            {
                "success": True,
                "message": "If the email exists, an OTP has been sent.",
                "data": None
            },
            status=status.HTTP_200_OK
        )

# =========================================================
#                     ENGINEER RESET PASSWORD
# =========================================================
class EngineerResetPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        email = request.data.get("email")
        otp = request.data.get("otp")
        new_password = request.data.get("new_password")
        confirm_password = request.data.get("confirm_password")

        if not all([email, otp, new_password, confirm_password]):
            return Response(
                {
                    "success": False,
                    "message": "Email, OTP, new password and confirm password are required.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if new_password != confirm_password:
            return Response(
                {
                    "success": False,
                    "message": "New password and confirm password do not match.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        email = email.strip().lower()

        engineer = Engineer.objects.filter(
            email__iexact=email,
            is_active=True
        ).order_by("-id").first()

        if not engineer or not engineer.reset_otp:
            return Response(
                {
                    "success": False,
                    "message": "Invalid email or OTP.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if engineer.reset_otp != str(otp).strip():
            return Response(
                {
                    "success": False,
                    "message": "Invalid OTP.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if not engineer.reset_otp_created_at:
            return Response(
                {
                    "success": False,
                    "message": "OTP is invalid. Please request a new OTP.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if timezone.now() > engineer.reset_otp_created_at + timedelta(minutes=10):
            engineer.reset_otp = None
            engineer.reset_otp_created_at = None
            engineer.save(
                update_fields=[
                    "reset_otp",
                    "reset_otp_created_at"
                ]
            )

            return Response(
                {
                    "success": False,
                    "message": "OTP has expired. Please request a new OTP.",
                    "data": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        engineer.password = new_password
        engineer.reset_otp = None
        engineer.reset_otp_created_at = None
        engineer.save(
            update_fields=[
                "password",
                "reset_otp",
                "reset_otp_created_at"
            ]
        )

        return Response(
            {
                "success": True,
                "message": "Engineer password reset successfully.",
                "data": None
            },
            status=status.HTTP_200_OK
        )