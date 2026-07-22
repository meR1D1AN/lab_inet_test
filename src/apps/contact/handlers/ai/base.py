"""Base AI provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from apps.contact.handlers.ai.types import AiAnalysisResult


class BaseAiProvider(ABC):
    @abstractmethod
    def analyze(self, *, name: str, comment: str) -> AiAnalysisResult: ...

    @abstractmethod
    def health_check(self) -> bool: ...
