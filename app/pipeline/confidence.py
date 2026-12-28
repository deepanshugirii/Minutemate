import os

from app.schemas import Point


def cap(point: Point) -> None:
    if point.flags or point.missing:
        point.confidence = min(point.confidence, 0.5)
    if (
        point.confidence < float(os.getenv("CONFIDENCE_FLAG_THRESHOLD", "0.7"))
        or point.flags
        or point.missing
    ) and "low_confidence" not in point.flags:
        point.flags.append("low_confidence")
