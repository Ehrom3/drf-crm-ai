from rest_framework import status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.generics import CreateAPIView, GenericAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView

from apps.core.permissions import IsAdminRole
from apps.users.authentication import blacklist_access_token
from apps.users.filters import UserFilter
from apps.users.models import User
from apps.users.serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    MeUpdateSerializer,
    RefreshSerializer,
    RegisterSerializer,
    UserSerializer,
    UserWriteSerializer,
)


class RegisterView(CreateAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer


class LoginView(TokenObtainPairView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer


class RefreshView(TokenRefreshView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = RefreshSerializer


class VerifyView(TokenVerifyView):
    authentication_classes = []
    permission_classes = [AllowAny]


class MeView(RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return MeUpdateSerializer
        return UserSerializer


class ChangePasswordView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.update(request.user, serializer.validated_data)
        return Response({'detail': 'Пароль успешно изменён.'}, status=status.HTTP_200_OK)


class LogoutView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LogoutSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        RefreshToken(serializer.validated_data['refresh']).blacklist()
        header = request.META.get('HTTP_AUTHORIZATION', '')
        if header.startswith('Bearer '):
            blacklist_access_token(header.split()[1], request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    filterset_class = UserFilter
    search_fields = ('email', 'first_name', 'last_name', 'patronymic', 'phone')
    ordering_fields = ('email', 'first_name', 'last_name', 'date_joined')
    ordering = ('email',)
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get_serializer_class(self):
        if self.action in ('list', 'retrieve'):
            return UserSerializer
        return UserWriteSerializer

    def perform_destroy(self, instance):
        if instance.pk == self.request.user.pk or instance.is_superuser:
            raise ValidationError('Нельзя удалить себя или суперпользователя.')
        instance.delete()
