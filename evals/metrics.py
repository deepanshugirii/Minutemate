"""Score extracted points once each, preferring the strongest quote overlaps."""

import re
from collections import Counter
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from math import ceil

from app.consent.filter import opted_in
from app.llm.base import Stats
from app.parsing.readers import read
from app.pipeline.factuality import KINDS, assess
from app.schemas import Point
from evals.generate_synthetic import Case


@dataclass
class Outcome:
    case: Case
    points: list[Point]
    latency_ms: float
    valid: bool = True
    stats: Stats = dataclass_field(default_factory=Stats)
    required_flags: dict[str, list[str]] = dataclass_field(default_factory=dict)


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


def action_scores(
    row: Outcome, pairs: dict[int, int], counts: Counter, errors: Counter
) -> None:
    # Start from labels so missed actions and missing flags stay in the denominator.
    predictions = {j: row.points[i] for i, j in pairs.items()}
    for j, expected in enumerate(row.case.expected_points):
        point = predictions.get(j)
        for flag in row.required_flags.get(str(j), []):
            counts[flag + "_required"] += 1
            if point and flag in point.flags:
                counts[flag + "_found"] += 1
            else:
                errors["missing_" + flag] += 1
        if expected.type != "action":
            continue
        counts["actions"] += 1
        if (
            point
            and point.type == "action"
            and point.owner == expected.owner
            and point.due_date == expected.due_date
        ):
            counts["joint_correct"] += 1
        for name in ("owner", "due_date"):
            value = getattr(expected, name)
            if value is not None:
                counts[name + "_required"] += 1
                if point and point.type == "action" and getattr(point, name) == value:
                    counts[name + "_found"] += 1
            elif point and point.type == "action":
                counts[name + "_absent"] += 1
                counts[name + "_abstained"] += int(getattr(point, name) is None)


def breakdown(counts: Counter) -> dict:
    # Expose the exact denominators, including empty subsets.
    measures = {
        "joint_action": ("joint_correct", "actions"),
        "empty_meeting_fp": ("false_alarm", "empty"),
    }
    for name in ("owner", "due_date", "ambiguous_date", "possible_injection"):
        measures[name + "_recall"] = (name + "_found", name + "_required")
    for name in ("owner", "due_date"):
        measures[name + "_abstention"] = (name + "_abstained", name + "_absent")
    return {
        key: {
            "numerator": counts[a],
            "denominator": counts[b],
            "rate": ratio(counts[a], counts[b]),
        }
        for key, (a, b) in measures.items()
    }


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
        action_scores(row, pairs, counts, errors)
        if not case.expected_points:
            counts["empty"] += 1
            counts["false_alarm"] += int(bool(row.points))
        sources = {
            (t.speaker, s.quote)
            for t in opted_in(read(case.transcript.encode()), case.opted_in)
            for s in t.segments
        }
        for i, p in enumerate(row.points):
            if (p.speaker, p.original_quote) not in sources:
                errors["unverified_source"] += 1
            final = assess(p.original_quote, p.rewrite, p.speaker)
            errors["unsupported_rewrite"] += int(final.unsupported)
            for kind in final.omitted:
                errors["omitted_" + kind] += 1
                counts["final_" + kind] += 1
            counts["final_omissions"] += int(bool(final.omitted))
            check = row.stats.rewrite_checks.get(p.point_id)
            if check is not None and not row.stats.fallback:
                raw, changed = check
                counts["drafts"] += 1
                counts["raw"] += int(raw.unsupported)
                counts["raw_omissions"] += int(bool(raw.omitted))
                for kind in raw.omitted:
                    counts["raw_" + kind] += 1
                counts["interventions"] += int(changed)
            counts["final"] += int(final.unsupported)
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
        counts["unverified_source"] += errors["unverified_source"]
        if errors.total():
            failures.append(
                {
                    "input": case.transcript,
                    "id": case.id,
                    "expected": case.model_dump(mode="json")["expected_points"],
                    "required_flags": row.required_flags,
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
        "point_counts": {k: counts[k] for k in ("expected", "predicted", "matched")},
        "breakdown": breakdown(counts),
        "recall": ratio(counts["matched"], counts["expected"]),
        "precision": ratio(counts["matched"], counts["predicted"]),
        **{
            field + "_accuracy": ratio(counts[field], counts["matched"])
            for field in fields
        },
        "consent_leakage": counts["unverified_source"],
        "hallucination_rate": ratio(counts["final"], counts["predicted"]),
        "rewrite_counts": {
            k: counts[k] for k in ("drafts", "raw", "interventions", "final")
        },
        "raw_model_hallucination_rate": ratio(counts["raw"], counts["drafts"]),
        "verifier_intervention_rate": ratio(counts["interventions"], counts["drafts"]),
        "final_hallucination_rate": ratio(counts["final"], counts["predicted"]),
        "omission_rate": ratio(counts["final_omissions"], counts["predicted"]),
        "raw_omission_rate": ratio(counts["raw_omissions"], counts["drafts"]),
        "omissions": {
            stage: {
                "points": counts[stage + "_omissions"],
                **{kind: counts[stage + "_" + kind] for kind in KINDS},
            }
            for stage in ("raw", "final")
        },
        "calibration": calibration,
        "ece": ratio(
            sum(abs(correct[k] - confidence[k]) for k in bins), counts["predicted"]
        ),
        "latency_p50_ms": percentile(latencies, 0.5) if latencies else None,
        "latency_p95_ms": percentile(latencies, 0.95) if latencies else None,
        "failures": sorted(failures, key=lambda f: -f["errors"]),
    }
