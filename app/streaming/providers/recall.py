"""Signed Recall real-time subset. No API calls."""

import base64
import hashlib
import hmac
import json
import math
from collections.abc import Mapping

from app.streaming.events import Control, Presence, Speech, valid_id


def verify(raw: bytes, headers: Mapping[str, str], secret: str, now: int) -> str:
    """Verify exact bytes before parsing. Five minutes is our local freshness policy."""
    try:
        h = {k.lower(): v for k, v in headers.items()}
        delivery = h["webhook-id"]
        stamp = h["webhook-timestamp"]
        if not (
            secret.startswith("whsec_")
            and valid_id(delivery)
            and stamp.isdecimal()
            and abs(now - int(stamp)) <= 300
            and len(raw) <= 131072
        ):
            raise ValueError
        key = base64.b64decode(secret[6:], validate=True)
        if not key:
            raise ValueError
        signed = f"{delivery}.{stamp}.".encode("ascii") + raw
        expected = b"v1," + base64.b64encode(hmac.digest(key, signed, "sha256"))
        if any(
            hmac.compare_digest(expected, s.encode("ascii"))
            for s in h["webhook-signature"].split()
        ):
            return delivery
    except (KeyError, AttributeError, TypeError, ValueError):
        pass
    raise PermissionError("Webhook verification failed")


def micros(timestamp: dict) -> int:
    seconds = timestamp["relative"]
    if type(seconds) not in (float, int) or not math.isfinite(seconds) or seconds < 0:
        raise ValueError
    return round(seconds * 1_000_000)


def adapt(
    raw: bytes,
    headers: Mapping[str, str],
    *,
    secret: str,
    now: int,
    bot: str,
    recording: str,
) -> Control | Presence | Speech:
    delivery = verify(raw, headers, secret, now)
    try:
        payload = json.loads(raw)
    except (ValueError, RecursionError):
        raise ValueError("Invalid Recall event") from None
    return map_verified(payload, delivery, bot, recording)


def map_verified(
    payload: dict, delivery: str, bot: str, recording: str
) -> Control | Presence | Speech:
    """Only for payloads already authenticated against the exact request bytes."""
    try:
        envelope = payload["data"]
        if (
            not valid_id(bot)
            or envelope["bot"]["id"] != bot
            or envelope["recording"]["id"] != recording
        ):
            raise ValueError
        data = envelope["data"]
        participant = data["participant"]
        pid = participant["id"]
        if type(pid) is not int or pid < 0:
            raise ValueError
        args = (recording, delivery)
        event = payload["event"]
        if event in ("participant_events.join", "participant_events.leave"):
            return Presence(
                *args,
                micros(data["timestamp"]),
                str(pid),
                "join" if event == "participant_events.join" else "leave",
                participant["name"] or "Speaker",
            )
        if event not in ("transcript.data", "transcript.partial_data"):
            raise ValueError
        words = data["words"]
        if isinstance(words, dict):
            words = [words]
        if (
            not isinstance(words, list)
            or not words
            or not all(
                isinstance(w, dict)
                and isinstance(w.get("text"), str)
                and w["text"].strip()
                for w in words
            )
        ):
            raise ValueError
        starts = [micros(w["start_timestamp"]) for w in words]
        ends = [
            None if w["end_timestamp"] is None else micros(w["end_timestamp"])
            for w in words
        ]
        if any(
            b is not None and a > b for a, b in zip(starts, ends, strict=True)
        ) or starts != sorted(starts):
            raise ValueError
        if None in ends:
            # A word without a known end cannot be checked against consent boundaries.
            return Control(*args, starts[0], "uncertain")
        # Local identity for a fixed speech interval, never a hash of speech content.
        start, end = min(starts), max(ends)
        segment = hashlib.sha256(f"{pid}:{start}:{end}".encode()).hexdigest()
        return Speech(
            *args,
            start,
            str(pid),
            segment,
            end,
            " ".join(w["text"] for w in words),
            interval_id=True,
            kind="final" if event == "transcript.data" else "partial",
        )
    except (KeyError, ValueError, TypeError, OverflowError, RecursionError):
        pass
    raise ValueError("Invalid Recall event")
