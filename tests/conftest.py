"""Keep automated call logs out of the operator's database."""

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def local_call_logs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "sqlite:///" + str(tmp_path / "calls.db"))
