"""Run the offline baseline. Private evaluations never enter the public report."""

import argparse
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter_ns

from pydantic import TypeAdapter, ValidationError

from app.pipeline.runner import VERSIONS, run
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


def evaluate(case: Case, version: str, stamp: str) -> Outcome:
    start = perf_counter_ns()
    points = run(version, case.id, stamp, case.transcript, case.opted_in)
    latency = (perf_counter_ns() - start) / 1e6
    # Validate the serialized output, not just the in-memory objects.
    try:
        validated = POINTS.validate_json(POINTS.dump_json(points))
    except ValidationError:
        return Outcome(case, [], latency, valid=False)
    return Outcome(case, validated, latency)


def summary(rows: list[Outcome]) -> dict:
    result = score(rows)
    # The only implementation here is deterministic, with no provider calls.
    result.update(
        json_validity_rate=sum(r.valid for r in rows) / len(rows),
        fallback_rate=sum(any(p.version != "v0_rules" for p in r.points) for r in rows)
        / len(rows),
        tokens_per_meeting=0,
        cost_per_meeting=None,
        cache_hit_rate=None,
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", choices=VERSIONS, default="v0_rules")
    parser.add_argument("--split", choices=["dev", "test", "challenge"], default="test")
    parser.add_argument("--provider", choices=["none", "mock"], default="none")
    parser.add_argument("--include-real", action="store_true")
    args = parser.parse_args()
    stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H-%M-%S-%fZ")
    rows = [
        evaluate(c, args.version, stamp)
        for c in load_cases(args.split, args.include_real)
    ]
    flag_path = Path("evals/cases/flags.json")
    flags = json.loads(flag_path.read_text())
    for row in rows:
        if row.case.synthetic:
            row.required_flags = flags.get(row.case.id, {})
    metrics = summary(rows)
    if metrics["consent_leakage"]:
        raise SystemExit("Unverified source or consent leakage. No result published.")
    categories = {}
    for name in sorted({r.case.category for r in rows}):
        category = score([r for r in rows if r.case.category == name])
        category.pop("failures")
        categories[name] = category
    result = {
        "timestamp": stamp,
        "version": args.version,
        "config": vars(args),
        "models": [],
        "dataset_sha256": hashlib.sha256(
            Path(f"evals/cases/{args.split}.jsonl").read_bytes()
        ).hexdigest(),
        "flags_sha256": hashlib.sha256(flag_path.read_bytes()).hexdigest(),
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "synthetic": not args.include_real,
        "reportable": args.provider != "mock"
        and args.split in ("test", "challenge")
        and not args.include_real,
        "metrics": metrics,
        "categories": categories,
        "meetings": [
            {"id": r.case.id, "latency_ms": r.latency_ms, "tokens": 0, "cost": None}
            for r in rows
        ],
    }
    directory = Path("private-results" if args.include_real else "evals/results")
    directory.mkdir(exist_ok=True)
    path = directory / f"{stamp}_{args.split}_{args.version}.json"
    path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print(path)


if __name__ == "__main__":
    main()
