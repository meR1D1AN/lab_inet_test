"""Business logic for contact requests."""

from __future__ import annotations

import logging
import re
import threading

from django.db import close_old_connections, connection

from apps.contact.dto import (
    AiResultInfo,
    ContactRequestIn,
    ContactResponseOut,
    EmailDeliveryInfo,
    HealthComponent,
    HealthResponseOut,
    MetricsResponseOut,
)
from apps.contact.exceptions import ConsentRequiredError, ValidationDomainError
from apps.contact.handlers.ai.composite_provider import CompositeAiProvider
from apps.contact.handlers.smtp_handler import SmtpHandler
from apps.contact.models import ContactRequest, EmailStatus, ProcessingStatus
from apps.contact.repositories.contact_repository import ContactRepository
from apps.contact.services.rate_limit_service import RateLimitService

logger = logging.getLogger(__name__)

_EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
_PHONE_RE = re.compile(r'^\+?[\d\s\-()]{7,20}$')


class ContactService:
    def __init__(
        self,
        repository: ContactRepository | None = None,
        rate_limit_service: RateLimitService | None = None,
        ai_provider: CompositeAiProvider | None = None,
        mail_handler: SmtpHandler | None = None,
    ) -> None:
        self._repository = repository or ContactRepository()
        self._rate_limit_service = rate_limit_service or RateLimitService(
            self._repository,
        )
        self._ai_provider = ai_provider or CompositeAiProvider()
        self._mail_handler = mail_handler or SmtpHandler()

    def process_contact(
        self,
        payload: ContactRequestIn,
        *,
        client_ip: str | None,
        user_agent: str,
    ) -> ContactResponseOut:
        self._validate_domain_rules(payload)
        self._rate_limit_service.enforce(
            client_ip=client_ip,
            email=payload.email,
        )

        contact = self._repository.create_received(
            payload,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        self._repository.mark_processing(contact)

        threading.Thread(
            target=self._process_ai_and_email,
            args=(contact.id,),
            daemon=True,
            name=f'contact-process-{contact.id}',
        ).start()

        return ContactResponseOut(
            id=contact.id,
            message='Обращение успешно принято.',
            processing_status=ProcessingStatus.PROCESSING,
            owner_email=EmailDeliveryInfo(status=EmailStatus.PENDING),
            user_email=EmailDeliveryInfo(status=EmailStatus.PENDING),
            ai=AiResultInfo(provider='pending', status='pending'),
        )

    def _process_ai_and_email(self, contact_id: int) -> None:
        close_old_connections()
        try:
            contact = ContactRequest.objects.get(pk=contact_id)
            ai_result = self._ai_provider.analyze(
                name=contact.name,
                comment=contact.comment,
            )
            self._repository.update_ai_result(
                contact,
                reply_text=ai_result.reply_text,
                sentiment=ai_result.sentiment,
                classification=ai_result.classification,
                provider=ai_result.provider,
                status=ai_result.status,
                error=ai_result.error,
            )

            owner_status, owner_error = self._mail_handler.send_owner_notification(
                contact,
            )
            user_status, user_error = self._mail_handler.send_user_notification(contact)
            self._repository.update_email_status(
                contact,
                owner_status=owner_status,
                owner_error=owner_error,
                user_status=user_status,
                user_error=user_error,
            )

            if owner_status == EmailStatus.FAILED and user_status == EmailStatus.FAILED:
                self._repository.mark_failed(contact)
            else:
                self._repository.mark_completed(contact)

            logger.info(
                'Contact processed in background',
                extra={
                    'extra_data': {
                        'contact_id': contact.id,
                        'ai_provider': ai_result.provider,
                        'owner_email_status': owner_status,
                        'user_email_status': user_status,
                    },
                },
            )
        except Exception:
            logger.exception('Background contact processing failed for id=%s', contact_id)
            contact = ContactRequest.objects.filter(pk=contact_id).first()
            if contact is not None:
                self._repository.mark_failed(contact)
        finally:
            close_old_connections()

    def get_health(self) -> HealthResponseOut:
        db_status = self._check_database()
        ai_available = self._ai_provider.health_check()
        overall = 'ok' if db_status.status == 'ok' else 'degraded'
        return HealthResponseOut(
            status=overall,
            database=db_status,
            ai=HealthComponent(
                status='ok' if ai_available else 'degraded',
                detail='LM Studio доступен' if ai_available else 'Используется fallback',
            ),
        )

    def get_metrics(self) -> MetricsResponseOut:
        return MetricsResponseOut(**self._repository.get_metrics())

    def _validate_domain_rules(self, payload: ContactRequestIn) -> None:
        if not payload.consent_accepted:
            raise ConsentRequiredError(
                'Необходимо согласие на обработку персональных данных.',
            )

        name = payload.name.strip()
        phone = payload.phone.strip()
        email = payload.email.strip().lower()
        comment = payload.comment.strip()

        if len(name) < 2:
            raise ValidationDomainError('Имя должно содержать минимум 2 символа.')
        if not _PHONE_RE.match(phone):
            raise ValidationDomainError('Некорректный формат телефона.')
        if not _EMAIL_RE.match(email):
            raise ValidationDomainError('Некорректный формат email.')
        if len(comment) < 10:
            raise ValidationDomainError(
                'Комментарий должен содержать минимум 10 символов.',
            )
        if len(comment) > 5000:
            raise ValidationDomainError(
                'Комментарий не должен превышать 5000 символов.',
            )

    def _check_database(self) -> HealthComponent:
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
                cursor.fetchone()
            return HealthComponent(status='ok')
        except Exception as exc:  # noqa: BLE001
            return HealthComponent(status='error', detail=str(exc))
