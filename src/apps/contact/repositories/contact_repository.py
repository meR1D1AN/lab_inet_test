"""Repository layer for contact requests."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.db.models import Count
from django.utils import timezone

from apps.contact.dto import ContactRequestIn
from apps.contact.models import (
    AiStatus,
    ContactRequest,
    EmailStatus,
    ProcessingStatus,
)


class ContactRepository:
    def create_received(
        self,
        payload: ContactRequestIn,
        *,
        client_ip: str | None,
        user_agent: str,
    ) -> ContactRequest:
        return ContactRequest.objects.create(
            name=payload.name.strip(),
            phone=payload.phone.strip(),
            email=payload.email.strip().lower(),
            comment=payload.comment.strip(),
            consent_accepted=payload.consent_accepted,
            client_ip=client_ip,
            user_agent=user_agent[:512],
            processing_status=ProcessingStatus.RECEIVED,
        )

    def mark_processing(self, contact: ContactRequest) -> ContactRequest:
        contact.processing_status = ProcessingStatus.PROCESSING
        contact.save(update_fields=['processing_status', 'updated_at'])
        return contact

    def update_ai_result(
        self,
        contact: ContactRequest,
        *,
        reply_text: str,
        sentiment: str,
        classification: str,
        provider: str,
        status: str,
        error: str = '',
    ) -> ContactRequest:
        contact.ai_reply_text = reply_text
        contact.ai_sentiment = sentiment
        contact.ai_classification = classification
        contact.ai_provider = provider
        contact.ai_status = status
        contact.ai_error = error
        contact.save(
            update_fields=[
                'ai_reply_text',
                'ai_sentiment',
                'ai_classification',
                'ai_provider',
                'ai_status',
                'ai_error',
                'updated_at',
            ],
        )
        return contact

    def update_email_status(
        self,
        contact: ContactRequest,
        *,
        owner_status: str | None = None,
        owner_error: str = '',
        user_status: str | None = None,
        user_error: str = '',
    ) -> ContactRequest:
        update_fields: list[str] = ['updated_at']
        if owner_status is not None:
            contact.owner_email_status = owner_status
            contact.owner_email_error = owner_error
            update_fields.extend(['owner_email_status', 'owner_email_error'])
        if user_status is not None:
            contact.user_email_status = user_status
            contact.user_email_error = user_error
            update_fields.extend(['user_email_status', 'user_email_error'])
        contact.save(update_fields=update_fields)
        return contact

    def mark_completed(self, contact: ContactRequest) -> ContactRequest:
        contact.processing_status = ProcessingStatus.COMPLETED
        contact.save(update_fields=['processing_status', 'updated_at'])
        return contact

    def mark_failed(self, contact: ContactRequest) -> ContactRequest:
        contact.processing_status = ProcessingStatus.FAILED
        contact.save(update_fields=['processing_status', 'updated_at'])
        return contact

    def count_recent_by_ip(self, client_ip: str, *, window_minutes: int = 1) -> int:
        if not client_ip:
            return 0
        since = timezone.now() - timedelta(minutes=window_minutes)
        return ContactRequest.objects.filter(
            client_ip=client_ip,
            created_at__gte=since,
        ).count()

    def count_recent_by_email(self, email: str, *, window_minutes: int = 1) -> int:
        since = timezone.now() - timedelta(minutes=window_minutes)
        return ContactRequest.objects.filter(
            email=email.strip().lower(),
            created_at__gte=since,
        ).count()

    def get_metrics(self) -> dict[str, Any]:
        total = ContactRequest.objects.count()
        completed = ContactRequest.objects.filter(
            processing_status=ProcessingStatus.COMPLETED,
        ).count()
        failed = ContactRequest.objects.filter(
            processing_status=ProcessingStatus.FAILED,
        ).count()
        owner_sent = ContactRequest.objects.filter(
            owner_email_status=EmailStatus.SENT,
        ).count()
        user_sent = ContactRequest.objects.filter(
            user_email_status=EmailStatus.SENT,
        ).count()
        ai_success = ContactRequest.objects.filter(ai_status=AiStatus.SUCCESS).count()
        ai_fallback = ContactRequest.objects.filter(ai_status=AiStatus.FALLBACK).count()

        sentiment_rows = (
            ContactRequest.objects.exclude(ai_sentiment='')
            .values('ai_sentiment')
            .annotate(count=Count('id'))
        )
        classification_rows = (
            ContactRequest.objects.exclude(ai_classification='')
            .values('ai_classification')
            .annotate(count=Count('id'))
        )

        return {
            'total_requests': total,
            'completed_requests': completed,
            'failed_requests': failed,
            'owner_emails_sent': owner_sent,
            'user_emails_sent': user_sent,
            'ai_success_count': ai_success,
            'ai_fallback_count': ai_fallback,
            'sentiment_distribution': {
                row['ai_sentiment']: row['count'] for row in sentiment_rows
            },
            'classification_distribution': {
                row['ai_classification']: row['count'] for row in classification_rows
            },
        }
