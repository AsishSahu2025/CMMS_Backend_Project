from rest_framework import serializers
from .models import *


class ProductCreateSerializer(serializers.ModelSerializer):

    class Meta:
        models = Product
        fields = "__all__"
