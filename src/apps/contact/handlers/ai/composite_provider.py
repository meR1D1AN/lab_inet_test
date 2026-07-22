"""Composite AI provider with graceful fallback."""

from __future__ import annotations

import logging

from apps.contact.handlers.ai.base import BaseAiProvider
from apps.contact.handlers.ai.fallback_provider import FallbackAiProvider
from apps.contact.handlers.ai.lm_studio_provider import LmStudioAiProvider
from apps.contact.handlers.ai.types import AiAnalysisResult

logger = logging.getLogger(__name__)


class CompositeAiProvider(BaseAiProvider):
    def __init__(
        self,
        primary: BaseAiProvider | None = None,
        fallback: BaseAiProvider | None = None,
    ) -> None:
        self._primary = primary or LmStudioAiProvider()
        self._fallback = fallback or FallbackAiProvider()

    def analyze(self, *, name: str, comment: str) -> AiAnalysisResult:
        try:
            return self._primary.analyze(name=name, comment=comment)
        except Exception as exc:  # noqa: BLE001
            logger.info('Switching to AI fallback: %s', exc)
            result = self._fallback.analyze(name=name, comment=comment)
            result.error = str(exc)
            return result

    def health_check(self) -> bool:
        return self._primary.health_check()
