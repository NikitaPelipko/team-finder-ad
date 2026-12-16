from io import BytesIO
from uuid import uuid4

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.db.models import ImageField
from django.db.models.fields.files import ImageFieldFile
from django.urls import reverse
from PIL import Image, ImageDraw, ImageFont

from team_finder.constants import AVATAR_FONT_SIZE, AVATAR_PALETTE, AVATAR_SIZE


def avatar_storage():
    """Возвращает настроенное хранилище аватаров."""
    return storages["avatars"]


class AvatarFile(ImageFieldFile):
    """Файл аватара с постоянным адресом по ID пользователя."""

    @property
    def url(self):
        """Возвращает адрес аватара на сайте, скрывая путь в хранилище."""
        self._require_file()
        return reverse("users:avatar-image", args=[self.instance.pk])


class AvatarField(ImageField):
    """Поле изображения с публичным адресом аватара."""

    attr_class = AvatarFile


def initial_avatar(name):
    """Создаёт PNG с первой буквой имени на однотонном фоне."""
    initial = name.strip()[:1].upper()[:1] or "?"
    background = AVATAR_PALETTE[ord(initial) % len(AVATAR_PALETTE)]
    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), background)
    font = ImageFont.truetype(
        str(
            settings.FRONTEND_DIR
            / "static/fonts/Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
        ),
        AVATAR_FONT_SIZE,
    )
    ImageDraw.Draw(image).text(
        (AVATAR_SIZE // 2, AVATAR_SIZE // 2),
        initial,
        font=font,
        anchor="mm",
        fill="white",
    )
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"{uuid4().hex}.png")
