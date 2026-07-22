"""Django admin for contact requests."""

from __future__ import annotations

from django.contrib import admin
from django.http import HttpRequest

from apps.contact.models import AiSettings, ContactRequest


@admin.register(AiSettings)
class AiSettingsAdmin(admin.ModelAdmin):
    fields = ('system_prompt', 'temperature', 'max_tokens', 'updated_at')
    readonly_fields = ('updated_at',)

    def has_add_permission(self, request: HttpRequest) -> bool:
        return not AiSettings.objects.exists()

    def has_delete_permission(
        self,
        request: HttpRequest,
        obj: AiSettings | None = None,
    ) -> bool:
        return False


@admin.register(ContactRequest)
class ContactRequestAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'name',
        'email',
        'phone',
        'processing_status',
        'owner_email_status',
        'user_email_status',
        'ai_provider',
        'ai_status',
        'created_at',
    )
    list_filter = (
        'processing_status',
        'owner_email_status',
        'user_email_status',
        'ai_status',
        'ai_provider',
        'created_at',
    )
    search_fields = ('name', 'email', 'phone', 'comment')
    readonly_fields = (
        'name',
        'phone',
        'email',
        'comment',
        'consent_accepted',
        'client_ip',
        'user_agent',
        'ai_reply_text',
        'ai_sentiment',
        'ai_classification',
        'ai_provider',
        'ai_status',
        'ai_error',
        'owner_email_status',
        'owner_email_error',
        'user_email_status',
        'user_email_error',
        'processing_status',
        'created_at',
        'updated_at',
    )
    ordering = ('-created_at',)
