import calendar
import re
from datetime import date, timedelta

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
EXPRESSION = re.compile(
    r"\b(?:\d{4}-\d\d-\d\d|kal(?: tak)?|tomorrow|today|next week|month end|(?:(?:agle|next) )?(?:"
    + "|".join(DAYS)
    + r")(?: tak)?)\b",
    re.IGNORECASE,
)


def resolve_date(expression: str, meeting_date: date) -> date | None:
    # Bare kal and unknown expressions have no safe calendar interpretation.
    term = expression.strip().casefold()
    if re.fullmatch(r"\d{4}-\d\d-\d\d", term):
        try:
            return date.fromisoformat(term)
        except ValueError:
            return None
    if term == "month end":
        return meeting_date.replace(
            day=calendar.monthrange(meeting_date.year, meeting_date.month)[1]
        )
    if term in ("kal tak", "tomorrow", "today"):
        return meeting_date + timedelta(days=int(term != "today"))
    day = term.removeprefix("agle ").removeprefix("next ").removesuffix(" tak")
    if term == "next week":
        day = "monday"
    if day in DAYS:
        return meeting_date + timedelta(
            days=(DAYS.index(day) - meeting_date.weekday()) % 7 or 7
        )
    return None
