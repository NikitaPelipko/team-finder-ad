# TeamFinder (Пелипко Н.С., [Telegram](https://t.me/plsrflttr))

Django формирует HTML на сервере. Вход по email и паролю использует сессии Django. Формы и кнопки изменения данных отправляют POST с CSRF-токеном.

- `team_finder/` — настройки и корневые маршруты Django.
- `projects/` и `users/` — приложения проектов и пользователей.
- `templates/` — HTML-шаблоны Django.
- `static/` — CSS, JavaScript, изображения и шрифты.
- `media/` — загруженные файлы.

## Запуск через Docker Compose

Потребуются Git и Docker Compose 2.24 или новее. Для запуска с демоданными выполните команды по порядку.

```bash
git clone https://github.com/NikitaPelipko/team-finder-ad.git
cd team-finder-ad
docker compose up --build -d
```

Без `.env` используются настройки из `.env_example`. Чтобы изменить их, создайте `.env`, если его ещё нет. В PowerShell:

```powershell
Copy-Item .env_example .env
```

Укажите в `.env` свой `DJANGO_SECRET_KEY` и параметры PostgreSQL. Если ключ пуст или отсутствует, Django при запуске создаёт временный ключ. После перезапуска потребуется снова войти на сайт и в админку. При нескольких процессах задайте общий постоянный ключ.

В примере база публикуется на порту 5436. Если выбранный порт занят, задайте свободный порт в `POSTGRES_PORT`. После изменения настроек в корне проекта выполните

```bash
docker compose up --build -d
```

Откройте [http://localhost:8000](http://localhost:8000). Nginx принимает запросы на порту 8000, отдаёт файлы из `/static/` и проксирует остальные запросы в Django через Gunicorn. Корневой адрес перенаправляет на `/project/list/`. По умолчанию отладка отключена (`DJANGO_DEBUG=False`).

Compose запускает четыре сервиса — Nginx, Django, PostgreSQL и MinIO. После готовности базы и хранилища Django применяет миграции и собирает статику сайта и админки в том `static_data`. Nginx подключает этот том только для чтения. Данные PostgreSQL сохраняются в томе `postgres_data`.

Чтобы остановить сервисы, выполните `docker compose down`.

## Демоданные для ревью

В `.env_example` включено `SEED_DEMO_DATA=True`. При запуске через Docker Compose после миграций Django создаёт 14 пользователей с аватарами и навыками, 12 открытых и 2 закрытых проекта. У каждого пользователя есть свой проект, два избранных проекта и две команды, в которых он участвует.

Для [входа](http://localhost:8000/users/login/) используйте `demo1@teamfinder.test` и пароль `TeamFinderDemo42!`. Доступны адреса от `demo1@teamfinder.test` до `demo14@teamfinder.test` с тем же паролем. У всех обычные права. Эти аккаунты предназначены только для локальной проверки.

Чтобы запустить проект с пустой базой, перед первым запуском установите в `.env` значение `SEED_DEMO_DATA=False`. Вне Compose автозагрузка по умолчанию отключена. После изменения флага выполните `docker compose up -d`. Отключение сохраняет существующие данные.

Для разового заполнения независимо от флага выполните

```bash
docker compose exec backend python manage.py seed_data
```

Если хотя бы один демоадрес уже занят, команда пропускает весь набор. Повторный запуск сохраняет правки в профилях, проектах и избранном.

## Аватарки

Compose собирает MinIO из исходников по `minio/Dockerfile`. При первой сборке Docker скачает базовые образы, исходники MinIO и зависимости Go. Версия MinIO закреплена в `MINIO_RELEASE` в Dockerfile.

При запуске Compose Django создаёт закрытый бакет `avatars` в MinIO. Файлы сохраняются в томе `minio_data`. Настройки бакета и учётной записи MinIO можно задать в `.env` по примеру `.env_example`.

Создайте администратора командой `docker compose exec backend python manage.py createsuperuser`. Для входа используется email. При создании пользователя Django генерирует PNG с первой буквой имени. В [админке Django](http://localhost:8000/admin/) изображение можно заменить в профиле. Адрес аватарки — `/avatars/<id пользователя>/`.

При обновлении старой базы миграция сохраняет идентификаторы пользователей, хеши паролей и ключи существующих аватарок. До обновления у каждой учётной записи должен быть уникальный непустой email, а имя и фамилия должны укладываться в 124 символа. Телефоны прежних пользователей можно заполнить при редактировании профиля.

## Локальный запуск Django

Если репозиторий ещё не клонирован, начните с этих команд.

```bash
git clone https://github.com/NikitaPelipko/team-finder-ad.git
cd team-finder-ad
```

Создайте `.env` из `.env_example`, если его ещё нет. Для запуска без Nginx задайте `DJANGO_DEBUG=True` в локальном `.env`, чтобы `runserver` раздавал статику. Остановите стек Compose, если он занимает порт 8000. Установите зависимости в активированное виртуальное окружение и поднимите только PostgreSQL.

```bash
python -m pip install -r requirements.txt
docker compose up -d --wait db
python manage.py migrate
python manage.py seed_data --if-enabled
python manage.py runserver
```

Для локального запуска оставьте `POSTGRES_HOST=localhost`. В сети Compose Django подключается к `db:5432`. Если `MINIO_ENDPOINT_URL` не задан, локальный Django сохраняет аватарки в `media/avatars/`.

## Проверка Python-кода

Ruff проверяет стиль PEP 8, имена и порядок импортов. Лимит строки — 79 символов. Настройки находятся в [ruff.toml](ruff.toml). Из корня проекта в активированном виртуальном окружении выполните

```bash
python -m pip install -r requirements-dev.txt
ruff check .
ruff format --check .
```

Для автоматического исправления запустите `ruff check --fix .`, затем `ruff format .`. GitHub Actions выполняет обе проверки без изменения файлов.
