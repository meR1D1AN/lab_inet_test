"""Shared AI result type."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class AiAnalysisResult:
    reply_text: str
    sentiment: str
    classification: str
    provider: str
    status: str
    error: str = ''
