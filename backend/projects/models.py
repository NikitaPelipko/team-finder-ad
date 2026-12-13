from django.conf import settings
from django.db import models

from team_finder.models import SkilledProfile


class Skill(models.Model):
    """Навык с уникальным названием без учёта регистра."""

    name = models.CharField(max_length=100, unique=True)

    class Meta:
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

        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_projects",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=6, choices=Status.choices, default=Status.OPEN
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="participated_projects",
        blank=True,
    )

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["open", "closed"]),
                name="project_valid_status",
            )
        ]

    def __str__(self):
        return self.name
