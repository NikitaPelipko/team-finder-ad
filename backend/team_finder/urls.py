from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView, TemplateView

from users.views import avatar_image

urlpatterns = [
    path("api/v1/", include("api.urls")),
    path("admin/", admin.site.urls),
    path("avatars/<int:user_id>/", avatar_image, name="avatar-image"),
    path("", RedirectView.as_view(pattern_name="project-list")),
    path(
        "projects/list",
        TemplateView.as_view(template_name="projects/project_list.html"),
        name="project-list",
    ),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
