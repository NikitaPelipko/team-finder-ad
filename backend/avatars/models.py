from django.conf import settings
from django.core.files.storage import storages
from django.db import models
from django.urls import reverse


def avatar_storage():
    return storages["avatars"]


class Avatar(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="avatar",
    )
    image = models.ImageField(upload_to="avatars/", storage=avatar_storage)

    @property
    def url(self):
        return reverse("avatar-image", args=[self.user_id])
