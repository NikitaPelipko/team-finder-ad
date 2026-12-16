# TeamFinder (Пелипко Н.С., [Telegram](https://t.me/plsrflttr))

Django формирует HTML на сервере. Вход по email и паролю использует сессии Django. Формы и кнопки изменения данных отправляют POST с CSRF-токеном.

- `backend/` — проект Django, зависимости Python и Dockerfile.
- `frontend/` — шаблоны Django, CSS, JavaScript и Dockerfile с Nginx.
- `media/` — загруженные файлы.

## Запуск через Docker Compose

Для локальной демонстрации достаточно Docker Compose 2.24 или новее. Из корня репозитория запустите `docker compose up --build -d` и откройте [TeamFinder](http://localhost:8000). Без `.env` используются настройки из `.env_example` с демоданными.

Чтобы изменить настройки, создайте `.env`, если его ещё нет. В PowerShell:

```powershell
Copy-Item .env_example .env
```

Укажите в `.env` свой `DJANGO_SECRET_KEY` и параметры PostgreSQL. Если ключ пуст или отсутствует, Django при запуске создаёт временный ключ. После перезапуска потребуется снова войти на сайт и в админку. При нескольких процессах задайте общий постоянный ключ.

В примере база публикуется на порту 5436. Если выбранный порт занят, задайте свободный порт в `POSTGRES_PORT`. Из корня репозитория запустите:

```bash
docker compose up --build -d
```

Откройте [http://localhost:8000](http://localhost:8000). Nginx отдаёт статику и передаёт запросы страниц в Django. С корневого адреса Django перенаправляет на `/project/list/`. Перед запуском Django Compose ждёт готовности PostgreSQL, после чего применяются миграции. Данные PostgreSQL сохраняются в томе `postgres_data`.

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

Установите зависимости в активированное виртуальное окружение и поднимите только PostgreSQL:

```bash
python -m pip install -r backend/requirements.txt
docker compose up -d --wait db
python backend/manage.py migrate
python backend/manage.py seed_data --if-enabled
python backend/manage.py runserver
```

Для локального запуска оставьте `POSTGRES_HOST=localhost`. В сети Compose Django подключается к `db:5432`. Если `MINIO_ENDPOINT_URL` не задан, локальный Django сохраняет аватарки в `media/avatars/`.

## Проверка Python-кода

Ruff проверяет стиль PEP 8, имена и порядок импортов. Лимит строки — 79 символов. Настройки находятся в [backend/ruff.toml](backend/ruff.toml). Из корня проекта в активированном виртуальном окружении выполните

```bash
python -m pip install -r backend/requirements-dev.txt
ruff check backend
ruff format --check backend
```

Для автоматического исправления запустите `ruff check --fix backend`, затем `ruff format backend`. GitHub Actions выполняет обе проверки без изменения файлов.
