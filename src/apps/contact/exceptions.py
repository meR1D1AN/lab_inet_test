"""Custom exceptions for contact domain."""

from __future__ import annotations


class ContactDomainError(Exception):
    pass


class RateLimitExceededError(ContactDomainError):
    pass


class ConsentRequiredError(ContactDomainError):
    pass


class ValidationDomainError(ContactDomainError):
    pass
