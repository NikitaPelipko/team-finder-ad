from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path

from . import views
from .forms import LoginForm

app_name = "users"
user_patterns = [
    path("register/", views.RegisterView.as_view(), name="register"),
    path(
        "login/",
        LoginView.as_view(
            template_name="users/login.html", authentication_form=LoginForm
        ),
        name="login",
    ),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("list/", views.DirectoryView.as_view(), name="list"),
    path("<int:user_id>/", views.ProfileView.as_view(), name="profile"),
    path("edit-profile/", views.EditProfileView.as_view(), name="edit"),
    path("change-password/", views.ChangePassword.as_view(), name="password"),
]

urlpatterns = [
    path("users/", include(user_patterns)),
    path("avatars/<int:user_id>/", views.avatar_image, name="avatar-image"),
]
