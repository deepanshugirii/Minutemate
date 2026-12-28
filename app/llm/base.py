from dataclasses import dataclass, field
from typing import Protocol

from pydantic import Field

from app.schemas import Kind, Record


class Draft(Record):
    source: int = Field(ge=0, strict=True)
    type: Kind
    rewrite: str = Field(min_length=1)
    owner: str | None
    due_date_raw: str | None
    confidence: float = Field(ge=0, le=1)


class Extraction(Record):
    points: list[Draft]


@dataclass
class Reply:
    text: str
    tokens: int | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None


class LLMClient(Protocol):
    def complete(self, system: str, data: str) -> Reply: ...


@dataclass
class Stats:
    fallback: bool = False
    invalid: bool = False
    tokens: int | None = 0
    calls: int = 0
    cost: float | None = None
    # Store indicators only, never raw drafts. Keys follow final point deduplication.
    rewrite_checks: dict[str, tuple[bool, bool]] = field(default_factory=dict)
