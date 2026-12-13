from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.serializers import TokenRefreshSerializer


class ActiveTokenRefreshSerializer(TokenRefreshSerializer):
    """Обновление JWT с проверкой состояния учётной записи."""

    def validate(self, attrs):
        """Проверяет refresh-токен и пользователя перед выдачей access."""
        refresh = self.token_class(attrs["refresh"])
        JWTAuthentication().get_user(refresh)
        return {"access": str(refresh.access_token)}
