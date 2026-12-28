from app.consent.filter import opted_in
from app.parsing.readers import read
from app.pipeline import rules_extractor
from app.schemas import Point

VERSIONS = {rules_extractor.VERSION: rules_extractor.extract}


def run(
    version: str, meeting_id: str, run_id: str, transcript: str, names: list[str]
) -> list[Point]:
    turns = opted_in(read(transcript.encode()), names)
    return VERSIONS[version](meeting_id, run_id, turns)
