from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken

from apps.crm.models import Student, Teacher
from apps.users.models import Role, User


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = (
            'id', 'email', 'first_name', 'last_name', 'patronymic', 'full_name',
            'phone', 'role', 'date_of_birth', 'date_joined',
        )
        read_only_fields = ('id', 'email', 'role', 'date_joined')


class UserWriteSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, validators=[validate_password])

    class Meta:
        model = User
        fields = (
            'id', 'email', 'password', 'first_name', 'last_name', 'patronymic',
            'phone', 'role', 'date_of_birth', 'is_active', 'is_staff', 'date_joined',
        )
        read_only_fields = ('id', 'date_joined')

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        return User.objects.create_user(password=password, **validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class MeUpdateSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'patronymic', 'full_name', 'phone', 'date_of_birth')
        read_only_fields = ('id', 'email', 'full_name')


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_repeat = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = (
            'email', 'password', 'password_repeat', 'first_name', 'last_name',
            'patronymic', 'phone', 'role', 'date_of_birth',
        )
        extra_kwargs = {
            'first_name': {'required': True},
            'last_name': {'required': True},
            'phone': {'required': True},
        }

    def validate_role(self, value):
        if value not in (Role.STUDENT, Role.TEACHER):
            raise serializers.ValidationError('Регистрация доступна только для учителя или ученика.')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password_repeat'):
            raise serializers.ValidationError({'password_repeat': 'Пароли не совпадают.'})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create_user(password=password, **validated_data)
        if user.role == Role.TEACHER:
            Teacher.objects.create(user=user)
        else:
            Student.objects.create(user=user)
        return user


class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['role'] = user.role
        token['full_name'] = user.full_name
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])

    def validate_old_password(self, value):
        if not self.context['request'].user.check_password(value):
            raise serializers.ValidationError('Неверный текущий пароль.')
        return value

    def update(self, instance, validated_data):
        instance.set_password(validated_data['new_password'])
        instance.save(update_fields=['password'])
        return instance


class RefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        token = RefreshToken(attrs['refresh'], verify=False)
        if BlacklistedToken.objects.filter(token__jti=token['jti']).exists():
            raise TokenError('Token is blacklisted')
        return super().validate(attrs)


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    default_error_messages = {
        'bad_token': 'Токен недействителен или уже отозван.',
    }

    def validate_refresh(self, value):
        try:
            self.token = RefreshToken(value)
            self.token.verify()
        except TokenError:
            self.fail('bad_token')
        request = self.context.get('request')
        if request and str(self.token['user_id']) != str(request.user.pk):
            raise PermissionDenied('Этот токен принадлежит другому пользователю.')
        return value

    def save(self, **kwargs):
        self.token.blacklist()
