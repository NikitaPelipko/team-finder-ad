from django.apps import AppConfig


class UsersConfig(AppConfig):
    name = "users"
    # Preserve migration history and admin permissions of the original app.
    label = "avatars"
    verbose_name = "Пользователи"
