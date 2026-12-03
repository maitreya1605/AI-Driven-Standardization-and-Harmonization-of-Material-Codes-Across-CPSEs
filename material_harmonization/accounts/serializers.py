from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()


class UserProfileSerializer(serializers.ModelSerializer):
    organization_code = serializers.CharField(
        source='organization.organization_code', read_only=True, default=None
    )
    organization_name = serializers.CharField(
        source='organization.name', read_only=True, default=None
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'organization',
            'organization_code',
            'organization_name',
            'role',
            'phone',
            'is_active',
            'date_joined',
        ]
        read_only_fields = ['id', 'role', 'organization', 'is_active', 'date_joined']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'password',
            'first_name',
            'last_name',
            'organization',
            'role',
            'phone',
        ]

    def validate_role(self, value):
        # Prevent self-registration as SUPERADMIN
        if value == User.Role.SUPERADMIN:
            raise serializers.ValidationError('Cannot self-register as SUPERADMIN.')
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['username'] = user.username
        token['role'] = user.role
        token['organization_id'] = user.organization_id
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserProfileSerializer(self.user).data
        return data

