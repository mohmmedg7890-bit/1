"""Unified application errors with Arabic + English messages."""
from __future__ import annotations


class AppError(Exception):
    code = "app_error"
    status = 400

    def __init__(self, message_en: str, message_ar: str = "", code: str | None = None, status: int | None = None):
        super().__init__(message_en)
        self.message_en = message_en
        self.message_ar = message_ar or message_en
        if code:
            self.code = code
        if status:
            self.status = status

    def to_dict(self) -> dict:
        return {"code": self.code, "message_en": self.message_en,
                "message_ar": self.message_ar, "status": self.status}


class ValidationAppError(AppError):
    code = "validation_error"; status = 422


class NotFoundError(AppError):
    code = "not_found"; status = 404


class ConflictError(AppError):
    code = "conflict"; status = 409


class PermissionDeniedError(AppError):
    code = "permission_denied"; status = 403


class InvalidTransitionError(AppError):
    code = "invalid_transition"; status = 409


class CapabilityNotVerifiedError(AppError):
    """Integration/official capability is not verified for this tenant (spec rules 8-9)."""
    code = "capability_not_verified"; status = 501


class ConfigurationError(AppError):
    """Raised when a required environment/configuration value is missing."""


class NeedsVerificationError(AppError):
    """No verified legal basis exists yet — surface as \u00abيحتاج تحققاً\u00bb (spec rule 8)."""
    code = "needs_verification"; status = 422
