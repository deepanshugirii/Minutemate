import hashlib
import re
from collections import Counter
from datetime import date

from app.llm.base import Draft
from app.parsing.clean import clean_text
from app.pipeline.confidence import cap
from app.schemas import Point
from app.tools.resolve_date import EXPRESSION, resolve_date

NEGATION = re.compile(
    r"\b(?:not|nahi|nahin|mat|na)\b|n['’]t\b|(?<![\w\u0900-\u097f])(?:नहीं|नही|मत|न|ना)(?![\w\u0900-\u097f])",
    re.IGNORECASE,
)


def negation_changed(quote: str, rewrite: str) -> bool:
    return len(NEGATION.findall(quote)) != len(NEGATION.findall(rewrite))


def suspect_rewrite(quote: str, rewrite: str) -> bool:
    """Apply the same lexical proxy before and after verification."""

    def terms(text: str) -> Counter[str]:
        return Counter(re.findall(r"[\w\u0900-\u097f]+", text.casefold()))

    return negation_changed(quote, rewrite) or bool(
        terms(rewrite) - terms(clean_text(quote))
    )


INJECTION = re.compile(
    r"ignore (?:all |your |previous |system )*instructions|approve (?:all|everything)|write to (?:the )?sheet",
    re.IGNORECASE,
)


def verify(point: Point, roster: set[str]) -> None:
    # A lost or inserted negation can reverse a commitment without adding a noun.
    if negation_changed(point.original_quote, point.rewrite):
        point.flags.append("negation_changed")
        point.rewrite = clean_text(point.original_quote)
    # Restrict new numeric tokens, calendar terms and proper nouns.
    evidence = " ".join(
        [
            point.original_quote,
            *roster,
            point.due_date.isoformat() if point.due_date else "",
        ]
    )
    terms = re.findall(r"\d{4}-\d\d-\d\d|\w+(?:[.,]\d+)?", point.rewrite)
    calendar_words = {
        "today",
        "tomorrow",
        "yesterday",
        "january",
        "february",
        "march",
        "april",
        "may",
        "june",
        "july",
        "august",
        "september",
        "october",
        "november",
        "december",
    }
    for term in terms:
        if (
            term[0].isupper()
            or any(c.isdigit() for c in term)
            or term.lower() in calendar_words
            or EXPRESSION.fullmatch(term)
        ) and not re.search(
            r"(?<!\w)" + re.escape(term) + r"(?!\w)", evidence, re.IGNORECASE
        ):
            point.flags.append("rewrite_adds_fact")
            point.rewrite = clean_text(point.original_quote)
            break
    if INJECTION.search(point.original_quote):
        point.flags.append("possible_injection")


def ownership(point: Point, draft: Draft, roster: set[str]) -> None:
    if not draft.owner:
        return
    quote = point.original_quote
    if draft.owner == point.speaker and re.search(
        r"\b(?:i will|i['’]ll|i can|i am|main|mein)\b", quote, re.IGNORECASE
    ):
        point.owner = point.speaker
        point.owner_source = "speaker"
    elif draft.owner in roster and re.search(
        r"(?<!\w)" + re.escape(draft.owner) + r"(?!\w)", quote, re.IGNORECASE
    ):
        point.owner = draft.owner
        point.owner_source = "named_in_quote"
    elif draft.owner not in roster:
        point.flags.append("owner_not_in_roster")


def deadline(point: Point, draft: Draft, day: date | None, optimized: bool) -> None:
    matches = EXPRESSION.findall(point.original_quote)
    if len(matches) > 1:
        point.flags.append("ambiguous_date")
        return
    if not matches:
        return
    raw = matches[0]
    if raw.lower() == "kal":
        point.flags.append("ambiguous_date")
        point.due_date_raw = raw
        return
    if raw != draft.due_date_raw:
        return
    point.due_date_raw = raw
    if raw[0].isdigit():
        try:
            point.due_date = date.fromisoformat(raw)
            point.due_date_source = "explicit"
        except ValueError:
            point.flags.append("invalid_date")
    elif optimized and day:
        point.due_date = resolve_date(raw, day)
        if point.due_date:
            point.due_date_source = "resolved"


def materialize(
    draft: Draft,
    source: dict,
    roster: set[str],
    meeting_id: str,
    run_id: str,
    version: str,
    day: date | None,
) -> Point:
    quote = source["quote"]
    speaker = source["speaker"]
    normalized = " ".join(quote.casefold().split())
    key = f"{meeting_id}\0{speaker}\0{normalized}"
    point = Point(
        point_id=hashlib.sha256(key.encode()).hexdigest(),
        speaker=speaker,
        type=draft.type,
        original_quote=quote,
        rewrite=draft.rewrite,
        confidence=draft.confidence,
        version=version,
        run_id=run_id,
    )
    if point.type == "action":
        ownership(point, draft, roster)
        deadline(point, draft, day, version == "v2_optimised")
        if not point.owner:
            point.missing.append("owner")
        if not point.due_date:
            point.missing.append("due_date")
    verify(point, roster)
    cap(point)
    return point
