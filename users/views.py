from django.contrib.auth.views import PasswordChangeView
from django.db.models import Count
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_safe
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from projects.mixins import SkillFormMixin
from projects.models import Skill
from team_finder.mixins import PaginationMixin

from .filters import DIRECTORY_FILTERS
from .forms import ProfileForm, RegistrationForm
from .models import User


@require_safe
def avatar_image(request, user_id):
    """Отдаёт аватар пользователя потоком из хранилища."""
    user = get_object_or_404(User, pk=user_id)
    try:
        image = user.avatar.open("rb")
    except FileNotFoundError as exc:
        raise Http404 from exc
    return FileResponse(image)


class RegisterView(CreateView):
    """Регистрирует пользователя и направляет на страницу входа."""

    http_method_names = ["get", "post"]
    template_name = "users/register.html"
    form_class = RegistrationForm
    success_url = reverse_lazy("users:login")


class DirectoryView(PaginationMixin, ListView):
    """Отображает участников с учётом персонального фильтра."""

    template_name = "users/participants.html"
    context_object_name = "participants"
    queryset = User.objects.filter(is_active=True)

    def get_queryset(self):
        participants = super().get_queryset()
        user = self.request.user
        selected = self.request.GET.get("filter")
        self.active_filter = None
        if user.is_authenticated and selected in DIRECTORY_FILTERS:
            self.active_filter = selected
            participants = participants.filter(
                **{DIRECTORY_FILTERS[selected]: user}
            ).distinct()
        return participants

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            active_filter=Skill.objects.all(),
            active_skill=self.active_filter,
            **kwargs,
        )


class ProfileView(DetailView):
    """Показывает публичный профиль и созданные проекты."""

    template_name = "users/user-details.html"
    queryset = User.objects.filter(is_active=True)

    def get_context_data(self, **kwargs):
        projects = self.object.owned_projects.annotate(
            participants_count=Count("participants")
        ).order_by("-created_at", "name")
        return super().get_context_data(projects=projects, **kwargs)


class EditProfileView(SkillFormMixin, UpdateView):
    """Разрешает пользователю редактировать только свой профиль."""

    template_name = "users/edit_profile.html"
    form_class = ProfileForm

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        return reverse("users:profile", args=[self.object.pk])


class ChangePassword(PasswordChangeView):
    """После смены пароля возвращает пользователя в профиль."""

    template_name = "users/change_password.html"

    def get_success_url(self):
        return reverse("users:profile", args=[self.request.user.pk])
