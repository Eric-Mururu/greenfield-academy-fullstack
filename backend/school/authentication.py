from datetime import timedelta

from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.authtoken.models import Token


class ExpiringTokenAuthentication(TokenAuthentication):
    def authenticate_credentials(self, key):
        try:
            token = Token.objects.select_related('user').get(key=key)
        except Token.DoesNotExist:
            raise AuthenticationFailed('Invalid token.')
        if timezone.now() - token.created > timedelta(days=7):
            token.delete()
            raise AuthenticationFailed('Token expired.')
        if not token.user.is_active:
            raise AuthenticationFailed('User inactive.')
        return token.user, token
