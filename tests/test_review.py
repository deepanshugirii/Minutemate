from datetime import date
from pathlib import Path

import pytest
import requests
from sqlalchemy import select

from app.db import database
from app.integrations.outbox import drain
from app.integrations.sheets import HEADER
from app.llm.mock_client import MockClient
from app.models import Edit, MeetingRow, Outbox, PointRow
from app.review import ingest, now, request_write, review
from app.schemas import Meeting


class FakeSheet:
    def __init__(self) -> None:
        self.rows: list[list] = []
        self.failures = 0
        self.calls = 0

    def get_all_values(self) -> list[list]:
        return self.rows

    def batch_update(self, data: list[dict], *, raw: bool) -> None:
        assert raw
        self.calls += 1
        for update in data:
            n = int(update["range"].split(":")[0][1:])
            self.rows[n - 1 : n] = update["values"]
        if self.failures:
            self.failures -= 1
            response = requests.Response()
            response.status_code = 503
            raise requests.HTTPError("sensitive_marker", response=response)


def meeting() -> Meeting:
    return Meeting(
        meeting_id="demo",
        host_id="host",
        meeting_date=date(2028, 2, 28),
        title="Planning",
        opted_in_speakers=["Ira", "Ali"],
        source_filename="paste.txt",
        uploaded_at=now(),
    )


def test_review_flow(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr("app.retry.time.sleep", lambda _: None)
    url = "sqlite:///" + str(tmp_path / "demo.db")
    factory = database(url)
    sheet = FakeSheet()
    text = "Ira: I will prepare the pricing sheet by 2028-03-03.\nGuest: private_marker\nAli: Who has the latest pricing sheet?\nAli: We agreed to use Quartz for the pricing sheet."
    with factory.begin() as db:
        with pytest.raises(PermissionError):
            ingest(db, meeting(), text, False)
        a, b, c = ingest(db, meeting(), text, True, client=MockClient())
        with pytest.raises(PermissionError):
            request_write(db, "host", [a])
        with pytest.raises(PermissionError):
            review(db, "other", a, "approve", confirm=True)
        with pytest.raises(PermissionError):
            review(db, "host", a, "approve")
        review(db, "host", a, "approve", confirm=True)
        assert db.get(MeetingRow, "demo").all_reviewed_at is None
        review(db, "host", b, "edit", edit="=literal text", confirm=True)
        review(db, "host", c, "reject")
        assert db.get(MeetingRow, "demo").all_reviewed_at
        assert db.get(Edit, b).actor == "host"
        with pytest.raises(ValueError):
            review(db, "host", c, "approve", confirm=True)
        with pytest.raises(PermissionError):
            request_write(db, "host", [a, c])
        assert not db.get(Outbox, a)
        with pytest.raises(PermissionError):
            request_write(db, "other", [a])
        request_write(db, "host", [a, b, a])
        request_write(db, "host", [a])
    sheet.failures = 4
    assert drain(factory, lambda: sheet) == 0 and sheet.calls == 4
    factory = database(url)
    with factory.begin() as db:
        for key in (a, b):
            job = db.get(Outbox, key)
            assert job.last_error == "HTTPError" and job.attempts == 1
            job.due = now()
    assert drain(factory, lambda: sheet) == 2
    assert len(sheet.rows) == 3 and sheet.rows[0] == HEADER
    written = {r[0]: r for r in sheet.rows[1:]}
    assert written[a][6:8] == ["Ira", "2028-03-03"]
    assert written[b][5] == "=literal text"
    with factory.begin() as db:
        request_write(db, "host", [a])
        assert db.get(PointRow, a).status == "written"
        assert db.get(PointRow, c).status == "rejected"
        assert db.scalar(select(Outbox)) is None
    assert not drain(factory, lambda: sheet)
    assert "private_marker" not in caplog.text + str(sheet.rows)
    assert b"private_marker" not in (tmp_path / "demo.db").read_bytes()


def test_forged_queue() -> None:
    sessions = database("sqlite://")
    with sessions.begin() as db:
        key = ingest(
            db,
            meeting(),
            "Ira: I will prepare the pricing sheet",
            True,
            client=MockClient(),
        )[0]
        db.add(Outbox(point_id=key, due=now()))
    sheet = FakeSheet()
    assert drain(sessions, lambda: sheet) == 0
    assert sheet.calls == 0
