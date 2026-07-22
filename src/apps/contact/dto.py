"""API DTOs based on msgspec."""

from __future__ import annotations

import msgspec


class ContactRequestIn(msgspec.Struct):
    name: str
    phone: str
    email: str
    comment: str
    consent_accepted: bool


class EmailDeliveryInfo(msgspec.Struct):
    status: str
    error: str | None = None


class AiResultInfo(msgspec.Struct):
    provider: str
    status: str
    sentiment: str | None = None
    classification: str | None = None
    reply_preview: str | None = None
    error: str | None = None


class ContactResponseOut(msgspec.Struct):
    id: int
    message: str
    processing_status: str
    owner_email: EmailDeliveryInfo
    user_email: EmailDeliveryInfo
    ai: AiResultInfo


class HealthComponent(msgspec.Struct):
    status: str
    detail: str | None = None


class HealthResponseOut(msgspec.Struct):
    status: str
    database: HealthComponent
    ai: HealthComponent


class MetricsResponseOut(msgspec.Struct):
    total_requests: int
    completed_requests: int
    failed_requests: int
    owner_emails_sent: int
    user_emails_sent: int
    ai_success_count: int
    ai_fallback_count: int
    sentiment_distribution: dict[str, int]
    classification_distribution: dict[str, int]
