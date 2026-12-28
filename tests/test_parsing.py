import pytest

from app.config import MAX_UPLOAD_BYTES
from app.parsing.readers import read, safe_filename
from app.pipeline.runner import run


@pytest.mark.parametrize(
    "ext,data",
    [
        ("txt", "[00:01:02] rahul:: hello"),
        ("txt", "Rahul (01:02:03)\nhello\nunknown"),
        ("txt", "Rahul (01:02:03): hello"),
        ("vtt", "WEBVTT\n\n00:01.000 --> 00:02.000\n<v Rahul>hello</v>"),
        ("srt", "1\n00:00:01,000 --> 00:00:02,000\nRahul: hello"),
        ("csv", "speaker,text\nRahul,hello"),
    ],
)
def test_formats(ext: str, data: str) -> None:
    turns = read(data.encode(), "in." + ext)
    assert len(turns) == 1 and turns[0].speaker == "Rahul"
    assert [s.quote for s in turns[0].segments] == ["hello"]


@pytest.mark.parametrize("filler", ["um", "uh", "matlab", "basically"])
def test_clean(filler: str) -> None:
    quote = f"{filler}, {filler} [laughs] kal भेजना"
    data = f"RAHUL S: {quote}\nRahul: ok".encode()
    assert len(read(data)) == 2
    turns = read(data, aliases={"rahul s": "Rahul"})
    assert len(turns) == 1 and len(turns[0].segments) == 2
    first = turns[0].segments[0]
    assert first.text == f"{filler} kal भेजना" and first.quote == quote


def test_upload() -> None:
    assert safe_filename("../../a b.txt") == "a_b.txt"
    with pytest.raises(ValueError):
        read(b"x" * (MAX_UPLOAD_BYTES + 1))
    with pytest.raises(ValueError):
        read(b"x", "a.exe")
    with pytest.raises(ValueError):
        read(b"x", "a.csv")


def test_rules() -> None:
    data = "A: I will send by 2028-02-29\nB: I will leak\nI will leak\nA: he will do it kal\nA: agreed\nA: Why?"
    points = run("v0_rules", "m", "r", data, ["A"])
    assert [p.type for p in points] == ["action", "action", "decision", "question"]
    assert points[0].owner == "A" and str(points[0].due_date) == "2028-02-29"
    assert points[1].missing == ["owner", "due_date"]
    assert "ambiguous_date" in points[1].flags
    assert all("leak" not in p.model_dump_json() for p in points)
    assert points[0].point_id == run("v0_rules", "m", "s", data, ["A"])[0].point_id
    assert not run("v0_rules", "m", "r", data, [])
