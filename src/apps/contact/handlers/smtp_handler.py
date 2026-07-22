"""SMTP email handler."""

from __future__ import annotations

import logging

from django.conf import settings
from django.core.mail import EmailMessage

from apps.contact.models import ContactRequest, EmailStatus

logger = logging.getLogger(__name__)


class SmtpHandler:
    def send_owner_notification(self, contact: ContactRequest) -> tuple[str, str]:
        subject = f'[Заявка #{contact.id}] Новое обращение: {contact.name}'
        body = (
            'Поступила новая заявка с лендинга.\n\n'
            f'ID: {contact.id}\n'
            f'Имя: {contact.name}\n'
            f'Телефон: {contact.phone}\n'
            f'Email: {contact.email}\n'
            f'Комментарий:\n{contact.comment}\n\n'
            f'AI тональность: {contact.ai_sentiment or "-"}\n'
            f'AI классификация: {contact.ai_classification or "-"}\n'
            f'AI провайдер: {contact.ai_provider or "-"}\n'
        )
        return self._send(
            subject=subject,
            body=body,
            recipient=settings.OWNER_EMAIL,
            reply_to=contact.email,
        )

    def send_user_notification(self, contact: ContactRequest) -> tuple[str, str]:
        subject = 'Ваше обращение получено'
        body = contact.ai_reply_text or (
            f'Здравствуйте, {contact.name}! Мы получили ваше обращение '
            'и свяжемся с вами в ближайшее время.'
        )
        return self._send(
            subject=subject,
            body=body,
            recipient=contact.email,
        )

    def _send(
        self,
        *,
        subject: str,
        body: str,
        recipient: str,
        reply_to: str | None = None,
    ) -> tuple[str, str]:
        if not recipient:
            return EmailStatus.SKIPPED, 'Recipient email is not configured'
        try:
            headers = {'Reply-To': reply_to} if reply_to else {}
            message = EmailMessage(
                subject=subject,
                body=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[recipient],
                headers=headers,
            )
            if message.send(fail_silently=False) < 1:
                return EmailStatus.FAILED, 'SMTP backend returned 0 sent messages'
            logger.info('Email sent to %s', recipient)
            return EmailStatus.SENT, ''
        except Exception as exc:  # noqa: BLE001
            logger.exception('Failed to send email to %s', recipient)
            return EmailStatus.FAILED, str(exc)
