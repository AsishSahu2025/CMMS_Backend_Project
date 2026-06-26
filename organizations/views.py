from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.response import Response
from .serializer import *

#--------------------------- Get JWT Tokens For User ---------------------------#
def get_tokens_for_user(user):
    if not user:
      raise AuthenticationFailed("User Not Found")

    refresh = RefreshToken.for_user(user)

    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }
#-------------------------------------------------------------------------------#
# Create your views here.
#======================================== Company Views ========================================#
class CompanyRegisterViews(APIView):
    def post(self,request):
        serializer = CompanySeriaizer(data = request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"message":"Company Registerd."})

#------------------------------------------------------------------------------------------------
class CompanyLoginViews(APIView):
    def post(self,request):
        
        phone = request.data.get("phone")
        email = request.data.get("email")
        password = request.data.get("password")
        
        if (not phone and not email) or (phone and email):
            return Response({"error": "Provide either phone or email, not both."},status=status.HTTP_400_BAD_REQUEST)
        
        if not password:
            return Response({"error": "Password is required."},status=status.HTTP_400_BAD_REQUEST)
        
        if email:
            company = Company.objects.filter(email=email).first()
        else:
            company = Company.objects.filter(phone=phone).first()

        if not company:
            return Response({"error": "Company not found."},status=status.HTTP_404_NOT_FOUND)
        print(type(company.password),type(password))
        
        if not company.password == password:
            return Response({"error": "Invalid password."},status=status.HTTP_401_UNAUTHORIZED)
        
        token = get_tokens_for_user(company)
        return Response({"Token":token},status=201)
            
            
       
class ComapnyProfileView(APIView):
    def get(self,request):
        try:
            serializer = CompanySeriaizer(request.user)
        except Exception as e:
            return Response({"error":e})
        return Response({"message":serializer.data})    
