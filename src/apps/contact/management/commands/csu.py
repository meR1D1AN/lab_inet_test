from __future__ import annotations

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Создать суперпользователя из переменных окружения (csu)'

    def handle(self, *args: object, **options: object) -> None:
        username = settings.DJANGO_SUPERUSER_USERNAME
        email = settings.DJANGO_SUPERUSER_EMAIL
        password = settings.DJANGO_SUPERUSER_PASSWORD

        if not username or not password:
            raise CommandError(
                'Задайте DJANGO_SUPERUSER_USERNAME и DJANGO_SUPERUSER_PASSWORD в .env',
            )

        user_model = get_user_model()
        if user_model.objects.filter(username=username).exists():
            self.stdout.write(
                self.style.WARNING(
                    f'Суперпользователь "{username}" уже существует, создание пропущено',
                ),
            )
            return

        user_model.objects.create_superuser(
            username=username,
            email=email,
            password=password,
        )
        self.stdout.write(self.style.SUCCESS(f'Суперпользователь "{username}" создан'))
