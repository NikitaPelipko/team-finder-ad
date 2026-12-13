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
    return storages["avatars"]


class AvatarFile(ImageFieldFile):
    @property
    def url(self):
        self._require_file()
        return reverse("avatar-image", args=[self.instance.pk])


class AvatarField(ImageField):
    attr_class = AvatarFile


def initial_avatar(name):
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
