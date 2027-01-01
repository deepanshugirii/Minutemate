"""Bridge finalised speech to the existing consent-filtered CSV reader."""

from collections.abc import Callable
from datetime import date

from sqlalchemy.orm import Session, sessionmaker

from app.llm.mock_client import MockClient
from app.models import MeetingRow
from app.observability.llm_log import log_destination
from app.review import ingest, now
from app.schemas import Meeting
from app.streaming.transcript_csv import csv_lines


def extract(
    factory: sessionmaker[Session],
    key: str,
    host: str,
    day: date,
    rows: list[tuple[str, str]],
    client: MockClient,
    *,
    title: str = "Simulated stand-up",
    on_saved: Callable[[Session], None] | None = None,
) -> None:
    text = "".join(csv_lines(rows))
    meeting = Meeting(
        meeting_id=key,
        title=title,
        meeting_date=day,
        host_id=host,
        opted_in_speakers=list(dict.fromkeys(name for name, _ in rows)),
        uploaded_at=now(),
        source_filename="simulation.csv",
    )
    with factory.begin() as db:
        if db.get(MeetingRow, key):
            raise ValueError("Meeting already processed")
        token = log_destination.set(factory)
        try:
            ingest(db, meeting, text, True, client=client)
            if on_saved:
                on_saved(db)
        finally:
            log_destination.reset(token)
