"""Check the index so partially staged changes cannot hide private content."""

import re
import subprocess
import sys
from pathlib import Path

PATTERNS = {
    "email": r"[\w.+-]+@[\w.-]+\.\w+",
    "phone": r"(?<![\w.])\+?\d(?:[ ()-]*\d){9,14}(?![\w.])",
    "long digits": r"(?<![\w.])\d{10,}(?!\w)",
    "secret": r"sk-[\w-]{16,}|gh[pousr]_\w{20,}|AKIA[A-Z0-9]{16}|-----BEGIN[ ] .*PRIVATE KEY|AIza[\w-]{30,}",
    "job title": "Forward Deployed " + "Engineer",
}


def issues(path: str, content: str) -> list[str]:
    if (
        path.startswith(("data/real/", "private-results/"))
        or Path(path).name.startswith(".env")
        and path != ".env.example"
    ):
        return ["private path"]
    return [
        label
        for label, pattern in PATTERNS.items()
        if re.search(pattern, content, re.IGNORECASE)
    ]


def main() -> int:
    staged = "--staged" in sys.argv
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached"]
        + ([] if staged else ["--others", "--exclude-standard"])
    )
    failed = False
    for path in paths.decode().split("\0"):
        if not path:
            continue
        if staged:
            data = subprocess.check_output(["git", "show", ":" + path])
        else:
            if not Path(path).is_file():
                continue
            data = Path(path).read_bytes()
        for reason in issues(path, data.decode(errors="replace")):
            print(path, reason)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
