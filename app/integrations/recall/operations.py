"""Offline creation only. Caller supplies a trusted actor and a stable operation ID."""

from collections.abc import Callable
from datetime import datetime
from uuid import UUID, uuid4

import httpx
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.models import Capture, DemoRun
from app.review import now

from .client import RecallClient
from .config import RecallConfig
from .errors import Failure, RecallError


def owned(db: Session, actor: str, key: str) -> Capture:
    row = db.get(Capture, key)
    if not actor or not row or row.host != actor:
        raise PermissionError
    return row


class Operations:
    def __init__(
        self,
        factory: sessionmaker,
        config: RecallConfig,
        transport: httpx.MockTransport,
        clock: Callable[[], datetime] = now,
    ):
        if type(transport) is not httpx.MockTransport:
            raise ValueError("Mock transport required")
        self.clock = clock
        self.factory = factory
        self.client = RecallClient(config, transport)

    def create(
        self, actor: str, operation: UUID, url: str, *, demo: DemoRun | None = None
    ) -> str:
        if not actor or not isinstance(operation, UUID) or not operation.int:
            raise ValueError("Invalid reservation")
        key = uuid4().hex
        try:
            with self.factory.begin() as db:
                db.add(
                    Capture(
                        id=key,
                        host=actor,
                        operation=str(operation),
                        created=self.clock(),
                        updated=self.clock(),
                    )
                )
                if demo:
                    db.flush()
                    demo.capture = key
                    db.add(demo)
        except IntegrityError:
            with self.factory() as db:
                existing = db.scalar(
                    select(Capture).where(Capture.operation == str(operation))
                )
                if not existing or existing.host != actor:
                    raise PermissionError from None
                return existing.id

        # Never hold a transaction across dispatch. A crash leaves a reservation.
        try:
            bot = self.client.create_bot(url, operation_id=operation)
        except RecallError as exc:
            with self.factory.begin() as db:
                row = owned(db, actor, key)
                row.state = "uncertain" if exc.uncertain_creation else "failed"
                row.failure = exc.reason.value
                row.updated = self.clock()
                if row.state == "failed":
                    row.finalisation = "skipped"
        except BaseException:
            # Preserve the original interruption even if storage is unavailable.
            try:
                with self.factory.begin() as db:
                    row = owned(db, actor, key)
                    row.state = "uncertain"
                    row.failure = "dispatch interrupted"
                    row.updated = self.clock()
            except SQLAlchemyError:
                pass  # Startup will reconcile the committed pending reservation.
            raise
        else:
            with self.factory.begin() as db:
                row = owned(db, actor, key)
                if row.state != "pending":
                    raise RecallError(Failure.CONFLICT, uncertain_creation=True)
                if db.scalar(select(Capture.id).where(Capture.bot == str(bot.id))):
                    row.state = "uncertain"
                    row.failure = "bot conflict"
                else:
                    row.bot = str(bot.id)
                    row.state = "joining"
                row.updated = self.clock()
        return key

    def reconcile(self, actor: str, key: str, confirmed_bot: UUID) -> None:
        """Operator must independently establish operation correspondence before GET."""
        with self.factory() as db:
            if owned(db, actor, key).state != "uncertain":
                raise RecallError(Failure.CONFLICT)
        bot = self.client.retrieve_bot(confirmed_bot)
        with self.factory.begin() as db:
            row = owned(db, actor, key)
            if row.state != "uncertain":
                raise RecallError(Failure.CONFLICT)
            # The API can confirm identity but cannot recover missed speech.
            row.bot = str(bot.id)
            row.state = "incomplete"
            row.failure = "uncertain creation"
            row.finalisation = "skipped"
            row.updated = self.clock()
