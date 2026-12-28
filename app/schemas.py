from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Kind = Literal["decision", "action", "question"]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Meeting(Record):
    meeting_id: str
    title: str
    meeting_date: date
    host_id: str
    opted_in_speakers: list[str]
    source_filename: str
    uploaded_at: datetime
    all_reviewed_at: datetime | None = None


class Point(Record):
    point_id: str
    speaker: str
    type: Kind
    original_quote: str
    rewrite: str
    owner: str | None = None
    owner_source: Literal["speaker", "named_in_quote", "roster_alias"] | None = None
    due_date_raw: str | None = None
    due_date: date | None = None
    due_date_source: Literal["explicit", "resolved"] | None = None
    missing: list[Literal["owner", "due_date"]] = []
    confidence: float = Field(ge=0, le=1)
    flags: list[str] = []
    status: Literal[
        "extracted", "needs_review", "approved", "edited", "rejected", "written"
    ] = "extracted"
    version: str
    run_id: str
