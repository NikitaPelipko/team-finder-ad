from http import HTTPStatus

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count
from django.http import JsonResponse
from django.views.generic import (
    CreateView,
    DetailView,
    ListView,
    UpdateView,
    View,
)
from django.views.generic.detail import SingleObjectMixin

from team_finder.mixins import PaginationMixin

from .mixins import ProjectFormMixin, ProjectQuerysetMixin
from .models import Project


class ProjectListView(PaginationMixin, ProjectQuerysetMixin, ListView):
    """Показывает проекты с числом участников от новых к старым."""

    template_name = "projects/project_list.html"
    context_object_name = "projects"

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .annotate(participants_count=Count("participants"))
            .order_by("-created_at", "name")
        )


class FavoritesView(LoginRequiredMixin, ProjectListView):
    """Показывает личное избранное."""

    template_name = "projects/favorite_projects.html"

    def get_queryset(self):
        return (
            super().get_queryset().filter(interested_users=self.request.user)
        )


class ProjectDetailView(ProjectQuerysetMixin, DetailView):
    """Отображает проект и участие текущего пользователя."""

    template_name = "projects/project-details.html"

    def get_context_data(self, **kwargs):
        user = self.request.user
        participating = (
            user.is_authenticated and self.object.participants.contains(user)
        )
        return super().get_context_data(participating=participating, **kwargs)


class ProjectCreateView(ProjectFormMixin, CreateView):
    """Добавляет автора нового проекта в команду."""

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        self.object.participants.add(self.request.user)
        return response


class ProjectUpdateView(ProjectFormMixin, UpdateView):
    """Разрешает правки автору или администратору с нужным правом."""

    queryset = Project.objects.select_related("owner")

    def get_object(self, queryset=None):
        project = super().get_object(queryset)
        user = self.request.user
        if project.owner != user and not user.has_perm(
            "projects.change_project"
        ):
            raise PermissionDenied
        return project


class ProjectActionView(LoginRequiredMixin, SingleObjectMixin, View):
    """Блокирует проект на время изменения статуса или связей."""

    http_method_names = ["post"]
    queryset = Project.objects.select_related("owner").select_for_update(
        of=("self",)
    )

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        return self.apply(self.get_object(), request.user)

    def apply(self, project, user):
        """Выполняет действие над заблокированным проектом."""
        raise NotImplementedError


class CompleteProjectView(ProjectActionView):
    """Закрывает открытый проект по запросу автора."""

    def apply(self, project, user):
        if project.owner != user:
            raise PermissionDenied("Завершить проект может только автор.")
        if project.status != Project.Status.OPEN:
            return JsonResponse(
                {"detail": "Проект уже завершён."}, status=HTTPStatus.CONFLICT
            )
        project.status = Project.Status.CLOSED
        project.save(update_fields=["status"])
        return JsonResponse({"status": "ok", "project_status": project.status})


class ToggleFavoriteView(ProjectActionView):
    """Добавляет проект в избранное или убирает его оттуда."""

    def apply(self, project, user):
        favorites = user.favorites
        favorited = not favorites.contains(project)
        if favorited:
            favorites.add(project)
        else:
            favorites.remove(project)
        return JsonResponse({"status": "ok", "favorited": favorited})


class ToggleParticipationView(ProjectActionView):
    """После закрытия проекта разрешает только выход из команды."""

    def apply(self, project, user):
        if project.owner == user:
            raise PermissionDenied("Вы автор проекта.")
        participating = not project.participants.contains(user)
        if participating:
            if project.status == Project.Status.CLOSED:
                return JsonResponse(
                    {"detail": "Приём участников завершён."},
                    status=HTTPStatus.CONFLICT,
                )
            project.participants.add(user)
        else:
            project.participants.remove(user)
        return JsonResponse({"status": "ok", "participating": participating})
