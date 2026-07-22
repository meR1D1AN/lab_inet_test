"""Request logging middleware."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

logger = logging.getLogger('apps.contact')


class RequestLoggingMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        started = time.perf_counter()
        response = self.get_response(request)
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        client_ip = request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip()
        if not client_ip:
            client_ip = request.META.get('REMOTE_ADDR', '')

        logger.info(
            '%s %s -> %s',
            request.method,
            request.path,
            response.status_code,
            extra={
                'extra_data': {
                    'method': request.method,
                    'path': request.path,
                    'status_code': response.status_code,
                    'duration_ms': duration_ms,
                    'client_ip': client_ip,
                    'user_agent': request.META.get('HTTP_USER_AGENT', '')[:512],
                },
            },
        )
        return response
