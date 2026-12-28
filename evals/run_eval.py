"""Run the offline baseline. Private evaluations never enter the public report."""

import argparse
import hashlib
import json
import os
import subprocess
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter_ns

from pydantic import TypeAdapter, ValidationError

from app.llm.base import LLMClient, Stats
from app.pipeline.runner import PROVIDERS, VERSIONS, run
from app.schemas import Point
from evals.generate_synthetic import Case
from evals.metrics import Outcome, score

POINTS = TypeAdapter(list[Point])


def load_cases(split: str, include_real: bool) -> list[Case]:
    files = [Path(f"evals/cases/{split}.jsonl")]
    if include_real:
        private = sorted(Path("data/real").glob("*.jsonl"))
        if not private:
            raise SystemExit("No private JSONL cases found")
        files.extend(private)
    cases = []
    for path in files:
        for index, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
            try:
                case = Case.model_validate_json(line)
            except ValueError:
                raise SystemExit(f"Invalid case at line {index}") from None
            if not case.synthetic and not include_real:
                raise SystemExit("Private data in public set")
            cases.append(case)
    return cases


def evaluate(
    case: Case, version: str, stamp: str, client: LLMClient | None = None
) -> Outcome:
    stats = Stats()
    start = perf_counter_ns()
    points = run(
        version,
        case.id,
        stamp,
        case.transcript,
        case.opted_in,
        meeting_date=case.meeting_date,
        stats=stats,
        client=client,
    )
    latency = (perf_counter_ns() - start) / 1e6
    # Validate the serialized output, not just the in-memory objects.
    try:
        validated = POINTS.validate_json(POINTS.dump_json(points))
    except ValidationError:
        return Outcome(case, [], latency, valid=False, stats=stats)
    return Outcome(
        case,
        validated,
        latency,
        valid=not stats.invalid and not stats.fallback,
        stats=stats,
    )


def source(row: Outcome, version: str, provider: str) -> str:
    if version == "v0_rules":
        return "rules"
    if row.stats.fallback:
        return "fallback"
    if not row.stats.calls:
        return "skipped"
    return "mock" if provider == "mock" else "model"


def categories(rows: list[Outcome]) -> dict:
    result = {}
    for name in sorted({r.case.category for r in rows}):
        metrics = score([r for r in rows if r.case.category == name])
        metrics.pop("failures")
        result[name] = metrics
    return result


def accounting(rows: list[Outcome]) -> dict:
    stats = [row.stats for row in rows]
    calls = sum(s.calls for s in stats)
    failed = sum(s.failed_attempts for s in stats)
    metered = sum(s.metered_calls for s in stats)
    priced = sum(s.priced_calls for s in stats)
    known_tokens = sum(s.known_tokens for s in stats) if metered else None
    known_cost = sum(s.known_cost for s in stats) if priced else None
    tokens_complete = bool(calls and not failed and metered == calls)
    cost_complete = bool(calls and not failed and priced == calls)
    return {
        "attempts": calls,
        "failed_attempts": failed,
        "http_status_codes": dict(sum((s.http_codes for s in stats), Counter())),
        "timeouts": dict(sum((s.timeouts for s in stats), Counter())),
        "metered_calls": metered,
        "priced_calls": priced,
        "known_tokens": known_tokens,
        "known_cost": known_cost,
        "tokens_complete": tokens_complete,
        "cost_complete": cost_complete,
        "total_tokens": known_tokens if tokens_complete else None,
        "total_cost": known_cost if cost_complete else None,
    }


