from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from users.views import avatar_image

urlpatterns = [
    path("api/v1/", include("api.urls")),
    path("admin/", admin.site.urls),
    path("avatars/<int:user_id>/", avatar_image, name="avatar-image"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
