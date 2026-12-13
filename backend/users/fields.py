from io import BytesIO
from uuid import uuid4

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.db.models import ImageField
from django.db.models.fields.files import ImageFieldFile
from django.urls import reverse
from PIL import Image, ImageDraw, ImageFont


def avatar_storage():
    """Возвращает настроенное хранилище аватаров."""
    return storages["avatars"]


class AvatarFile(ImageFieldFile):
    """Файл аватара с постоянным адресом по ID пользователя."""

    @property
    def url(self):
        """Возвращает адрес аватара на сайте, скрывая путь в хранилище."""
        self._require_file()
        return reverse("avatar-image", args=[self.instance.pk])


class AvatarField(ImageField):
    """Поле изображения с публичным адресом аватара."""

    attr_class = AvatarFile


def initial_avatar(name):
    """Создаёт PNG с первой буквой имени на однотонном фоне."""
    initial = name.strip()[:1].upper()[:1] or "?"
    palette = ("#526981", "#626B58", "#805C68", "#616882")
    image = Image.new("RGB", (192, 192), palette[ord(initial) % len(palette)])
    font = ImageFont.truetype(
        str(
            settings.FRONTEND_DIR
            / "static/fonts/Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
        ),
        110,
    )
    ImageDraw.Draw(image).text(
        (96, 96), initial, font=font, anchor="mm", fill="white"
    )
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"{uuid4().hex}.png")