def summary(
    rows: list[Outcome], version: str = "v1_prompt", provider: str = "mock"
) -> dict:
    # Quality is conditional on answer source. Spending and safety cover all attempts.
    primary = (
        "rules"
        if version == "v0_rules"
        else ("mock" if provider == "mock" else "model")
    )
    groups = {key: [] for key in (primary, "fallback", "skipped")}
    for row in rows:
        groups[source(row, version, provider)].append(row)
    result = score(groups[primary])
    result["source"] = primary
    result["total_meetings"] = len(rows)
    result["source_counts"] = {key: len(group) for key, group in groups.items()}
    result["fallback_metrics"] = score(groups["fallback"])
    result["fallback_categories"] = categories(groups["fallback"])
    result["consent_leakage"] += (
        result["fallback_metrics"]["consent_leakage"]
        + score(groups["skipped"])["consent_leakage"]
    )
    usage = accounting(rows)
    result.update(
        usage=usage,
        json_validity_rate=sum(r.valid for r in rows) / len(rows),
        fallback_rate=sum(r.stats.fallback for r in rows) / len(rows),
        tokens_per_meeting=usage["total_tokens"] / len(rows)
        if usage["tokens_complete"]
        else None,
        cost_per_meeting=usage["total_cost"] / len(rows)
        if usage["cost_complete"]
        else None,
        cache_hit_rate=None,
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", choices=VERSIONS, default="v0_rules")
    parser.add_argument(
        "--split", choices=["dev", "test", "challenge"], default="challenge"
    )
    parser.add_argument("--provider", choices=["none", *PROVIDERS])
    parser.add_argument("--include-real", action="store_true")
    args = parser.parse_args()
    if args.provider is None:
        args.provider = (
            "none" if args.version == "v0_rules" else os.getenv("LLM_PROVIDER", "mock")
        )
    if args.version == "v0_rules" and args.provider not in ("none", "mock"):
        parser.error("Rules do not use a model")
    if args.version != "v0_rules" and args.provider not in PROVIDERS:
        parser.error("Select mock, gemini, anthropic or openai")
    models = []
    if args.provider in ("openai", "anthropic", "gemini"):
        if args.include_real:
            parser.error("Private evaluations are local only")
        if not os.getenv("LLM_MODEL_FAST") or not os.getenv(
            args.provider.upper() + "_API_KEY"
        ):
            parser.error("Missing LLM_MODEL_FAST or provider key")
        models = [os.environ["LLM_MODEL_FAST"]]
    if args.provider == "gemini":
        args.gemini_tier = os.getenv("GEMINI_TIER", "unknown")
        if args.gemini_tier not in ("free", "paid", "unknown"):
            parser.error("GEMINI_TIER must be free, paid or unknown")
        limit = os.getenv("GEMINI_RPM", "0")
        if not limit.isdecimal():
            parser.error("GEMINI_RPM must be a non-negative integer")
        args.gemini_rpm = int(limit)
        args.read_timeout_seconds = float(os.getenv("GEMINI_READ_TIMEOUT", "90"))
    client = PROVIDERS[args.provider]() if args.provider != "none" else None
    stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H-%M-%S-%fZ")
    rows = [
        evaluate(c, args.version, stamp, client)
        for c in load_cases(args.split, args.include_real)
    ]
    flag_path = Path("evals/cases/flags.json")
    flags = {} if args.split == "dev" else json.loads(flag_path.read_text())
    for row in rows:
        if row.case.synthetic:
            row.required_flags = flags.get(row.case.id, {})
    metrics = summary(rows, args.version, args.provider)
    if metrics["consent_leakage"]:
        raise SystemExit("Unverified source or consent leakage. No result published.")
    primary_rows = [
        r for r in rows if source(r, args.version, args.provider) == metrics["source"]
    ]
    result = {
        "timestamp": stamp,
        "rewrite_metric_version": "speaker-aware-v2",
        "version": args.version,
        "config": vars(args),
        "models": models,
        "dataset_sha256": hashlib.sha256(
            Path(f"evals/cases/{args.split}.jsonl").read_bytes()
        ).hexdigest(),
        "flags_sha256": None
        if args.split == "dev"
        else hashlib.sha256(flag_path.read_bytes()).hexdigest(),
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "synthetic": not args.include_real,
        "reportable": args.provider != "mock"
        and args.split in ("test", "challenge")
        and not args.include_real
        and (not models or any(r.stats.calls and not r.stats.fallback for r in rows)),
        "metrics": metrics,
        "categories": categories(primary_rows),
        "meetings": [
            {
                "id": r.case.id,
                "source": source(r, args.version, args.provider),
                "latency_ms": r.latency_ms,
                "tokens": r.stats.tokens,
                "cost": r.stats.cost,
                "calls": r.stats.calls,
                "usage": accounting([r]),
                "fallback": r.stats.fallback,
                "valid": r.valid,
            }
            for r in rows
        ],
    }
    directory = Path("private-results" if args.include_real else "evals/results")
    directory.mkdir(exist_ok=True)
    path = directory / f"{stamp}_{args.split}_{args.version}.json"
    path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    for group in (metrics, metrics["fallback_metrics"]):
        name = group.get("source", "fallback")
        print(
            name,
            json.dumps(
                {
                    key: group[key]
                    for key in (
                        "meetings",
                        "recall",
                        "precision",
                        "raw_model_hallucination_rate",
                        "verifier_intervention_rate",
                        "final_hallucination_rate",
                        "raw_omission_rate",
                        "omission_rate",
                    )
                }
            ),
        )
    print("usage", json.dumps(metrics["usage"]))
    print(path)


if __name__ == "__main__":
    main()
