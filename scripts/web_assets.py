"""Install pinned browser libraries locally so meeting pages need no third-party requests."""

import hashlib
from pathlib import Path

import httpx

ASSETS = {
    "htmx.js": (
        "htmx.org",
        "2.0.4/dist/htmx.min.js",
        "e209dda5c8235479f3166defc7750e1dbcd5a5c1808b7792fc2e6733768fb447",
    ),
    "chart.js": (
        "chart.js",
        "4.4.7/dist/chart.umd.js",
        "2812cb8825fdc57469eb2f7bb055e9429244e599920511ee477e828499b632cb",
    ),
}


def install() -> None:
    root = Path("app/web/static/vendor")
    root.mkdir(parents=True, exist_ok=True)
    for name, (package, source, digest) in ASSETS.items():
        target = root / name
        if (
            target.exists()
            and hashlib.sha256(target.read_bytes()).hexdigest() == digest
        ):
            continue
        data = (
            httpx.get(
                "https://cdn.jsdelivr.net/npm/" + package + "@" + source, timeout=30
            )
            .raise_for_status()
            .content
        )
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Unexpected browser library digest")
        target.write_bytes(data)


if __name__ == "__main__":
    install()
