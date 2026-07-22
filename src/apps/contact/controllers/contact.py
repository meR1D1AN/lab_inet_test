"""DMR controllers for contact API."""

from __future__ import annotations

from http import HTTPStatus
from typing import Any, override

from django.http import HttpResponse

from dmr import Body, Controller, modify
from dmr.endpoint import Endpoint
from dmr.errors import ErrorType, format_error
from dmr.plugins.msgspec import MsgspecSerializer

from apps.contact.dto import (
    ContactRequestIn,
    ContactResponseOut,
    HealthResponseOut,
    MetricsResponseOut,
)
from apps.contact.exceptions import (
    ConsentRequiredError,
    RateLimitExceededError,
    ValidationDomainError,
)
from apps.contact.services.contact_service import ContactService
from apps.contact.utils import get_client_ip


class BaseApiController(Controller[MsgspecSerializer]):
    @override
    def format_error(
        self,
        error: str | Exception,
        *,
        loc: str | list[str | int] | None = None,
        error_type: str | ErrorType | None = None,
    ) -> Any:
        default = format_error(error, loc=loc, error_type=error_type)
        return {
            'errors': [
                {
                    'message': detail['msg'],
                    'loc': detail.get('loc'),
                }
                for detail in default['detail']
            ],
        }

    @override
    def handle_error(
        self,
        endpoint: Endpoint,
        controller: Controller[MsgspecSerializer],
        exc: Exception,
    ) -> HttpResponse:
        if isinstance(exc, RateLimitExceededError):
            return self.to_error(
                self.format_error(str(exc), error_type=ErrorType.user_msg),
                status_code=HTTPStatus.TOO_MANY_REQUESTS,
            )
        if isinstance(exc, (ConsentRequiredError, ValidationDomainError)):
            return self.to_error(
                self.format_error(str(exc), error_type=ErrorType.user_msg),
                status_code=HTTPStatus.BAD_REQUEST,
            )
        raise exc from None


class ContactController(BaseApiController):
    @modify(status_code=HTTPStatus.CREATED)
    def post(self, parsed_body: Body[ContactRequestIn]) -> ContactResponseOut:
        service = ContactService()
        return service.process_contact(
            parsed_body,
            client_ip=get_client_ip(self.request),
            user_agent=self.request.META.get('HTTP_USER_AGENT', ''),
        )


class HealthController(BaseApiController):
    def get(self) -> HealthResponseOut:
        return ContactService().get_health()


class MetricsController(BaseApiController):
    def get(self) -> MetricsResponseOut:
        return ContactService().get_metrics()
