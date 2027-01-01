"""Run one worker per destination with python -m app.integrations.outbox."""

import time
from collections.abc import Callable
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db import database
from app.integrations.sheets import Sheet, connect, upsert, values
from app.models import DemoWorkspace, MeetingRow, Outbox, PointRow
from app.retry import retry_with_backoff
from app.review import approved, now


def drain(
    factory: sessionmaker[Session],
    destination: Callable[[], Sheet] = connect,
    *,
    meeting_id: str | None = None,
) -> int:
    # The caller must commit request_write before a separate session can deliver.
    with factory.begin() as db:
        if destination is connect and db.get(DemoWorkspace, 1):
            raise RuntimeError("Simulation databases cannot use real Sheets")
        query = (
            select(Outbox, PointRow, MeetingRow)
            .join(PointRow, Outbox.point_id == PointRow.id)
            .join(MeetingRow, PointRow.meeting_id == MeetingRow.id)
            .where(Outbox.due <= now())
            .order_by(Outbox.due)
            .limit(100)
        )
        if meeting_id is not None:
            query = query.where(MeetingRow.id == meeting_id)
        batch = db.execute(query).all()
        if not batch:
            return 0
        try:
            if not all(approved(p) and p.approved_by == m.host for _, p, m in batch):
                raise PermissionError("Invalid outbox state")
            rows = [values(m, p) for _, p, m in batch]
            retry_with_backoff(lambda: upsert(destination(), rows))
        except Exception as error:  # noqa: BLE001 - retain jobs on any client failure
            # Store a safe reason, never credentials or a provider response body.
            for job, _, _ in batch:
                job.attempts += 1
                job.last_error = type(error).__name__
                job.due = now() + timedelta(
                    seconds=min(3600, 2 ** min(job.attempts, 12))
                )
            return 0
        for job, point, _ in batch:
            point.status = "written"
            db.delete(job)
        return len(batch)


if __name__ == "__main__":
    sessions = database()
    while True:
        drain(sessions)
        time.sleep(5)
