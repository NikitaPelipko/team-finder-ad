from urllib.parse import urlsplit

from django import forms

from team_finder.constants import SKILL_NAME_MAX_LENGTH

from .models import Project, Skill


class SkilledForm(forms.ModelForm):
    """Проверяет ссылку на GitHub и список технологий."""

    skill_names = forms.CharField(label="Навыки", required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["skill_names"] = ", ".join(
                self.instance.skills.values_list("name", flat=True)
            )

    def clean_github_url(self):
        """Разрешает ссылки только на GitHub."""
        url = self.cleaned_data["github_url"]
        if url:
            parts = urlsplit(url)
            if parts.scheme not in ("https", "http") or parts.hostname not in (
                "github.com",
                "www.github.com",
            ):
                raise forms.ValidationError("Укажите ссылку на GitHub.")
        return url

    def clean_skill_names(self):
        """Разделяет названия и проверяет их длину."""
        names = [
            name.strip()
            for name in self.cleaned_data["skill_names"].split(",")
            if name.strip()
        ]
        if any(len(name) > SKILL_NAME_MAX_LENGTH for name in names):
            raise forms.ValidationError("Слишком длинное название навыка.")
        return names

    def _save_m2m(self):
        super()._save_m2m()
        if "skill_names" in self.data:
            self.instance.skills.set(
                [
                    Skill.resolve(name)
                    for name in self.cleaned_data["skill_names"]
                ]
            )


class ProjectForm(SkilledForm):
    """Создание и редактирование проекта."""

    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")
