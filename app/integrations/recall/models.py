import json
import re
from dataclasses import dataclass, field
from uuid import UUID

from pydantic import SecretBytes

from .config import RecallConfig
from .meeting_url import validate_meeting_url

# Recall v1.11 bot status changes. Never forward arbitrary provider codes.
_STATUSES = frozenset(
    {
        "joining_call",
        "in_waiting_room",
        "in_call_not_recording",
        "recording_permission_allowed",
        "recording_permission_denied",
        "in_call_recording",
        "call_ended",
        "done",
        "fatal",
    }
)


@dataclass(frozen=True)
class BotRequest:
    body: SecretBytes


def build_bot_request(config: RecallConfig, meeting_url: str) -> BotRequest:
    config.validate()
    meeting = validate_meeting_url(meeting_url)
    payload = {
        "meeting_url": meeting.get_secret_value(),
        "bot_name": config.bot_name,
        "recording_config": {
            "retention": None,
            "video_mixed_mp4": None,
            "meeting_metadata": None,
            "participant_events": {},
            "transcript": {
                "provider": {
                    "recallai_streaming": {
                        "mode": config.mode,
                        "language_code": config.language,
                    }
                }
            },
            "realtime_endpoints": [
                {
                    "type": "webhook",
                    "url": config.public_base_url.rstrip("/")
                    + "/webhooks/recall/realtime",
                    "events": [
                        "participant_events.join",
                        "participant_events.leave",
                        "transcript.data",
                    ],
                }
            ],
        },
    }
    return BotRequest(SecretBytes(json.dumps(payload).encode()))


@dataclass(frozen=True)
class Bot:
    id: UUID
    statuses: tuple[str, ...] = field(repr=False)

    @classmethod
    def parse(cls, body: bytes, expected: UUID | None) -> "Bot":
        data = json.loads(body)
        raw_id = data["id"]
        if not isinstance(raw_id, str):
            raise TypeError
        bot_id = UUID(raw_id)
        if not bot_id.int or str(bot_id) != raw_id.lower():
            raise ValueError
        changes = data["status_changes"]
        if (expected is not None and expected != bot_id) or not isinstance(
            changes, list
        ):
            raise ValueError
        codes = []
        for change in changes:
            code = change.get("code") if isinstance(change, dict) else None
            if not isinstance(code, str) or not re.fullmatch(
                r"[a-z][a-z0-9_]{0,79}", code
            ):
                raise ValueError
            codes.append(code if code in _STATUSES else "unknown")
        return cls(bot_id, tuple(codes))
