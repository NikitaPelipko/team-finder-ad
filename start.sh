#!/bin/sh
set -e

python manage.py init_avatar_bucket
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py seed_data --if-enabled
exec gunicorn team_finder.wsgi:application --bind 0.0.0.0:8000 --threads 4
