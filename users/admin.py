from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from .models import User


class CreationForm(AdminUserCreationForm):
    """Создание пользователя через админку по email."""

    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ("email", "name", "surname", "phone")


class ChangeForm(UserChangeForm):
    """Редактирование профиля пользователя в админке."""

    class Meta(UserChangeForm.Meta):
        model = User


@admin.register(User)
class TeamFinderUserAdmin(UserAdmin):
    """Управление профилями и правами пользователей в Django."""

    form = ChangeForm
    add_form = CreationForm
    ordering = ("email",)
    list_display = ("email", "name", "surname", "is_staff")
    search_fields = ("email", "name", "surname")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "Профиль",
            {
                "fields": (
                    "name",
                    "surname",
                    "avatar",
                    "phone",
                    "github_url",
                    "about",
                    "skills",
                    "favorites",
                )
            },
        ),
        (
            "Права",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "fields": (
                    "email",
                    "name",
                    "surname",
                    "phone",
                    "password1",
                    "password2",
                )
            },
        ),
    )
