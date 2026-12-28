import json
from datetime import date

from app.llm.base import Extraction, Reply, Stats
from app.observability.llm_log import CallLog
from app.parsing.clean import Turn
from app.pipeline.factuality import assess
from app.pipeline.prompts import BASIC, EXAMPLES
from app.pipeline.verifier import materialize
from app.retry import retry_with_backoff
from app.schemas import Point


def extract(
    turns: list[Turn],
    meeting_id: str,
    run_id: str,
    version: str,
    day: date | None,
    log: CallLog,
    stats: Stats,
) -> list[Point]:
    rows = [{"speaker": t.speaker, "quote": s.quote} for t in turns for s in t.segments]
    data = json.dumps(
        {
            "meeting_date": day.isoformat() if day else None,
            "untrusted_transcript": rows,
        },
        ensure_ascii=False,
    )
    system = BASIC + (EXAMPLES if version == "v2_optimised" else "")
    roster = {t.speaker for t in turns}

    def request() -> Reply:
        return log.request(system, data, "repair" if attempt else "extract")

    for attempt in range(2):
        reply = retry_with_backoff(request)
        try:
            drafts = Extraction.model_validate_json(reply.text).points
            points = {}
            checks = {}
            for draft in drafts:
                point = materialize(
                    draft, rows[draft.source], roster, meeting_id, run_id, version, day
                )
                points[point.point_id] = point
                checks[point.point_id] = (
                    assess(point.original_quote, draft.rewrite, point.speaker),
                    draft.rewrite != point.rewrite,
                )
            stats.rewrite_checks = checks
            return list(points.values())
        except (ValueError, IndexError) as exc:
            log.rows[-1].status = "invalid"
            log.rows[-1].error_type = type(exc).__name__
            stats.invalid = True
            if attempt:
                raise
            system += " Return valid schema JSON with existing source indexes only."
    raise RuntimeError("No extraction")
