"""Offline presence checks. Never interpolate untrusted environment strings."""

from .config import LANGUAGE, MODE, REGION, RecallConfig
from .errors import RecallError


def diagnose(config: RecallConfig) -> str:
    try:
        config.validate()
        readiness = "ready locally"
    except RecallError as exc:
        readiness = exc.reason.value
    return "\n".join(
        [
            f"Enabled: { {True: 'yes', False: 'no', None: 'invalid'}[config.enabled] }",
            f"Region: {REGION if config.region == REGION else 'unsupported'}",
            f"Language: {LANGUAGE if config.language == LANGUAGE else 'unsupported'}",
            f"Mode: {MODE if config.mode == MODE else 'unsupported'}",
            f"API key: {'present' if config.api_key else 'missing'}",
            f"Verification secret: {'present' if config.verification_secret else 'missing'}",
            f"Public URL: {'configured' if config.public_base_url else 'missing'}",
            "Recording media: zero retention (explicit null)",
            f"Configuration: {readiness}",
            "Live connectivity: not tested",
        ]
    )


if __name__ == "__main__":
    print(diagnose(RecallConfig.from_env()))
