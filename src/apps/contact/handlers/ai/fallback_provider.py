"""Rule-based AI fallback provider."""

from __future__ import annotations

from apps.contact.handlers.ai.base import BaseAiProvider
from apps.contact.handlers.ai.types import AiAnalysisResult
from apps.contact.models import AiStatus

_POSITIVE_WORDS = (
    'спасибо',
    'отлично',
    'интересно',
    'хочу',
    'нравится',
    'готов',
    'сотруднич',
)
_NEGATIVE_WORDS = (
    'плохо',
    'дорого',
    'жалоб',
    'разочар',
    'не устраивает',
    'проблем',
    'срочно исправ',
)
_CLASSIFICATION_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ('pricing', ('стоим', 'цена', 'бюджет', 'оплат', 'тариф')),
    ('cooperation', ('сотруднич', 'партнер', 'ваканс', 'работ')),
    ('technical', ('backend', 'api', 'django', 'python', 'бот', 'интеграц')),
    ('website', ('сайт', 'лендинг', 'верст', 'дизайн', 'frontend')),
    ('timeline', ('срок', 'дедлайн', 'когда', 'быстро')),
)


class FallbackAiProvider(BaseAiProvider):
    def analyze(self, *, name: str, comment: str) -> AiAnalysisResult:
        return AiAnalysisResult(
            reply_text=(
                f'Здравствуйте, {name}! Спасибо за обращение. '
                'Мы получили ваше сообщение и свяжемся с вами в ближайшее время. '
                'Если вопрос срочный, укажите удобный способ связи в ответном письме.'
            ),
            sentiment=self._detect_sentiment(comment),
            classification=self._detect_classification(comment),
            provider='fallback',
            status=AiStatus.FALLBACK,
        )

    def health_check(self) -> bool:
        return True

    def _detect_sentiment(self, comment: str) -> str:
        lowered = comment.lower()
        positive_hits = sum(word in lowered for word in _POSITIVE_WORDS)
        negative_hits = sum(word in lowered for word in _NEGATIVE_WORDS)
        if negative_hits > positive_hits:
            return 'negative'
        if positive_hits > negative_hits:
            return 'positive'
        return 'neutral'

    def _detect_classification(self, comment: str) -> str:
        lowered = comment.lower()
        for label, keywords in _CLASSIFICATION_RULES:
            if any(keyword in lowered for keyword in keywords):
                return label
        return 'other'
