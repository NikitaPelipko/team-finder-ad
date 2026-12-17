import re

from django import forms
from django.contrib.auth import authenticate, password_validation

from projects.forms import SkillNamesField
from team_finder.validators import clean_github_url
from .models import User


class RegistrationForm(forms.ModelForm):
    """Проверяет учётные данные и сохраняет хеш пароля."""

    password = forms.CharField(
        label="Пароль",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    class Meta:
        model = User
        fields = ("name", "surname", "email", "password")
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "surname": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }

    def clean_password(self):
        """Проверяет пароль с учётом данных профиля."""
        data = self.cleaned_data
        candidate = User(
            **{key: data.get(key, "") for key in ("name", "surname", "email")}
        )
        password_validation.validate_password(data["password"], candidate)
        return data["password"]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    """Авторизация по адресу электронной почты."""

    email = User._meta.get_field("email").formfield(
        widget=forms.EmailInput(attrs={"autocomplete": "username"}),
    )
    password = forms.CharField(
        label="Пароль",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, request, *args, **kwargs):
        self.request = request
        super().__init__(*args, **kwargs)

    def get_user(self):
        """Возвращает пользователя для LoginView."""
        return self.user_cache

    def clean(self):
        """Проверяет email и пароль через Django."""
        email = self.cleaned_data.get("email")
        password = self.cleaned_data.get("password")
        if email and password:
            self.user_cache = authenticate(
                self.request, email=email, password=password
            )
            if self.user_cache is None:
                raise forms.ValidationError("Неверный email или пароль")

        return self.cleaned_data


class ProfileForm(forms.ModelForm):
    """Изменение личных данных и аватара."""

    skill_names = SkillNamesField(label="Навыки", required=False)

    class Meta:
        model = User
        fields = (
            "name",
            "surname",
            "email",
            "phone",
            "about",
            "avatar",
            "github_url",
        )

        widgets = {
            "avatar": forms.FileInput(attrs={"accept": "image/*"}),
            "about": forms.Textarea(attrs={"rows": 3}),
            "phone": forms.TextInput(
                attrs={"type": "tel", "placeholder": "+7XXXXXXXXXX"}
            ),
        }

    def clean_github_url(self):
        return clean_github_url(self.cleaned_data["github_url"])

    def clean_phone(self):
        """Приводит российский номер к +7 и проверяет оба формата."""
        phone = self.cleaned_data["phone"]
        if not re.fullmatch(r"(?:[+]7|8)[0-9]{10}", phone):
            raise forms.ValidationError(
                "Формат телефона 8XXXXXXXXXX или +7XXXXXXXXXX."
            )
        number = phone[-10:]
        if (
            User.objects.exclude(pk=self.instance.pk)
            .filter(phone__in=["8" + number, "+7" + number])
            .exists()
        ):
            raise forms.ValidationError("Номер уже используется.")
        return "+7" + number
