import json
from pathlib import Path

import pytest

from evals.generate_synthetic import scenarios
from evals.metrics import overlap, score
from evals.report import render
from evals.run_eval import evaluate


def test_hand_scoring() -> None:
    row = evaluate(next(scenarios(0)), "v0_rules", "fixture")
    first, second, _ = row.points
    first.owner = None
    second.rewrite += " invented"
    row.points = [first, second, second]
    m = score([row])
    assert m["precision"] == m["recall"] == 2 / 3
    assert m["owner_accuracy"] == 0.5
    assert m["type_accuracy"] == m["due_date_accuracy"] == 1
    assert m["hallucination_rate"] == 2 / 3
    assert m["ece"] == pytest.approx(abs(1 / 3 - 0.4))
    assert overlap("a b c d e", "a b c f g") == 0.6
    first.speaker = "Guest"
    assert score([row])["consent_leakage"] == 1


def test_report_filter(tmp_path: Path) -> None:
    path = tmp_path / "mock.json"
    path.write_text(json.dumps({"reportable": False, "version": "mock"}))
    assert "mock" not in render([path])


def test_calibration_table() -> None:
    from evals.report import table

    assert table("Bin", ["count"], {0.4: {"count": 2}})[2] == "| 0.4 | 2 |"
