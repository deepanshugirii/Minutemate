from collections import Counter
from pathlib import Path

from evals.generate_synthetic import Case, render


def test_frozen() -> None:
    seen = set()
    for split, minimum in [("dev", 15), ("test", 60)]:
        data = Path(f"evals/cases/{split}.jsonl").read_text()
        assert data == render(split)
        cases = [Case.model_validate_json(line) for line in data.splitlines()]
        assert len(cases) >= minimum
        counts = Counter(c.category for c in cases)
        if split == "test":
            assert len(counts) >= 14 and min(counts.values()) >= 4
        for case in cases:
            assert case.synthetic and case.id not in seen
            seen.add(case.id)
            for point in case.expected_points:
                assert point.speaker in case.opted_in
                assert f"{point.speaker}: {point.quote_span}" in case.transcript
