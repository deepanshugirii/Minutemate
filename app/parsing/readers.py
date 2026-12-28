import csv
import io
import re
from pathlib import Path

from app.config import MAX_UPLOAD_BYTES
from app.parsing.clean import Turn, merge

TIME = r"\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?"
NAME = r"[^\W\d_][\w .'’-]{0,70}"
HEADER = re.compile(rf"({NAME})\s*\({TIME}\):?\s*(.*)")
PREFIX = re.compile(rf"^\[?{TIME}\]?\s*")
LINE = re.compile(rf"({NAME}):+\s*(.+)")


def safe_filename(filename: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", Path(filename.replace("\\", "/")).name)
    if Path(name).suffix.lower() not in {".txt", ".vtt", ".srt", ".csv"}:
        raise ValueError("Unsupported transcript format")
    return name


def labelled(text: str) -> list[tuple[str, str]]:
    rows = []
    pending = None
    for raw in text.splitlines():
        line = PREFIX.sub("", raw.strip())
        header = HEADER.fullmatch(line)
        voice = re.fullmatch(r"<v ([^>]+)>(.+?)(?:</v>)?", line)
        plain = LINE.fullmatch(line)
        if header and not header[2]:
            pending = header[1]
            continue
        match = header or voice or plain
        if match:
            rows.append((match[1], match[2]))
        elif pending and line and "-->" not in line and not line.isdigit():
            rows.append((pending, line))
        pending = None
    return rows


def read(
    data: bytes, filename: str = "paste.txt", aliases: dict[str, str] | None = None
) -> list[Turn]:
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("Transcript too large")
    text = data.decode("utf-8-sig")
    if safe_filename(filename).lower().endswith(".csv"):
        reader = csv.DictReader(io.StringIO(text))
        if reader.fieldnames != ["speaker", "text"]:
            raise ValueError("Expected speaker,text")
        rows = [
            (r["speaker"], r["text"]) for r in reader if r["text"] and None not in r
        ]
    else:
        rows = labelled(text)
    return merge(rows, aliases)
