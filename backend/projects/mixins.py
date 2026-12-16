from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.urls import reverse

from .forms import ProjectForm
from .models import Project, Skill


class ProjectQuerysetMixin:
    """Загружает автора и отметку избранного для проекта."""

    model = Project

    def get_queryset(self):
        projects = super().get_queryset().select_related("owner")
        user = self.request.user
        if user.is_authenticated:
            projects = projects.annotate(
                is_favorite=Exists(user.favorites.filter(pk=OuterRef("pk")))
            )
        return projects


class SkillFormMixin(LoginRequiredMixin):
    """Добавляет подсказки навыков для форм проекта и профиля."""

    http_method_names = ["get", "post"]

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            suggestions=Skill.objects.all(), **kwargs
        )

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        """Сохраняет объект и его связи в одной транзакции."""
        return super().post(request, *args, **kwargs)


class ProjectFormMixin(SkillFormMixin):
    """Общие настройки создания и редактирования проекта."""

    model = Project
    form_class = ProjectForm
    template_name = "projects/create-project.html"

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            is_edit=self.object is not None, **kwargs
        )

    def get_success_url(self):
        return reverse("projects:detail", args=[self.object.pk])
