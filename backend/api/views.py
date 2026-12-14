from http import HTTPStatus

from django.contrib.auth.forms import SetPasswordForm
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import (
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.response import Response

from projects.models import Project, Skill
from team_finder.constants import SKILL_SUGGESTION_LIMIT
from users.filters import DIRECTORY_FILTERS
from users.models import User

from .serializers import (
    AccountStatus,
    ManagedAccountSerializer,
    NewPassword,
    PasswordChange,
    ProfileEditSerializer,
    ProfileSerializer,
    ProjectDetailSerializer,
    ProjectSerializer,
    RegistrationSerializer,
    SkillInput,
    SkillSerializer,
    resolve_skill,
)


def validated(serializer_class, request):
    """Проверяет данные запроса и возвращает значения полей."""
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def projects_for(user):
    """Загружает связи проектов и отмечает избранное пользователя."""
    projects = Project.objects.select_related("owner").prefetch_related(
        "skills", "participants"
    )
    if user.is_authenticated:
        projects = projects.annotate(
            is_favorite=Exists(user.favorites.filter(pk=OuterRef("pk")))
        )
    return projects


@api_view(["POST"])
def register(request):
    """Создаёт профиль без автоматического входа."""
    serializer = RegistrationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(
        ProfileSerializer(serializer.save()).data, status=HTTPStatus.CREATED
    )


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me(request):
    """Возвращает или обновляет профиль текущего пользователя."""
    if request.method == "PATCH":
        form = ProfileEditSerializer(
            request.user, data=request.data, partial=True
        )
        form.is_valid(raise_exception=True)
        form.save()
    return Response(
        {
            **ProfileSerializer(request.user).data,
            "can_admin": request.user.is_staff,
            "can_edit_projects": request.user.has_perm(
                "projects.change_project"
            ),
        }
    )


def set_password(user, password):
    """Проверяет и сохраняет новый пароль по правилам Django."""
    form = SetPasswordForm(
        user, {"new_password1": password, "new_password2": password}
    )
    if not form.is_valid():
        raise ValidationError(form.errors)
    form.save()


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def password(request):
    """Меняет пароль после проверки текущего пароля."""
    data = validated(PasswordChange, request)
    if not request.user.check_password(data["old_password"]):
        raise ValidationError({"old_password": "Неверный текущий пароль."})
    set_password(request.user, data["new_password"])
    return Response(status=HTTPStatus.NO_CONTENT)


class Users(viewsets.ReadOnlyModelViewSet):
    """Публичный каталог и профили активных пользователей."""

    serializer_class = ProfileSerializer
    lookup_value_converter = "int"

    def get_queryset(self):
        """Применяет персональные фильтры только после входа."""
        people = User.objects.filter(is_active=True).prefetch_related("skills")
        if self.action != "list":
            return people
        selected = self.request.query_params.get("filter")
        if selected and self.request.user.is_authenticated:
            if selected not in DIRECTORY_FILTERS:
                raise ValidationError({"filter": "Неизвестный фильтр."})
            people = people.filter(
                **{DIRECTORY_FILTERS[selected]: self.request.user}
            )
        skill = self.request.query_params.get("skill")
        if skill:
            people = people.filter(skills__name__iexact=skill)
        return people.distinct()

    def retrieve(self, request, *args, **kwargs):
        """Дополняет профиль списком проектов пользователя."""
        user = self.get_object()
        projects = projects_for(request.user).filter(owner=user)
        return Response(
            {
                **self.get_serializer(user).data,
                "owned_projects": ProjectSerializer(projects, many=True).data,
            }
        )


class Projects(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Каталог проектов и действия авторов и участников."""

    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_value_converter = "int"

    def get_serializer_class(self):
        """Выбирает подробный ответ для просмотра и правки проекта."""
        if self.action in {"retrieve", "partial_update"}:
            return ProjectDetailSerializer
        return ProjectSerializer

    def get_queryset(self):
        """Блокирует проект на время изменения статуса или состава команды."""
        if self.action in {"complete", "toggle_participate"}:
            return Project.objects.select_related("owner").select_for_update(
                of=("self",)
            )
        projects = projects_for(self.request.user)
        if self.action != "list":
            return projects
        skill = self.request.query_params.get("skill")
        return (
            projects.filter(skills__name__iexact=skill) if skill else projects
        )

    def perform_create(self, serializer):
        """Назначает автором проекта текущего пользователя."""
        serializer.save(owner=self.request.user)

    def partial_update(self, request, pk):
        """Проверяет авторство или право на изменение проекта."""
        project = self.get_object()
        if project.owner != request.user and not request.user.has_perm(
            "projects.change_project"
        ):
            raise PermissionDenied()
        serializer = self.get_serializer(
            project, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def perform_destroy(self, instance):
        """Проверяет право на удаление проекта."""
        if not self.request.user.has_perm("projects.delete_project"):
            raise PermissionDenied()
        instance.delete()

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def complete(self, request, pk):
        """Закрывает открытый проект по запросу автора."""
        project = self.get_object()
        if project.owner != request.user:
            raise PermissionDenied("Завершить проект может только автор.")
        if project.status != Project.Status.OPEN:
            return Response(
                {"detail": "Проект уже завершён."}, status=HTTPStatus.CONFLICT
            )
        project.status = Project.Status.CLOSED
        project.save(update_fields=["status"])
        return Response({"status": "ok", "project_status": project.status})

    @action(detail=True, methods=["post"], url_path="toggle-favorite")
    @transaction.atomic
    def toggle_favorite(self, request, pk):
        """Добавляет проект в избранное или убирает его оттуда."""
        project = get_object_or_404(Project.objects.select_for_update(), pk=pk)
        favorites = request.user.favorites
        favorited = not favorites.contains(project)
        if favorited:
            favorites.add(project)
        else:
            favorites.remove(project)
        return Response({"status": "ok", "favorited": favorited})

    @action(detail=True, methods=["post"], url_path="toggle-participate")
    @transaction.atomic
    def toggle_participate(self, request, pk):
        """Меняет участие в проекте. После закрытия доступен лишь выход."""
        user = request.user
        item = self.get_object()
        if item.owner == user:
            raise PermissionDenied("Вы автор проекта.")
        participating = not item.participants.contains(user)
        if participating:
            if item.status == Project.Status.CLOSED:
                return Response(
                    {"detail": "Приём участников завершён."},
                    status=HTTPStatus.CONFLICT,
                )
            item.participants.add(user)
        else:
            item.participants.remove(user)
        return Response({"status": "ok", "participating": participating})


class Favorites(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Избранные проекты текущего пользователя."""

    permission_classes = [IsAuthenticated]
    serializer_class = ProjectSerializer

    def get_queryset(self):
        """Выбирает проекты, которые пользователь отметил сердечком."""
        return projects_for(self.request.user).filter(
            interested_users=self.request.user
        )


class Skills(viewsets.ViewSet):
    """Справочник навыков для поиска и автодополнения."""

    def list(self, request):
        """По запросу q возвращает до десяти совпадений."""
        items = Skill.objects.all()
        if "q" in request.query_params:
            items = items.filter(name__icontains=request.query_params["q"])[
                :SKILL_SUGGESTION_LIMIT
            ]
        return Response(SkillSerializer(items, many=True).data)


def skill_owner(request, pk):
    """Возвращает свой профиль или проект после проверки авторства."""
    if pk is None:
        return request.user
    target = get_object_or_404(Project.objects.select_related("owner"), pk=pk)
    if target.owner != request.user:
        raise PermissionDenied()
    return target


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@transaction.atomic
def add_skill(request, pk=None):
    """Добавляет навык в профиль или проект."""
    target = skill_owner(request, pk)
    item = resolve_skill(validated(SkillInput, request)["name"])
    target.skills.add(item)
    return Response(SkillSerializer(item).data)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def remove_skill(request, skill_id, pk=None):
    """Убирает навык из профиля или проекта, сохраняя его в справочнике."""
    skill_owner(request, pk).skills.remove(skill_id)
    return Response(status=HTTPStatus.NO_CONTENT)


def managed_user(request, pk, permission):
    """Проверяет право управлять выбранной учётной записью."""
    if not request.user.has_perm("avatars." + permission):
        raise PermissionDenied()
    target = get_object_or_404(User, pk=pk)
    if not request.user.is_superuser and (
        target.is_staff
        or target.is_superuser
        or target.groups.exists()
        or target.user_permissions.exists()
    ):
        raise PermissionDenied()
    return target


class Accounts(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Администрирование учётных записей, включая заблокированные."""

    permission_classes = [IsAuthenticated]
    serializer_class = ManagedAccountSerializer
    lookup_value_converter = "int"

    def get_queryset(self):
        """Проверяет право на просмотр всех учётных записей."""
        if not self.request.user.has_perm("avatars.view_user"):
            raise PermissionDenied()
        return User.objects.prefetch_related("skills")

    def partial_update(self, request, pk):
        """Блокирует или разблокирует учётную запись."""
        user = managed_user(request, pk, "change_user")
        user.is_active = validated(AccountStatus, request)["is_active"]
        user.save(update_fields=["is_active"])
        return Response(status=HTTPStatus.NO_CONTENT)

    def destroy(self, request, pk):
        """Удаляет учётную запись после проверки прав."""
        managed_user(request, pk, "delete_user").delete()
        return Response(status=HTTPStatus.NO_CONTENT)

    @action(detail=True, methods=["post"], url_path="password")
    def reset_password(self, request, pk):
        """Устанавливает новый пароль без ввода старого."""
        user = managed_user(request, pk, "change_user")
        set_password(user, validated(NewPassword, request)["new_password"])
        return Response(status=HTTPStatus.NO_CONTENT)
