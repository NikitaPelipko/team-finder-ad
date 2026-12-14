from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone

from team_finder.constants import (
    ABOUT_MAX_LENGTH,
    PHONE_MAX_LENGTH,
    USER_NAME_MAX_LENGTH,
)
from team_finder.models import SkilledProfile

from .fields import AvatarField, avatar_storage, initial_avatar


class UserManager(BaseUserManager):
    """Создание учётных записей с входом по email."""

    def create_user(self, email, password=None, **extra_fields):
        """Проверяет обязательные поля и нормализует email."""
        for field in ("name", "surname", "phone"):
            if not extra_fields.get(field):
                label = self.model._meta.get_field(field).verbose_name
                raise ValueError(f"Заполните поле «{label}».")
        if not email:
            raise ValueError("Укажите адрес электронной почты.")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Создаёт суперпользователя с доступом к админке."""
        for flag in ("is_staff", "is_superuser"):
            if not extra_fields.setdefault(flag, True):
                raise ValueError(
                    "Суперпользователю нужны все права администратора."
                )
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin, SkilledProfile):
    """Участник платформы с профилем и избранными проектами."""

    id = models.AutoField(primary_key=True)
    email = models.EmailField("Электронная почта", unique=True)
    name = models.CharField(
        "Имя", max_length=USER_NAME_MAX_LENGTH, db_column="first_name"
    )
    surname = models.CharField(
        "Фамилия", max_length=USER_NAME_MAX_LENGTH, db_column="last_name"
    )
    avatar = AvatarField(
        "Аватар", upload_to="avatars/", storage=avatar_storage
    )
    phone = models.CharField("Телефон", max_length=PHONE_MAX_LENGTH)
    about = models.TextField("О себе", max_length=ABOUT_MAX_LENGTH, blank=True)
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Доступ к админке", default=False)
    date_joined = models.DateTimeField(
        "Дата регистрации", default=timezone.now
    )
    favorites = models.ManyToManyField(
        "projects.Project",
        verbose_name="Избранные проекты",
        related_name="interested_users",
        blank=True,
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname", "phone"]
    objects = UserManager()

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"
        db_table = "auth_user"
        ordering = ["-date_joined", "-pk"]

    def save(self, *args, **kwargs):
        """Создаёт аватар с инициалом, если аватар отсутствует."""
        if not self.avatar:
            self.avatar = initial_avatar(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email
