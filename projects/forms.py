from django import forms

from team_finder.constants import SKILL_NAME_MAX_LENGTH
from team_finder.validators import clean_github_url
from .models import Project


class SkillNamesField(forms.CharField):
    """Преобразует строку технологий в список названий."""

    def widget_attrs(self, widget):
        """Передаёт редактору лимит одного навыка в списке."""
        return {
            **super().widget_attrs(widget),
            "data-skill-max-length": SKILL_NAME_MAX_LENGTH,
        }

    def to_python(self, value):
        text = super().to_python(value)
        names = [name.strip() for name in text.split(",") if name.strip()]
        if any(len(name) > SKILL_NAME_MAX_LENGTH for name in names):
            raise forms.ValidationError("Слишком длинное название навыка.")
        return names


class ProjectForm(forms.ModelForm):
    """Создание и редактирование проекта."""

    skill_names = SkillNamesField(label="Навыки", required=False)

    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")

    def clean_github_url(self):
        return clean_github_url(self.cleaned_data["github_url"])

    def save(self, commit=True):
        """Добавляет автора в команду при первой публикации."""
        creating = self.instance._state.adding
        project = super().save(commit=commit)
        if creating and commit:
            project.participants.add(project.owner)
        return project
