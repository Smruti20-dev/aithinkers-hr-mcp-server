"""Environment and configuration loader for pulse-AI."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from dotenv import dotenv_values, load_dotenv

TransportType = Literal["stdio"]
_VALID_TRANSPORTS: tuple[str, ...] = ("stdio",)

BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _resolve_env_file() -> Path | None:
    """Return the first existing .env file (backend/.env preferred over root .env)."""
    for candidate in (BACKEND_ROOT / ".env", PROJECT_ROOT / ".env"):
        if candidate.is_file():
            return candidate
    return None


@dataclass(frozen=True)
class Settings:
    """Validated runtime settings for the MCP server."""

    api_base_url: str
    auth_token: str
    default_user_id: str
    default_leave_type_id: str
    transport: TransportType
    log_file: Path | None
    env_file: Path | None = None
    token_from_process_env: bool = False
    request_timeout_seconds: float = 10.0
    connect_timeout_seconds: float = 3.0


def _strip_bearer(token: str) -> str:
    cleaned = token.strip()
    if cleaned.lower().startswith("bearer "):
        cleaned = cleaned[7:].strip()
    return cleaned


def resolve_auth_token(settings: Settings) -> str:
    """Return latest auth token, hot-reloading .env when not fixed by client env."""
    if not settings.token_from_process_env and settings.env_file is not None and settings.env_file.is_file():
        values = dotenv_values(settings.env_file)
        file_token = _strip_bearer(str(values.get("AITHINKERS_AUTH_TOKEN") or ""))
        if file_token:
            return file_token
    return settings.auth_token


def load_settings(env_file: Path | None = None) -> Settings:
    """Load settings from environment variables and optional .env fallback."""
    target_env = env_file or _resolve_env_file()
    token_from_process_env = bool(os.getenv("AITHINKERS_AUTH_TOKEN", "").strip())

    if target_env is not None and target_env.is_file():
        # Preserve non-empty client JSON env vars; fill missing/empty keys from .env.
        load_dotenv(target_env, override=False)

    api_base_url = os.getenv("AITHINKERS_API_BASE_URL", "http://127.0.0.1:4000/api").strip().rstrip("/")
    if not api_base_url:
        api_base_url = "http://127.0.0.1:4000/api"

    auth_token = _strip_bearer(os.getenv("AITHINKERS_AUTH_TOKEN", ""))

    default_user_id = os.getenv("AITHINKERS_DEFAULT_USER_ID", "").strip()
    default_leave_type_id = os.getenv("AITHINKERS_DEFAULT_LEAVE_TYPE_ID", "").strip()

    raw_transport = os.getenv("MCP_TRANSPORT", "stdio").strip().lower()
    if raw_transport not in _VALID_TRANSPORTS:
        raise ValueError(f"Unsupported MCP_TRANSPORT '{raw_transport}'. Expected one of {_VALID_TRANSPORTS}.")
    transport = cast(TransportType, raw_transport)

    log_to_file = os.getenv("PULSE_AI_LOG_TO_FILE", "true").strip().lower() != "false"
    raw_log_file = os.getenv("PULSE_AI_LOG_FILE", "").strip()
    log_file: Path | None = None
    if log_to_file:
        log_file = Path(raw_log_file) if raw_log_file else (PROJECT_ROOT / "logs" / "mcp_debug.log")

    return Settings(
        api_base_url=api_base_url,
        auth_token=auth_token,
        default_user_id=default_user_id,
        default_leave_type_id=default_leave_type_id,
        transport=transport,
        log_file=log_file,
        env_file=target_env,
        token_from_process_env=token_from_process_env,
    )
