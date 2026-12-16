from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.storage import FileSystemStorage
from django.test import TestCase

from users.models import User


class SiteTestCase(TestCase):
    """Общие данные для тестов сайта с временным хранилищем аватаров."""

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
            phone="+79000000001",
        )
        cls.member = User.objects.create_user(
            "member@example.org",
            "test-pass",
            name="Анна",
            surname="Ли",
            phone="+79000000002",
        )
