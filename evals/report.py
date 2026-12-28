"""Only publish the latest reportable synthetic test result per version."""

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
        values = ["n/a" if row[k] is None else str(row[k]) for k in fields]
        lines.append("| " + " | ".join([str(name), *values]) + " |")
    return [*lines, ""]


def render(paths: list[Path]) -> str:
    latest = {}
    for path in sorted(paths):
        result = json.loads(path.read_text())
        if (
            result["reportable"]
            and result["synthetic"]
            and result["config"]["provider"] != "mock"
        ):
            latest[result["version"]] = result
    lines = [
        "# MinuteMate evaluation",
        "",
        "Synthetic meetings only. See README for scoring conventions. Missing denominators and unavailable costs appear as n/a.",
        "",
    ]
    metrics = {name: r["metrics"] for name, r in latest.items()}
    lines += table("Version", ["meetings", *FIELDS], metrics)
    lines += table("Version", EXTRA, metrics)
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
        lines += ["### Calibration", ""]
        lines += table(
            "Bin lower bound",
            ["count", "confidence", "accuracy"],
            {b["lower"]: b for b in m["calibration"]},
        )
        lines += [
            "### Worst failures",
            "",
            "Sorted by field errors, missed points and extras. Causes are observed mismatches.",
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
