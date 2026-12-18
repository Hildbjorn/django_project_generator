"""Сериализаторы API."""

# feature:auth_custom
from rest_framework import serializers

from users.models import Profile
# /feature:auth_custom
# feature:auth_standard
from django.contrib.auth.models import User
from rest_framework import serializers
# /feature:auth_standard


# feature:auth_custom
class ProfileSerializer(serializers.ModelSerializer):
    """Публичные данные профиля текущего пользователя."""

    class Meta:
        model = Profile
        fields = (
            'id',
            'email',
            'nic_name',
            'first_name',
            'middle_name',
            'last_name',
            'phone',
            'company',
            'position',
            'reg_number',
            'date_joined',
        )
        read_only_fields = fields
# /feature:auth_custom


# feature:auth_standard
class ProfileSerializer(serializers.ModelSerializer):
    """Публичные данные текущего пользователя."""

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'date_joined',
        )
        read_only_fields = fields
# /feature:auth_standard
