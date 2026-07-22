"""Disable CSRF enforcement for JSON API routes."""

from __future__ import annotations

from collections.abc import Callable

from django.http import HttpRequest, HttpResponse


class DisableCSRFForApiMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.path.startswith('/api/'):
            request._dont_enforce_csrf_checks = True  # noqa: SLF001
        return self.get_response(request)
