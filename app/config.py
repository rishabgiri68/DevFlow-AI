"""Configuration settings loaded from environment variables."""

import os
from dataclasses import dataclass


def _get_float_env(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be a float, got {raw!r}") from exc


@dataclass(frozen=True)
class Settings:
    """Runtime configuration for the CloudOps AI API."""

    app_name: str = os.getenv("APP_NAME", "CloudOps AI")
    app_version: str = os.getenv("APP_VERSION", "1.0.0")
    app_env: str = os.getenv("APP_ENV", "production")
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
    high_risk_threshold: float = _get_float_env("HIGH_RISK_THRESHOLD", 0.70)
    medium_risk_threshold: float = _get_float_env("MEDIUM_RISK_THRESHOLD", 0.40)


settings = Settings()
