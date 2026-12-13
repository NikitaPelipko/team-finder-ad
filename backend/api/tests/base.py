from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.storage import FileSystemStorage
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from users.models import User


class ApiTestCase(APITestCase):
    """Общие данные для тестов API с временным хранилищем аватаров."""

    @classmethod
    def setUpClass(cls):
        media = cls.enterClassContext(TemporaryDirectory())
        field = User._meta.get_field("avatar")
        cls.enterClassContext(
            patch.object(field, "storage", FileSystemStorage(location=media))
        )
        super().setUpClass()

    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            "owner@example.org",
            "test-pass",
            name="Иван",
            surname="Ли",
            phone="123",
        )
        cls.member = User.objects.create_user(
            "member@example.org",
            "test-pass",
            name="Анна",
            surname="Ли",
            phone="124",
        )

    def authorize(self, user):
        """Настраивает Bearer-заголовок и возвращает refresh-токен."""
        refresh = RefreshToken.for_user(user)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}"
        )
        return str(refresh)
