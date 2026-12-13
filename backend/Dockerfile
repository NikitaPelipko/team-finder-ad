FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app/backend

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .
COPY frontend/static/fonts/ /app/frontend/static/fonts/

EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
