"""Domain models for contact requests."""

from django.db import models


class ProcessingStatus(models.TextChoices):
    RECEIVED = 'received', 'Получено'
    PROCESSING = 'processing', 'В обработке'
    COMPLETED = 'completed', 'Завершено'
    FAILED = 'failed', 'Ошибка'


class EmailStatus(models.TextChoices):
    PENDING = 'pending', 'Ожидает'
    SENT = 'sent', 'Отправлено'
    FAILED = 'failed', 'Ошибка'
    SKIPPED = 'skipped', 'Пропущено'


class AiStatus(models.TextChoices):
    SUCCESS = 'success', 'Успех'
    FALLBACK = 'fallback', 'Fallback'
    FAILED = 'failed', 'Ошибка'


class ContactRequest(models.Model):
    name = models.CharField('Имя', max_length=150)
    phone = models.CharField('Телефон', max_length=32)
    email = models.EmailField('Email')
    comment = models.TextField('Комментарий', max_length=5000)
    consent_accepted = models.BooleanField('Согласие на обработку данных')

    client_ip = models.GenericIPAddressField('IP клиента', null=True, blank=True)
    user_agent = models.CharField('User-Agent', max_length=512, blank=True)

    ai_reply_text = models.TextField('AI автоответ', blank=True)
    ai_sentiment = models.CharField('AI тональность', max_length=32, blank=True)
    ai_classification = models.CharField('AI классификация', max_length=64, blank=True)
    ai_provider = models.CharField('AI провайдер', max_length=32, blank=True)
    ai_status = models.CharField(
        'Статус AI',
        max_length=16,
        choices=AiStatus.choices,
        blank=True,
    )
    ai_error = models.TextField('Ошибка AI', blank=True)

    owner_email_status = models.CharField(
        'Статус письма владельцу',
        max_length=16,
        choices=EmailStatus.choices,
        default=EmailStatus.PENDING,
    )
    owner_email_error = models.TextField('Ошибка письма владельцу', blank=True)
    user_email_status = models.CharField(
        'Статус письма пользователю',
        max_length=16,
        choices=EmailStatus.choices,
        default=EmailStatus.PENDING,
    )
    user_email_error = models.TextField('Ошибка письма пользователю', blank=True)

    processing_status = models.CharField(
        'Статус обработки',
        max_length=16,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.RECEIVED,
    )

    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)

    class Meta:
        db_table = 'contact_requests'
        verbose_name = 'Обращение'
        verbose_name_plural = 'Обращения'
        ordering = ('-created_at',)
        indexes = [
            models.Index(fields=['created_at']),
            models.Index(fields=['email', 'created_at']),
            models.Index(fields=['client_ip', 'created_at']),
            models.Index(fields=['processing_status']),
        ]

    def __str__(self) -> str:
        return f'{self.name} <{self.email}> ({self.created_at:%Y-%m-%d %H:%M})'


DEFAULT_AI_SYSTEM_PROMPT = (
    'Ты помощник backend-разработчика. Анализируй обращения с лендинга. '
    'Не рассуждай вслух. Отвечай строго JSON без markdown и без reasoning-блоков: '
    '{"reply_text":"...", "sentiment":"positive|neutral|negative", '
    '"classification":"pricing|cooperation|technical|website|timeline|other"}. '
    'reply_text - вежливый автоответ на русском, 2-4 предложения.'
)
DEFAULT_AI_TEMPERATURE = 0.4
DEFAULT_AI_MAX_TOKENS = 1200


class AiSettings(models.Model):
    system_prompt = models.TextField(
        'Системный промпт',
        default=DEFAULT_AI_SYSTEM_PROMPT,
    )
    temperature = models.FloatField(
        'Temperature',
        default=DEFAULT_AI_TEMPERATURE,
    )
    max_tokens = models.PositiveIntegerField(
        'Max tokens',
        default=DEFAULT_AI_MAX_TOKENS,
    )
    updated_at = models.DateTimeField('Обновлено', auto_now=True)

    class Meta:
        db_table = 'ai_settings'
        verbose_name = 'Настройки AI'
        verbose_name_plural = 'Настройки AI'

    def save(self, *args, **kwargs) -> None:
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls) -> AiSettings:
        obj, _ = cls.objects.get_or_create(
            pk=1,
            defaults={
                'system_prompt': DEFAULT_AI_SYSTEM_PROMPT,
                'temperature': DEFAULT_AI_TEMPERATURE,
                'max_tokens': DEFAULT_AI_MAX_TOKENS,
            },
        )
        return obj

    def __str__(self) -> str:
        return 'Настройки AI'
