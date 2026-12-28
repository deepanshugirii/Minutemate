"""Conservative baseline. Relative dates stay unresolved until Phase 2."""

import hashlib
import re
from datetime import date

from app.parsing.clean import Segment, Turn
from app.schemas import Kind, Point

VERSION = "v0_rules"
DATE = re.compile(
    r"\b(?:\d{4}-\d\d-\d\d|kal(?: tak)?|next week|month end|(?:mon|tues|wednes|thurs|fri|satur|sun)day(?: tak)?)\b",
    re.IGNORECASE,
)


def classify(text: str) -> Kind | None:
    if text.endswith("?"):
        return "question"
    if re.search(r"\b(decided|agreed|approved|finalised)\b", text, re.IGNORECASE):
        return "decision"
    if re.search(r"\b(will|need to|karna|bhejna|dekhna|i'll|please)\b", text, re.IGNORECASE):
        return "action"
    return None


def attributes(point: Point, text: str, speakers: set[str]) -> None:
    if re.search(r"\bi(?: will|'ll)\b", text, re.IGNORECASE):
        point.owner = point.speaker
        point.owner_source = "speaker"
    else:
        subject = text.partition(" will ")[0].strip().title()
        if " will " in text and subject in speakers:
            point.owner = subject
            point.owner_source = "named_in_quote"
    if match := DATE.search(text):
        point.due_date_raw = match[0]
        if match[0].lower() == "kal":
            point.flags.append("ambiguous_date")
        if match[0][0].isdigit():
            try:
                point.due_date = date.fromisoformat(match[0])
                point.due_date_source = "explicit"
            except ValueError:
                point.flags.append("invalid_date")
    if not point.owner:
        point.missing.append("owner")
    if not point.due_date:
        point.missing.append("due_date")


def extract_segment(
    meeting_id: str, run_id: str, speaker: str, segment: Segment, speakers: set[str]
) -> Point | None:
    kind = classify(segment.text)
    if not kind:
        return None
    normalized = " ".join(segment.quote.casefold().split())
    key = f"{meeting_id}\0{speaker}\0{normalized}"
    point = Point(
        point_id=hashlib.sha256(key.encode()).hexdigest(),
        speaker=speaker,
        type=kind,
        original_quote=segment.quote,
        rewrite=segment.text,
        confidence=0.4,
        flags=["rules_mode", "low_confidence"],
        version=VERSION,
        run_id=run_id,
    )
    if kind == "action":
        attributes(point, segment.text, speakers)
    return point


def extract(meeting_id: str, run_id: str, turns: list[Turn]) -> list[Point]:
    speakers = {turn.speaker for turn in turns}
    unique = {}
    for turn in turns:
        for segment in turn.segments:
            point = extract_segment(meeting_id, run_id, turn.speaker, segment, speakers)
            if point:
                unique[point.point_id] = point
    return list(unique.values())
