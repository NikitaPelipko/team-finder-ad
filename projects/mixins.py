from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.urls import reverse

from .forms import ProjectForm
from .models import Project, Skill


class ProjectQuerysetMixin:
    """Загружает автора и отметку избранного для проекта."""

    model = Project
    pk_url_kwarg = "project_id"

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

    def get_initial(self):
        """Подставляет текущие навыки при редактировании."""
        initial = super().get_initial()
        if self.object is not None:
            initial["skill_names"] = ", ".join(
                self.object.skills.values_list("name", flat=True)
            )
        return initial

    @transaction.atomic
    def form_valid(self, form):
        """Сохраняет объект и переданные навыки в одной транзакции."""
        response = super().form_valid(form)
        if "skill_names" in form.data:
            self.object.skills.set(
                [
                    Skill.resolve(name)
                    for name in form.cleaned_data["skill_names"]
                ]
            )
        return response


class ProjectFormMixin(SkillFormMixin):
    """Общие настройки создания и редактирования проекта."""

    model = Project
    pk_url_kwarg = "project_id"
    form_class = ProjectForm
    template_name = "projects/create-project.html"

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            is_edit=self.object is not None, **kwargs
        )

    def get_success_url(self):
        return reverse("projects:detail", args=[self.object.pk])
