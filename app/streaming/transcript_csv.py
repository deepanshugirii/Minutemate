"""Use exactly the same CSV encoding for the session budget and the parser."""

import csv
import io
from collections.abc import Iterator
from itertools import chain

from app.config import MAX_UPLOAD_BYTES


def csv_lines(rows: list[tuple[str, str]]) -> Iterator[str]:
    line = io.StringIO(newline="")
    writer = csv.writer(line)
    for row in chain([("speaker", "text")], rows):
        writer.writerow(row)
        yield line.getvalue()
        line.seek(0)
        line.truncate()


def fits_upload(rows: list[tuple[str, str]]) -> bool:
    remaining = MAX_UPLOAD_BYTES
    for line in csv_lines(rows):
        remaining -= len(line.encode("utf-8"))
        if remaining < 0:
            return False
    return True
