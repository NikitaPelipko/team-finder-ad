from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError
from django.db import transaction
from rest_framework import serializers

from projects.models import Project, Skill
from users.models import User


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ("id", "name")


class PersonSummary(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "name", "surname", "avatar")


class ProfileSerializer(serializers.ModelSerializer):
    skills = SkillSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "name",
            "surname",
            "avatar",
            "phone",
            "github_url",
            "about",
            "date_joined",
            "skills",
        )
        read_only_fields = ("date_joined",)


class ProjectSerializer(serializers.ModelSerializer):
    owner = PersonSummary(read_only=True)
    skills = SkillSerializer(many=True, read_only=True)
    participants_count = serializers.IntegerField(
        source="participants.count", read_only=True
    )
    is_favorite = serializers.BooleanField(read_only=True, default=False)

    class Meta:
        model = Project
        fields = (
            "id",
            "name",
            "description",
            "owner",
            "status",
            "created_at",
            "github_url",
            "skills",
            "participants_count",
            "is_favorite",
        )


class ProjectDetailSerializer(ProjectSerializer):
    def to_representation(self, instance):
        data = super().to_representation(instance)
        user = self.context["request"].user
        participants = instance.participants.all()
        data["is_participant"] = user.is_authenticated and user in participants
        if instance.owner_id == user.pk:
            data["participants"] = PersonSummary(participants, many=True).data
        return data


def resolve_skill(name):
    return Skill.objects.get_or_create(
        name__iexact=name, defaults={"name": name}
    )[0]


class ProfileEditSerializer(ProfileSerializer):
    skills = serializers.ListField(
        child=serializers.CharField(max_length=100, allow_blank=True),
        required=False,
        write_only=True,
    )

    @transaction.atomic
    def update(self, instance, validated_data):
        skills = validated_data.pop("skills", None)
        instance = super().update(instance, validated_data)
        if skills is not None:
            instance.skills.set(
                [resolve_skill(name) for name in skills if name]
            )
        return instance


class SkillInput(serializers.Serializer):
    name = serializers.CharField(max_length=100)


class NewPassword(serializers.Serializer):
    new_password = serializers.CharField(
        trim_whitespace=False, write_only=True
    )


class PasswordChange(NewPassword):
    old_password = serializers.CharField(
        trim_whitespace=False, write_only=True
    )


class AccountStatus(serializers.Serializer):
    is_active = serializers.BooleanField()


class ManagedAccountSerializer(ProfileSerializer):
    class Meta(ProfileSerializer.Meta):
        fields = (*ProfileSerializer.Meta.fields, "is_active", "is_staff")


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(trim_whitespace=False, write_only=True)

    class Meta:
        model = User
        fields = ("name", "surname", "email", "password")

    def validate(self, attrs):
        candidate = User(
            email=attrs["email"], name=attrs["name"], surname=attrs["surname"]
        )
        try:
            password_validation.validate_password(attrs["password"], candidate)
        except ValidationError as error:
            raise serializers.ValidationError(
                {"password": error.messages}
            ) from error
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user
