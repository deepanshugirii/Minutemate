import json

import pytest

from app.llm.mock_client import MockClient
from app.pipeline.verifier import negation_changed
from evals.metrics import Outcome
from evals.report import rewrite_tables
from evals.run_eval import evaluate, load_cases, summary


def rewrite(quote: str, revised: str) -> Outcome:
    case = next(
        c for c in load_cases("dev", False) if c.id == "dev-negative_decision"
    ).model_copy(deep=True)
    case.transcript = "Paz: " + quote
    case.expected_points = case.expected_points[:1]
    case.expected_points[0].quote_span = quote
    draft = {
        "source": 0,
        "type": "decision",
        "rewrite": revised,
        "owner": None,
        "due_date_raw": None,
        "confidence": 0.95,
    }
    return evaluate(
        case, "v2_optimised", "r", MockClient([json.dumps({"points": [draft]})])
    )


@pytest.mark.parametrize(
    "negative,positive",
    [
        ("Bill nahi bhejna", "Bill bhejna"),
        ("Budget NAHIN badhega", "Budget badhega"),
        ("File mat bhejo", "File bhejo"),
        ("Naam na likhna", "Naam likhna"),
        ("बिल नहीं भेजना", "बिल भेजना"),
        ("फाइल मत भेजो", "फाइल भेजो"),
        ("नाम ना लिखना", "नाम लिखना"),
    ],
)
@pytest.mark.parametrize("insert", [True, False])
def test_negation(negative: str, positive: str, insert: bool) -> None:
    original, draft = (positive, negative) if insert else (negative, positive)
    row = rewrite(original, draft)
    assert row.points[0].rewrite == original
    assert {"negation_changed", "low_confidence"} <= set(row.points[0].flags)
    metrics = summary([row])
    assert metrics["raw_model_hallucination_rate"] == 1
    assert metrics["verifier_intervention_rate"] == 1
    assert metrics["final_hallucination_rate"] == 0


def test_boundaries() -> None:
    assert not negation_changed("Naina material banana", "काम करना")
    assert not negation_changed("File nahi bhejna", "File nahin bhejna")
    assert not negation_changed("File mat bhejo", "Do not send the file")


def test_independent_rates() -> None:
    rows = [
        rewrite("Renew the lease", "Renew the lease for 40 years"),
        rewrite("Renew the lease", "Renew the lease immediately"),
        rewrite("Renew the lease", "Renew the lease"),
    ]
    m = summary(rows)
    assert m["raw_model_hallucination_rate"] == 2 / 3
    assert m["verifier_intervention_rate"] == 1 / 3
    assert m["final_hallucination_rate"] == 1 / 3
    assert "Rewrite checks" in str(rewrite_tables({"dev": m}))


def test_mixed_run() -> None:
    case = load_cases("dev", False)[0]
    version = "v1_prompt"
    empty = evaluate(case, version, "r", MockClient(['{"points":[]}']))
    fallback = evaluate(case, version, "r", MockClient(["bad", "bad"]))
    skipped = evaluate(
        case.model_copy(update={"opted_in": []}), version, "r", MockClient([])
    )
    m = summary([empty, fallback, skipped], version, "openai")
    assert m["source_counts"] == {"model": 1, "fallback": 1, "skipped": 1}
    assert m["recall"] == 0 and m["precision"] is None
    assert m["fallback_metrics"]["recall"] == 1
    assert m["fallback_categories"][case.category]["recall"] == 1
    assert m["fallback_metrics"]["raw_model_hallucination_rate"] is None
    assert m["fallback_rate"] == 1 / 3
    fallback.points[0].speaker = "Observer"
    only = summary([fallback], version, "openai")
    assert only["consent_leakage"] == 1
    assert only["meetings"] == 0 and only["recall"] is None
    assert only["verifier_intervention_rate"] is None
