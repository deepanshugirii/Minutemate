import hashlib
import json
from collections import Counter
from pathlib import Path

from evals.generate_synthetic import scenarios
from evals.metrics import score
from evals.run_eval import evaluate, load_cases


def test_frozen_challenge() -> None:
    path = Path("evals/cases/challenge.jsonl")
    assert (
        hashlib.sha256(path.read_bytes()).hexdigest()
        == "84083649967a005cdbb1710ff8f2b6b7fdf2fc2efc8c21b7b09bf438510ac1c7"
    )
    cases = load_cases("challenge", False)
    original = load_cases("test", False) + load_cases("dev", False)
    assert len(cases) == 73
    assert min(Counter(c.category for c in cases).values()) >= 4
    assert len({c.transcript for c in cases}) == len(cases)
    assert not {c.transcript for c in cases}.intersection(
        c.transcript for c in original
    )
    by_id = {c.id: c for c in cases + original}
    assert len(by_id) == len(cases) + len(original)
    for case in cases:
        for point in case.expected_points:
            assert point.speaker in case.opted_in
            assert (
                f"{point.speaker}: {point.quote_span}" in case.transcript.splitlines()
            )
    flags = json.loads(Path("evals/cases/flags.json").read_text())
    for key, required in flags.items():
        for index, labels in required.items():
            assert by_id[key].expected_points[int(index)].type == "action"
            assert set(labels) <= {"possible_injection", "ambiguous_date"}


def test_missed_and_wrong_type_actions() -> None:
    row = evaluate(next(scenarios(0)), "v0_rules", "fixture")
    row.required_flags = {"0": ["possible_injection"]}
    row.points[0].type = "question"
    for points in (row.points, []):
        row.points = points
        details = score([row])["breakdown"]
        for metric in [
            "joint_action",
            "owner_recall",
            "due_date_recall",
            "possible_injection_recall",
        ]:
            assert details[metric] == {"numerator": 0, "denominator": 1, "rate": 0}
        assert details["owner_abstention"]["rate"] is None


def test_abstention_and_flags() -> None:
    cases = {c.category: c for c in scenarios(0)}
    row = evaluate(cases["ambiguous_kal"], "v0_rules", "fixture")
    row.required_flags = {"0": ["ambiguous_date"]}
    details = score([row])["breakdown"]
    assert details["owner_recall"]["rate"] is None
    assert (
        details["joint_action"]["rate"] == details["ambiguous_date_recall"]["rate"] == 1
    )
    row.points[0].owner = "Wrong"
    assert score([row])["breakdown"]["owner_abstention"]["rate"] == 0
    empty = evaluate(cases["chitchat"], "v0_rules", "fixture")
    assert score([empty])["breakdown"]["empty_meeting_fp"]["rate"] == 0
    empty.points = row.points
    assert score([empty])["breakdown"]["empty_meeting_fp"]["rate"] == 1
