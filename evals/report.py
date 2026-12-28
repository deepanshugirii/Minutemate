"""Only publish the latest reportable synthetic result per version and split."""

import json
from pathlib import Path

FIELDS = [
    "recall",
    "precision",
    "type_accuracy",
    "owner_accuracy",
    "due_date_accuracy",
    "hallucination_rate",
    "consent_leakage",
]
EXTRA = [
    "json_validity_rate",
    "fallback_rate",
    "latency_p50_ms",
    "latency_p95_ms",
    "tokens_per_meeting",
    "cost_per_meeting",
    "cache_hit_rate",
    "ece",
]


def table(label: str, fields: list[str], rows: dict) -> list[str]:
    lines = [
        "| " + " | ".join([label, *fields]) + " |",
        "|---" * (len(fields) + 1) + "|",
    ]
    for name, row in rows.items():
        values = ["n/a" if row.get(k) is None else str(row[k]) for k in fields]
        lines.append("| " + " | ".join([str(name), *values]) + " |")
    return [*lines, ""]


def formatted(metrics: dict) -> dict:
    cells = {}
    for name, data in metrics["breakdown"].items():
        rate = data["rate"]
        cells[name] = (
            None
            if rate is None
            else f"{data['numerator']}/{data['denominator']} ({rate:.2%})"
        )
    return cells


def rewrite_tables(metrics: dict) -> list[str]:
    current = {key: m for key, m in metrics.items() if "fallback_metrics" in m}
    if not current:
        return []
    columns = [
        "source",
        "total_meetings",
        "meetings",
        "raw_model_hallucination_rate",
        "verifier_intervention_rate",
        "final_hallucination_rate",
        "raw_omission_rate",
        "omission_rate",
    ]
    lines = [
        "## Rewrite checks",
        "",
        "Primary quality scores exclude fallback and skipped meetings. Rates are lexical proxies. Only model drafts can receive a raw score. See BENCHMARK.md for denominators.",
        "",
    ]
    lines += table("Version / split", columns, current)
    lines += ["### Rules fallback only", ""]
    lines += table(
        "Version / split",
        ["meetings", "recall", "precision", "final_hallucination_rate"],
        {k: m["fallback_metrics"] for k, m in current.items()},
    )
    return lines


def render(paths: list[Path]) -> str:
    latest = {}
    for path in sorted(paths):
        result = json.loads(path.read_text())
        if (
            result["reportable"]
            and result["synthetic"]
            and result["config"]["provider"] != "mock"
        ):
            split = result["config"]["split"]
            if split in ("test", "challenge"):
                latest[f"{result['version']} / {split}"] = result
    latest = dict(
        sorted(
            latest.items(),
            key=lambda pair: (pair[1]["config"]["split"] != "challenge", pair[0]),
        )
    )
    lines = [
        "# MinuteMate evaluation",
        "",
        "**Primary baseline — v0_rules on challenge.** Compare versions on this split first. The templated test set shares patterns with dev and is for regression checks. Mock runs are excluded.",
        "",
        "Synthetic meetings only. See README for scoring conventions. Missing denominators and unavailable costs appear as n/a.",
        "",
    ]
    metrics = {name: r["metrics"] for name, r in latest.items()}
    lines += table("Version / split", ["meetings", *FIELDS], metrics)
    lines += rewrite_tables(metrics)
    lines += [
        "## Action and guardrail checks",
        "",
        "Each cell shows successes / eligible cases and the rate. Empty meeting FP counts meetings with spurious points, where lower is better. Missed actions count against populated-field recall and joint correctness. See [scoring notes](BENCHMARK.md).",
        "",
    ]
    details = {name: formatted(m) for name, m in metrics.items() if "breakdown" in m}
    if details:
        lines += table("Version / split", list(next(iter(details.values()))), details)
    lines += ["## Runtime and calibration", ""]
    lines += table("Version / split", EXTRA, metrics)
    for name, r in latest.items():
        m = r["metrics"]
        lines += [
            f"## {name}",
            "",
            f"Run {r['timestamp']} at commit `{r['git_commit']}`",
            "",
            "### Categories",
            "",
        ]
        lines += table("Category", FIELDS, r["categories"])
        if "breakdown" in m:
            lines += table(
                "Category",
                ["joint_action", "owner_recall", "due_date_recall", "empty_meeting_fp"],
                {k: formatted(v) for k, v in r["categories"].items()},
            )
        lines += ["### Calibration", ""]
        lines += table(
            "Bin lower bound",
            ["count", "confidence", "accuracy"],
            {b["lower"]: b for b in m["calibration"]},
        )
        lines += [
            "### Worst failures",
            "",
            "Sorted by total observed errors including missed flags. Causes are observed mismatches.",
            "",
        ]
        for failure in m["failures"][:10]:
            lines += [
                f"#### {failure['id']}",
                "",
                failure["cause"],
                "",
                "```json",
                json.dumps(failure, indent=2, ensure_ascii=False),
                "```",
                "",
            ]
    return "\n".join(lines)


if __name__ == "__main__":
    Path("docs/EVAL_REPORT.md").write_text(
        render(list(Path("evals/results").glob("*.json"))), encoding="utf8"
    )
