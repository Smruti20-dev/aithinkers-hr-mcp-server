"""Shared async HTTP client for aithinkers-api."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import httpx

from pulse_ai.config import Settings, resolve_auth_token


@dataclass(frozen=True)
class ApiResult:
    """Normalized outcome of an API call."""

    ok: bool
    status_code: int | None
    data: Any = None
    error_message: str = ""


class AithinkersClient:
    """Thin async wrapper around httpx for aithinkers-api endpoints."""

    def __init__(
        self,
        settings: Settings,
        logger: logging.Logger,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._logger = logger
        self._transport = transport
        self._timeout = httpx.Timeout(
            settings.request_timeout_seconds,
            connect=settings.connect_timeout_seconds,
        )

    def build_headers(self) -> dict[str, str]:
        """Return HTTP headers including Bearer auth when configured."""
        headers = {"Content-Type": "application/json"}
        token = resolve_auth_token(self._settings)
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    async def request_json(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str] | None = None,
        json_body: dict[str, Any] | None = None,
        expected_statuses: tuple[int, ...] = (200,),
    ) -> ApiResult:
        """Execute an HTTP request against aithinkers-api and normalize errors."""
        url = f"{self._settings.api_base_url}/{path.lstrip('/')}"
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    params=params,
                    json=json_body,
                    headers=self.build_headers(),
                )
        except httpx.HTTPError as exc:
            err = f"Connection Error: Could not reach aithinkers-api at {url}. (Details: {exc})"
            self._logger.error("%s %s failed: %s", method, url, exc)
            return ApiResult(ok=False, status_code=None, error_message=err)

        if response.status_code in expected_statuses:
            try:
                return ApiResult(ok=True, status_code=response.status_code, data=response.json())
            except ValueError as exc:
                err = f"Invalid JSON response from {url}: {exc}"
                self._logger.error(err)
                return ApiResult(ok=False, status_code=response.status_code, error_message=err)

        err = f"API Error ({response.status_code}): {response.text}"
        self._logger.warning("%s %s returned %s: %s", method, url, response.status_code, response.text)
        return ApiResult(ok=False, status_code=response.status_code, error_message=err)
