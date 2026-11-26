from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.utils import datetime_from_epoch


class BlacklistCheckingJWTAuthentication(JWTAuthentication):
    def get_validated_token(self, raw_token):
        token = super().get_validated_token(raw_token)
        if BlacklistedToken.objects.filter(token__jti=token['jti']).exists():
            raise AuthenticationFailed('Токен отозван.')
        return token


def blacklist_access_token(raw_token, user):
    access = AccessToken(raw_token, verify=False)
    outstanding, _ = OutstandingToken.objects.get_or_create(
        jti=access['jti'],
        defaults={
            'user': user,
            'token': raw_token,
            'expires_at': datetime_from_epoch(access['exp']),
        },
    )
    BlacklistedToken.objects.get_or_create(token=outstanding)
