"""Score extracted points once each, preferring the strongest quote overlaps."""

import re
from collections import Counter
from dataclasses import dataclass
from math import ceil

from app.consent.filter import opted_in
from app.parsing.clean import clean_text
from app.parsing.readers import read
from app.schemas import Point
from evals.generate_synthetic import Case


@dataclass
class Outcome:
    case: Case
    points: list[Point]
    latency_ms: float
    valid: bool = True


def words(text: str) -> Counter[str]:
    return Counter(re.findall(r"\w+", text.casefold()))


def overlap(left: str, right: str) -> float:
    a, b = words(left), words(right)
    return 2 * (a & b).total() / max(1, a.total() + b.total())


def match(row: Outcome) -> dict[int, int]:
    candidates = []
    for i, p in enumerate(row.points):
        for j, e in enumerate(row.case.expected_points):
            score = overlap(p.original_quote, e.quote_span)
            if p.speaker == e.speaker and score >= 0.6:
                candidates.append((score, i, j))
    matched = {}
    for _, i, j in sorted(candidates, reverse=True):
        if i not in matched and j not in matched.values():
            matched[i] = j
    return matched


def ratio(n: float, d: int) -> float | None:
    return n / d if d else None


def percentile(values: list[float], fraction: float) -> float:
    return sorted(values)[ceil(len(values) * fraction) - 1]


def score(rows: list[Outcome]) -> dict:
    counts = Counter()
    bins = Counter()
    correct = Counter()
    confidence = Counter()
    failures = []
    fields = ("type", "owner", "due_date")
    for row in rows:
        case = row.case
        pairs = match(row)
        counts["expected"] += len(case.expected_points)
        counts["predicted"] += len(row.points)
        counts["matched"] += len(pairs)
        errors = Counter()
        errors["missed"] = len(case.expected_points) - len(pairs)
        errors["extra"] = len(row.points) - len(pairs)
        sources = {
            (t.speaker, s.quote)
            for t in opted_in(read(case.transcript.encode()), case.opted_in)
            for s in t.segments
        }
        for i, p in enumerate(row.points):
            if (p.speaker, p.original_quote) not in sources:
                errors["unverified_source"] += 1
            if words(p.rewrite) - words(clean_text(p.original_quote)):
                errors["new_terms"] += 1
            accurate = i in pairs
            if i in pairs:
                expected = case.expected_points[pairs[i]]
                for field in fields:
                    if getattr(expected, field) == getattr(p, field):
                        counts[field] += 1
                    else:
                        errors[field] += 1
                        accurate = False
            bucket = min(9, int(p.confidence * 10))
            bins[bucket] += 1
            correct[bucket] += int(accurate)
            confidence[bucket] += p.confidence
        for key in ("unverified_source", "new_terms"):
            counts[key] += errors[key]
        if errors.total():
            failures.append(
                {
                    "input": case.transcript,
                    "id": case.id,
                    "expected": case.model_dump(mode="json")["expected_points"],
                    "actual": [p.model_dump(mode="json") for p in row.points],
                    "errors": errors.total(),
                    "cause": ", ".join(f"{k} ({v})" for k, v in errors.items() if v),
                }
            )
    calibration = [
        {
            "lower": k / 10,
            "count": n,
            "accuracy": correct[k] / n,
            "confidence": confidence[k] / n,
        }
        for k, n in sorted(bins.items())
    ]
    latencies = [row.latency_ms for row in rows]
    return {
        "meetings": len(rows),
        "recall": ratio(counts["matched"], counts["expected"]),
        "precision": ratio(counts["matched"], counts["predicted"]),
        **{
            field + "_accuracy": ratio(counts[field], counts["matched"])
            for field in fields
        },
        "consent_leakage": counts["unverified_source"],
        "hallucination_rate": ratio(counts["new_terms"], counts["predicted"]),
        "calibration": calibration,
        "ece": ratio(
            sum(abs(correct[k] - confidence[k]) for k in bins), counts["predicted"]
        ),
        "latency_p50_ms": percentile(latencies, 0.5),
        "latency_p95_ms": percentile(latencies, 0.95),
        "failures": sorted(failures, key=lambda f: -f["errors"]),
    }
