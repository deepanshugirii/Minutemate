"""Deliberately narrow allowlist. Never resolve, follow or decode a link."""

import re

from pydantic import SecretStr

from .errors import Failure, RecallError

_MEET = re.compile(r"https://meet\.google\.com/[a-z]{3}-[a-z]{4}-[a-z]{3}")
_ZOOM = re.compile(
    r"https://(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)?zoom\.(?:us|com)"
    r"/j/[0-9]{9,11}(?:\?pwd=(?:[A-Za-z0-9._~+=-]|%[0-9a-fA-F]{2})+)?"
)


def validate_meeting_url(value: str) -> SecretStr:
    if (
        isinstance(value, str)
        and len(value) <= 2048
        and (_MEET.fullmatch(value) or _ZOOM.fullmatch(value))
    ):
        return SecretStr(value)
    raise RecallError(Failure.MEETING)
