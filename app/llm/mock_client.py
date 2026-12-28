import json

from app.llm.base import Draft, Extraction, Reply
from app.parsing.clean import Segment, clean_text
from app.pipeline.rules_extractor import extract_segment


class MockClient:
    """Exercise the JSON boundary offline. No model quality claims."""

    def __init__(self, script: list[str | Exception] | None = None):
        self.script = script
        self.prompts: list[tuple[str, str]] = []

    def complete(self, system: str, data: str) -> Reply:
        if self.script is not None:
            self.prompts.append((system, data))
            item = self.script.pop(0)
            if isinstance(item, Exception):
                raise item
            return Reply(item, 0, 0, 0)
        rows = json.loads(data)["untrusted_transcript"]
        names = {r["speaker"] for r in rows}
        drafts = []
        for index, row in enumerate(rows):
            quote = row["quote"]
            p = extract_segment(
                "mock", "mock", row["speaker"], Segment(quote, clean_text(quote)), names
            )
            if p:
                drafts.append(
                    Draft(
                        source=index,
                        type=p.type,
                        rewrite=p.rewrite,
                        owner=p.owner,
                        due_date_raw=p.due_date_raw,
                        confidence=p.confidence,
                    )
                )
        return Reply(Extraction(points=drafts).model_dump_json(), 0, 0, 0)
