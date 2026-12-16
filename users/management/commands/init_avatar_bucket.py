from http import HTTPStatus

from botocore.exceptions import ClientError
from django.conf import settings
from django.core.files.storage import storages
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Подготовка бакета аватаров при запуске приложения."""

    help = "Ensure the configured MinIO avatar bucket exists."

    def handle(self, *args, **options):
        """Создаёт отсутствующий бакет, если настроен MinIO."""
        if not settings.MINIO_ENDPOINT_URL:
            return

        storage = storages["avatars"]
        client = storage.connection.meta.client
        bucket = storage.bucket_name
        try:
            client.head_bucket(Bucket=bucket)
        except ClientError as exc:
            if (
                exc.response["ResponseMetadata"]["HTTPStatusCode"]
                != HTTPStatus.NOT_FOUND
            ):
                raise
            client.create_bucket(Bucket=bucket)
