"""Conservative lexical checks. Unsupported wording is a review signal, not proof."""

import re
from collections import Counter
from dataclasses import dataclass

from app.parsing.clean import clean_text
from app.tools.resolve_date import EXPRESSION

NEGATION = re.compile(
    r"\b(?:no|never|not|nahi|nahin|mat|na)\b|n['’]t\b|(?<![\w\u0900-\u097f])(?:नहीं|नही|मत|न|ना)(?![\w\u0900-\u097f])",
    re.IGNORECASE,
)
DATES = re.compile(
    r"\b(?:day after tomorrow|tonight|yesterday|next month|next year|this week|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?) \d{1,2}(?:,? \d{4})?|\d{1,2}/\d{1,2}/\d{2,4})\b|"
    + EXPRESSION.pattern,
    re.IGNORECASE,
)
NUMBERS = re.compile(
    r"\b(?:\d+(?:[.,]\d+)*|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million)\b%?",
    re.IGNORECASE,
)
CONDITIONS = re.compile(
    r"\b(?:only if|if|unless|until|provided that|provided|as long as|once|subject to|when|agar|jab tak)\b[^,;.!?]*",
    re.IGNORECASE,
)
KINDS = ("dates", "negation", "conditions", "numbers")


@dataclass(frozen=True)
class Assessment:
    unsupported: bool
    omitted: tuple[str, ...]


def negation_changed(quote: str, rewrite: str) -> bool:
    return len(NEGATION.findall(quote)) != len(NEGATION.findall(rewrite))


def facts(text: str) -> dict[str, Counter]:
    text = clean_text(text).casefold()
    return {
        "dates": Counter(DATES.findall(text)),
        "negation": Counter({"negative": len(NEGATION.findall(text))}),
        "conditions": Counter(c.strip() for c in CONDITIONS.findall(text)),
        "numbers": Counter(NUMBERS.findall(DATES.sub(" ", text))),
    }


def canonical(text: str) -> str:
    # Only normalize narrow equivalences. Broad synonym lists can hide changes.
    text = re.sub(r"\bi['’]ll\b", "i will", clean_text(text).casefold())
    text = re.sub(r"\bis in possession of\b", "has", text)
    text = re.sub(r"\bmost recent\b", "latest", text)
    text = re.sub(r"\butilize\b", "use", text)
    text = re.sub(r"\bwill proofread\b", "will proof", text)
    return text


def terms(text: str) -> Counter:
    return Counter(re.findall(r"[\w\u0900-\u097f]+", text))


def assess(quote: str, rewrite: str, speaker: str) -> Assessment:
    original = canonical(quote)
    revised = canonical(rewrite)
    # A speaker may replace "I" in subject position, even after a condition.
    if speaker and re.search(r"\bi\b", original):
        named = re.sub(r"\bi\b", lambda _: speaker.casefold(), original)
        if re.search(r"(?<!\w)" + re.escape(speaker.casefold()) + r"(?!\w)", revised):
            original = named
    before, after = facts(original), facts(revised)
    omitted = tuple(k for k in KINDS if before[k] - after[k])
    extra = terms(revised) - terms(original)
    # Changing the subject can reuse a name that was already in the quote.
    subject = r"^([\w .'-]+?)\s+(?:will|must|shall|can)\b"
    left = re.match(subject, original)
    right = re.match(subject, revised)
    changed_subject = bool(left and right and left[1] != right[1])
    # Same vocabulary in a different order can reverse roles or negation scope.
    reordered = terms(original) == terms(revised) and re.findall(
        r"\w+", original
    ) != re.findall(r"\w+", revised)
    # Preserve order of quantities and dates, even when the same values are swapped.
    swapped = False
    for pattern in (DATES, NUMBERS):
        src = pattern.findall(quote.casefold())
        dst = pattern.findall(rewrite.casefold())
        if src != dst and Counter(src) == Counter(dst):
            swapped = True
    unsupported = (
        bool(extra)
        or changed_subject
        or reordered
        or swapped
        or negation_changed(quote, rewrite)
        or any(after[k] - before[k] for k in KINDS)
    )
    return Assessment(unsupported, omitted)
