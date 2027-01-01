"""Use RAW writes so a quoted spreadsheet formula remains text."""

import json
import os
from typing import Protocol

import gspread

from app.models import MeetingRow, PointRow

HEADER = [
    "point_id",
    "meeting_date",
    "meeting_title",
    "speaker",
    "type",
    "point",
    "owner",
    "due_date",
    "original_quote",
    "confidence",
    "approved_by",
    "approved_at",
    "source",
]


class Sheet(Protocol):
    def get_all_values(self) -> list[list[str]]: ...
    def batch_update(self, data: list[dict], *, raw: bool) -> object: ...


def connect() -> Sheet:
    client = gspread.service_account_from_dict(
        json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
    )
    return client.open_by_key(os.environ["GOOGLE_SHEET_ID"]).worksheet(
        os.getenv("GOOGLE_SHEET_TAB", "Minutes")
    )


def values(meeting: MeetingRow, p: PointRow) -> list:
    meta = meeting.details
    e = p.evidence
    if not p.approved_at:
        raise PermissionError("Missing approval")
    return [
        p.id,
        meta["meeting_date"],
        meta["title"],
        e["speaker"],
        e["type"],
        p.rewrite,
        e.get("review_owner", e["owner"]) or "",
        e.get("review_due", e["due_date"]) or "",
        e["original_quote"],
        e["confidence"],
        p.approved_by,
        p.approved_at.isoformat() + "Z",
        meta["source_filename"],
    ]


def upsert(sheet: Sheet, rows: list[list]) -> None:
    # Re-read IDs on every retry, including when the previous response was lost.
    existing = sheet.get_all_values()
    if existing and existing[0] != HEADER:
        raise ValueError("Wrong Sheet header")
    positions = {row[0]: i for i, row in enumerate(existing[1:], 2) if row and row[0]}
    updates = [] if existing else [{"range": "A1:M1", "values": [HEADER]}]
    next_row = max(2, len(existing) + 1)
    for row in rows:
        if row[0] not in positions:
            positions[row[0]] = next_row
            next_row += 1
        n = positions[row[0]]
        updates.append({"range": f"A{n}:M{n}", "values": [row]})
    if updates:
        sheet.batch_update(updates, raw=True)
