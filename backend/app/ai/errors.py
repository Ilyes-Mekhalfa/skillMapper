"""User-presentable errors raised by the analysis pipeline."""

from enum import StrEnum


class AnalysisErrorCode(StrEnum):
    """Stable machine-readable analysis failure codes."""

    INVALID_PDF = "INVALID_PDF"
    EMPTY_TEXT = "EMPTY_TEXT"
    NO_SKILLS_FOUND = "NO_SKILLS_FOUND"
    NO_MARKET_DATA = "NO_MARKET_DATA"
    TIMEOUT = "TIMEOUT"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class AnalysisError(Exception):
    """An expected analysis failure with a safe French message and reason."""

    def __init__(
        self,
        code: AnalysisErrorCode,
        message: str,
        reason: str,
    ) -> None:
        self.code = code
        self.message = message
        self.reason = reason
        super().__init__(message)

    def to_dict(self) -> dict[str, str]:
        """Return safe structured details; for example, INVALID_PDF and not_a_pdf."""
        return {
            "code": self.code.value,
            "message": self.message,
            "reason": self.reason,
        }
