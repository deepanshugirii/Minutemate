from enum import StrEnum


class Failure(StrEnum):
    DISABLED = "integration disabled"
    CONFIG = "missing or invalid configuration"
    MEETING = "invalid meeting URL"
    AUTH = "authentication failed"
    DENIED = "permission denied or request blocked"
    CREDIT = "insufficient credits"
    LIMITED = "rate limited"
    INVALID = "invalid request"
    UNAVAILABLE = "provider unavailable"
    TIMEOUT = "request timeout"
    UNKNOWN = "bot not found or inaccessible"
    CONFLICT = "operation conflict"
    UNEXPECTED = "unexpected provider response"


class RecallError(Exception):
    def __init__(
        self,
        reason: Failure,
        *,
        uncertain_creation: bool = False,
        retry_after: int | None = None,
        retry_blocked: bool = False,
    ):
        self.reason = reason
        self.uncertain_creation = uncertain_creation
        self.retry_after = retry_after
        self.retry_blocked = retry_blocked
        suffix = " (creation outcome uncertain)" if uncertain_creation else ""
        super().__init__(reason.value + suffix)
