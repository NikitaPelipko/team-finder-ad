from django.conf import settings
from django.db import models

from team_finder.constants import (
    PROJECT_NAME_MAX_LENGTH,
    SKILL_NAME_MAX_LENGTH,
)
from team_finder.models import SkilledProfile


class Skill(models.Model):
    """Навык с уникальным названием без учёта регистра."""

    name = models.CharField(
        "Название", max_length=SKILL_NAME_MAX_LENGTH, unique=True
    )

    class Meta:
        verbose_name = "навык"
        verbose_name_plural = "навыки"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                models.functions.Lower("name"),
                name="skill_name_case_insensitive",
            )
        ]

    def __str__(self):
        return self.name


class Project(SkilledProfile):
    """Проект с автором, участниками и необходимыми навыками."""

    class Status(models.TextChoices):
        """Состояние набора участников."""

        OPEN = "open", "Открыт"
        CLOSED = "closed", "Закрыт"

    name = models.CharField("Название", max_length=PROJECT_NAME_MAX_LENGTH)
    description = models.TextField("Описание", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Автор",
        on_delete=models.CASCADE,
        related_name="owned_projects",
    )
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    status = models.CharField(
        "Статус",
        max_length=max(map(len, Status.values)),
        choices=Status.choices,
        default=Status.OPEN,
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        verbose_name="Участники",
        related_name="participated_projects",
        blank=True,
    )

    class Meta:
        verbose_name = "проект"
        verbose_name_plural = "проекты"
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["open", "closed"]),
                name="project_valid_status",
            )
        ]

    def __str__(self):
        return self.name
