from django.urls import include, path
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from users.views import avatar_image

from . import views

router = SimpleRouter(use_regex_path=False)
router.register("users", views.Users, basename="user")
router.register("projects", views.Projects, basename="project")
router.register("skills", views.Skills, basename="skill")
router.register("me/favorites", views.Favorites, basename="favorites")
router.register("admin/users", views.Accounts, basename="account")

v1_patterns = [
    path("register/", views.register, name="register"),
    path("token/", TokenObtainPairView.as_view(), name="token"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("me/", views.me, name="me"),
    path("me/password/", views.password, name="password"),
    path("me/skills/", views.add_skill, name="my-skills"),
    path("me/skills/<int:skill_id>/", views.remove_skill),
    path("projects/<int:pk>/skills/", views.add_skill, name="project-skills"),
    path("projects/<int:pk>/skills/<int:skill_id>/", views.remove_skill),
    *router.urls,
]

urlpatterns = [
    path("api/v1/", include((v1_patterns, "api"))),
    path("avatars/<int:user_id>/", avatar_image, name="avatar-image"),
]
