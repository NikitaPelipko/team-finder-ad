FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY manage.py .
COPY team_finder/ team_finder/
COPY projects/ projects/
COPY users/ users/
COPY templates/ templates/
COPY static/ static/
COPY tests/ tests/

EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
