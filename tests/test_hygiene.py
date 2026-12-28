from scripts.check_repo_hygiene import issues


def test_private_content() -> None:
    assert issues("data/real/x", "")
    for sample in [
        "a@" + "b.test",
        "9" * 12,
        "sk-" + "x" * 22,
        "+91 " + "8" * 10,
        "Forward Deployed " + "Engineer",
    ]:
        assert issues("notes", sample)
    assert not issues("notes", "FDE-style")
