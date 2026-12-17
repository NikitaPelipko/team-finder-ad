from django.conf import settings
from django.db import models
from django.db.models.functions import Coalesce

from team_finder.constants import (
    PROJECT_NAME_MAX_LENGTH,
    SKILL_NAME_MAX_LENGTH,
)
from .base import SkilledProfile


class Skill(models.Model):
    """Навык с уникальным названием."""

    name = models.CharField(
        "Название", max_length=SKILL_NAME_MAX_LENGTH, unique=True
    )

    class Meta:
        verbose_name = "навык"
        verbose_name_plural = "навыки"
        ordering = ["name"]

    @classmethod
    def resolve(cls, name):
        """Находит навык без учёта регистра или создаёт его."""
        existing = cls.objects.filter(name__iexact=name).first()
        return existing or cls.objects.get_or_create(name=name)[0]

    def __str__(self):
        return self.name


class ProjectQuerySet(models.QuerySet):
    """Выборки проектов для каталога и профиля."""

    def with_participant_count(self):
        """Считает участников в подзапросе, сохраняя сортировку модели."""
        counts = (
            self.model.participants.through.objects.filter(
                project_id=models.OuterRef("pk")
            )
            .values("project_id")
            .annotate(total=models.Count("*"))
            .values("total")
        )
        return self.annotate(participants_count=Coalesce(counts, 0))


class Project(SkilledProfile):
    """Проект с автором, участниками и необходимыми навыками."""

    objects = ProjectQuerySet.as_manager()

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
        ordering = ["-created_at", "name"]

    def __str__(self):
        return self.name
