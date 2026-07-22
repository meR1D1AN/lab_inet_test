"""Rate limiting service backed by PostgreSQL."""

from __future__ import annotations

from django.conf import settings

from apps.contact.exceptions import RateLimitExceededError
from apps.contact.repositories.contact_repository import ContactRepository


class RateLimitService:
    def __init__(self, repository: ContactRepository | None = None) -> None:
        self._repository = repository or ContactRepository()
        self._limit = settings.RATE_LIMIT_PER_MINUTE

    def enforce(self, *, client_ip: str | None, email: str) -> None:
        ip_count = self._repository.count_recent_by_ip(client_ip or '')
        email_count = self._repository.count_recent_by_email(email)

        if ip_count >= self._limit:
            raise RateLimitExceededError(
                f'Превышен лимит запросов по IP: {self._limit} в минуту.',
            )
        if email_count >= self._limit:
            raise RateLimitExceededError(
                f'Превышен лимит запросов по email: {self._limit} в минуту.',
            )
