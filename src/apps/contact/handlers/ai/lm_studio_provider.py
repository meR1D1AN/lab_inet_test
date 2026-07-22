"""LM Studio OpenAI-compatible AI provider."""

from __future__ import annotations

import json
import re

import httpx
from django.conf import settings

from apps.contact.handlers.ai.base import BaseAiProvider
from apps.contact.handlers.ai.types import AiAnalysisResult
from apps.contact.models import AiSettings, AiStatus

_THINKING_RE = re.compile(
    r'<\|channel>thought.*?<channel\|>',
    re.DOTALL | re.IGNORECASE,
)
_JSON_OBJECT_RE = re.compile(r'\{.*\}', re.DOTALL)
_ALLOWED_CLASSIFICATIONS = frozenset({
    'pricing',
    'cooperation',
    'technical',
    'website',
    'timeline',
    'other',
})


class LmStudioAiProvider(BaseAiProvider):
    def __init__(self) -> None:
        self._base_url = settings.AI_API_BASE_URL.rstrip('/')
        self._api_key = settings.AI_API_KEY
        self._model = settings.AI_MODEL
        self._timeout = settings.AI_REQUEST_TIMEOUT

    def analyze(self, *, name: str, comment: str) -> AiAnalysisResult:
        ai_settings = AiSettings.load()
        payload = {
            'model': self._model,
            'messages': [
                {'role': 'system', 'content': ai_settings.system_prompt},
                {
                    'role': 'user',
                    'content': (
                        f'Имя клиента: {name}\n'
                        f'Комментарий:\n{comment}\n\n'
                        'Сформируй автоответ, тональность и классификацию.'
                    ),
                },
            ],
            'temperature': ai_settings.temperature,
            'max_tokens': ai_settings.max_tokens,
        }
        headers = {
            'Authorization': f'Bearer {self._api_key}',
            'Content-Type': 'application/json',
        }

        with httpx.Client(timeout=self._timeout) as client:
            response = client.post(
                f'{self._base_url}/chat/completions',
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        content = data['choices'][0]['message']['content']
        parsed = self._parse_content(content)
        return AiAnalysisResult(
            reply_text=parsed['reply_text'],
            sentiment=parsed['sentiment'],
            classification=parsed['classification'],
            provider='lm_studio',
            status=AiStatus.SUCCESS,
        )

    def health_check(self) -> bool:
        try:
            with httpx.Client(timeout=5) as client:
                response = client.get(f'{self._base_url}/models')
                return response.status_code < 500
        except httpx.HTTPError:
            return False

    def _parse_content(self, content: str) -> dict[str, str]:
        cleaned = _THINKING_RE.sub('', content.strip()).strip()
        if cleaned.startswith('```'):
            cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned)
            cleaned = re.sub(r'\s*```$', '', cleaned)

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError:
            match = _JSON_OBJECT_RE.search(cleaned)
            if not match:
                raise
            parsed = json.loads(match.group(0))

        reply_text = str(parsed.get('reply_text', '')).strip()
        sentiment = str(parsed.get('sentiment', 'neutral')).strip().lower()
        classification = str(parsed.get('classification', 'other')).strip().lower()

        if not reply_text:
            raise ValueError('Empty reply_text from AI')
        if sentiment not in {'positive', 'neutral', 'negative'}:
            sentiment = 'neutral'
        if classification not in _ALLOWED_CLASSIFICATIONS:
            classification = 'other'

        return {
            'reply_text': reply_text,
            'sentiment': sentiment,
            'classification': classification,
        }
