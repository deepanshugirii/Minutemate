"""Read exported settings on demand, without loading a dotenv file."""

import base64
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from pydantic import SecretStr

from .errors import Failure, RecallError

REGION = "ap-northeast-1"
LANGUAGE = "en"
MODE = "prioritize_low_latency"
_ORIGIN = re.compile(
    r"https://(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}/?"
)


@dataclass(frozen=True, repr=False)
class RecallConfig:
    enabled: bool | None = False
    region: str = REGION
    language: str = LANGUAGE
    mode: str = MODE
    bot_name: str = "MinuteMate"
    public_base_url: str = ""
    api_key: SecretStr = field(default_factory=lambda: SecretStr(""))
    verification_secret: SecretStr = field(default_factory=lambda: SecretStr(""))

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "RecallConfig":
        get = (os.environ if env is None else env).get
        return cls(
            enabled={"true": True, "false": False}.get(
                get("RECALL_ENABLED", "false").lower()
            ),
            region=get("RECALL_REGION", REGION),
            language=get("RECALL_TRANSCRIPTION_LANGUAGE", LANGUAGE),
            mode=get("RECALL_TRANSCRIPTION_MODE", MODE),
            bot_name=get("RECALL_BOT_NAME", "MinuteMate"),
            public_base_url=get("RECALL_PUBLIC_BASE_URL", ""),
            api_key=SecretStr(get("RECALL_API_KEY", "")),
            verification_secret=SecretStr(
                get("RECALL_WORKSPACE_VERIFICATION_SECRET", "")
            ),
        )

    def validate(self) -> None:
        if self.enabled is False:
            raise RecallError(Failure.DISABLED)
        key = self.api_key.get_secret_value()
        secret = self.verification_secret.get_secret_value()
        try:
            valid_secret = secret.startswith("whsec_") and bool(
                base64.b64decode(secret[6:], validate=True)
            )
        except ValueError:
            valid_secret = False
        if not (
            self.enabled is True
            and self.region == REGION
            and self.language == LANGUAGE
            and self.mode == MODE
            and self.bot_name.strip()
            and self.bot_name.isprintable()
            and self.bot_name.isascii()
            and len(self.public_base_url) <= 262
            and _ORIGIN.fullmatch(self.public_base_url)
            and not self.public_base_url.rstrip("/").endswith((".local", ".localhost"))
            and valid_secret
            and key
            and key.isascii()
            and key.isprintable()
            and " " not in key
            and not key.startswith("whsec_")
            and all(
                s not in field
                for s in (secret, key)
                for field in (self.bot_name, self.public_base_url)
            )
        ):
            raise RecallError(Failure.CONFIG)
