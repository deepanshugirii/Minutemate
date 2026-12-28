"""Keep evidence separate from the normalized text used by rules."""

import re
from dataclasses import dataclass, field


@dataclass
class Segment:
    quote: str
    text: str


@dataclass
class Turn:
    speaker: str
    segments: list[Segment] = field(default_factory=list)


def label(name: str) -> str:
    return " ".join(name.strip(" :\t").split()).title()


def clean_text(text: str) -> str:
    text = re.sub(
        r"\[(?:laughs|laughter|music|overlap|inaudible)\]", " ", text, flags=re.IGNORECASE
    )
    text = re.sub(r"\b(um|uh|matlab|basically)(?:[,\s]+\1\b)+", r"\1", text, flags=re.IGNORECASE)
    return " ".join(text.split())


def merge(
    rows: list[tuple[str, str]], aliases: dict[str, str] | None = None
) -> list[Turn]:
    # Initials are not proof of identity. Only merge aliases confirmed by the host.
    names = {label(k): label(v) for k, v in (aliases or {}).items()}
    turns: list[Turn] = []
    for name, quote in rows:
        name = names.get(label(name), label(name))
        text = clean_text(quote)
        if not name or not text:
            continue
        if not turns or turns[-1].speaker != name:
            turns.append(Turn(name))
        turns[-1].segments.append(Segment(quote, text))
    return turns
