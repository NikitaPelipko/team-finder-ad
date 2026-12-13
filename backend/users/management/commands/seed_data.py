from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from projects.models import Project, Skill
from users.models import User

DEMOS = (
    (
        "Анна Белова",
        "Проектирую интерфейсы для городских сервисов.",
        "Карта тишины",
        "Собираем тихие места для работы и чтения.",
        ("Figma", "React"),
    ),
    (
        "Марк Волков",
        "Разрабатываю API и люблю походы.",
        "В рюкзак",
        "Планируем снаряжение и делим вес между участниками.",
        ("Python", "Django"),
    ),
    (
        "Ирина Ким",
        "Пишу мобильные приложения для музыкантов.",
        "Репетиция",
        "Ищем свободные студии для музыкальных групп.",
        ("Kotlin", "PostgreSQL"),
    ),
    (
        "Павел Орлов",
        "Занимаюсь визуализацией данных.",
        "Домашний счёт",
        "Сравниваем расходы на коммунальные услуги.",
        ("TypeScript", "Vue"),
    ),
    (
        "София Морозова",
        "Создаю инструменты для изучения языков.",
        "Картотека",
        "Повторяем слова из любимых книг по расписанию.",
        ("Python", "FastAPI"),
    ),
    (
        "Денис Котов",
        "Настраиваю мониторинг и автоматизирую сборки.",
        "На связи",
        "Проверяем доступность сайтов и отправляем оповещения.",
        ("Go", "Docker"),
    ),
    (
        "Елена Смирнова",
        "Рисую иллюстрации и собираю дизайн-системы.",
        "Палитра",
        "Проверяем контрастность цветов в макетах.",
        ("Figma", "JavaScript"),
    ),
    (
        "Лев Соколов",
        "Пишу ботов для локальных сообществ.",
        "Книжная полка",
        "Помогаем соседям обмениваться книгами.",
        ("Python", "Redis"),
    ),
    (
        "Вера Лебедева",
        "Делаю приложения для любителей велоспорта.",
        "Велоцентр",
        "Отмечаем на карте велопарковки и мастерские.",
        ("Swift", "PostgreSQL"),
    ),
    (
        "Олег Новиков",
        "Разрабатываю сервисы для небольших команд.",
        "Дежурный",
        "Составляем график смен с учётом отпусков.",
        ("Java", "Spring"),
    ),
    (
        "Алиса Павлова",
        "Изучаю компьютерное зрение и ботанику.",
        "Гербарий",
        "Определяем растения по фотографиям листьев.",
        ("Python", "PyTorch"),
    ),
    (
        "Никита Громов",
        "Создаю сайты для спортивных клубов.",
        "Турнирная сетка",
        "Проводим жеребьёвку и ведём таблицу матчей.",
        ("React", "TypeScript"),
    ),
    (
        "Дарья Власова",
        "Проектирую базы данных и веду киноклуб.",
        "Кинозал",
        "Голосуем за фильм и выбираем дату просмотра.",
        ("Django", "PostgreSQL"),
    ),
    (
        "Роман Миронов",
        "Разрабатываю веб-приложения для обучения.",
        "Код в паре",
        "Подбираем напарников для совместного решения задач.",
        ("JavaScript", "Node.js"),
    ),
)


class Command(BaseCommand):
    """Создаёт набор демопрофилей с проектами и связями для фильтров."""

    help = "Добавить демоданные TeamFinder для локального ревью."

    def add_arguments(self, parser):
        parser.add_argument(
            "--if-enabled",
            action="store_true",
            help="Запускать только при SEED_DEMO_DATA=True.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["if_enabled"] and not settings.SEED_DEMO_DATA:
            return

        emails = [f"demo{i}@teamfinder.test" for i in range(1, len(DEMOS) + 1)]
        if User.objects.filter(email__in=emails).exists():
            self.stdout.write("Демоадреса уже заняты. Данные не изменены.")
            return

        projects = []
        for i, (full_name, about, title, description, skills) in enumerate(
            DEMOS
        ):
            name, surname = full_name.split()
            user = User.objects.create_user(
                email=emails[i],
                password="TeamFinderDemo42!",
                name=name,
                surname=surname,
                phone=f"+120255501{i:02d}",
                about=about,
            )
            project = Project.objects.create(
                owner=user,
                name=title,
                description=description,
                status=Project.Status.CLOSED
                if i % 5 == 4
                else Project.Status.OPEN,
            )
            for label in skills:
                skill, _ = Skill.objects.get_or_create(
                    name__iexact=label, defaults={"name": label}
                )
                user.skills.add(skill)
                project.skills.add(skill)
            projects.append(project)

        # Разные смещения дают четыре разные выборки в каталоге.
        for i, project in enumerate(projects):
            project.owner.favorites.add(projects[i - 1], projects[i - 2])
            project.participants.add(
                projects[i - 3].owner, projects[i - 4].owner
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Создано демопрофилей и проектов: по {len(projects)}."
            )
        )
