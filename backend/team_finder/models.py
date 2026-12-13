from django.db import models


class SkilledProfile(models.Model):
    """Общие поля профиля и проекта для навыков и ссылки на GitHub."""

    github_url = models.URLField(blank=True)
    skills = models.ManyToManyField(
        "projects.Skill", related_name="%(class)ss", blank=True
    )

    class Meta:
        abstract = True
