"""Unit and contract tests for pulse_ai config, HTTP client, and leave tools."""

from __future__ import annotations

import json
import logging
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from mcp.server.mcpserver import MCPServer

from pulse_ai.client import AithinkersClient
from pulse_ai.config import Settings, load_settings, resolve_auth_token
from pulse_ai.tools.leaves import (
    format_leave_balance,
    format_leave_status,
    is_valid_uuid,
    register_leave_tools,
)


def _make_settings(default_user_id: str = "26d8db68-17c0-4e98-8463-f71c9a53c743") -> Settings:
    return Settings(
        api_base_url="http://127.0.0.1:4000/api",
        auth_token="test-jwt-token",
        default_user_id=default_user_id,
        default_leave_type_id="d86664bc-63e0-4d49-bb55-9dda745f06e0",
        transport="stdio",
        log_file=None,
    )


async def _call_tool(mcp: MCPServer, name: str, arguments: dict | None = None) -> str:
    result = await mcp.call_tool(name, arguments or {})
    if isinstance(result, tuple):
        content_list = result[0]
    else:
        content_list = result
    return "\n".join(getattr(item, "text", str(item)) for item in content_list)


class ConfigTests(unittest.TestCase):
    def test_load_settings_strips_bearer_and_validates_transport(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_path = Path(tmp) / ".env"
            env_path.write_text(
                "AITHINKERS_API_BASE_URL=http://127.0.0.1:4000/api/\n"
                "AITHINKERS_AUTH_TOKEN=Bearer my-secret-token\n"
                "AITHINKERS_DEFAULT_USER_ID=26d8db68-17c0-4e98-8463-f71c9a53c743\n"
                "MCP_TRANSPORT=stdio\n"
                "PULSE_AI_LOG_TO_FILE=false\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                settings = load_settings(env_file=env_path)

        self.assertEqual(settings.api_base_url, "http://127.0.0.1:4000/api")
        self.assertEqual(settings.auth_token, "my-secret-token")
        self.assertEqual(settings.transport, "stdio")
        self.assertIsNone(settings.log_file)

    def test_load_settings_rejects_invalid_transport(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_path = Path(tmp) / ".env"
            env_path.write_text("MCP_TRANSPORT=streamable-http\n", encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ValueError):
                    load_settings(env_file=env_path)

    def test_resolve_auth_token_hot_reloads_env_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_path = Path(tmp) / ".env"
            env_path.write_text("AITHINKERS_AUTH_TOKEN=old-token\n", encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True):
                settings = load_settings(env_file=env_path)
                self.assertEqual(resolve_auth_token(settings), "old-token")
                env_path.write_text("AITHINKERS_AUTH_TOKEN=Bearer new-token\n", encoding="utf-8")
                self.assertEqual(resolve_auth_token(settings), "new-token")


class LeaveToolsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.logger = logging.getLogger("pulse_ai.tests")
        self.logger.handlers.clear()
        self.logger.addHandler(logging.NullHandler())

    def _build_mcp(self, handler, settings: Settings | None = None) -> MCPServer:
        cfg = settings or _make_settings()
        mcp = MCPServer("test-hr")
        client = AithinkersClient(cfg, self.logger, transport=httpx.MockTransport(handler))
        register_leave_tools(mcp, client, cfg, self.logger)
        return mcp

    def test_is_valid_uuid(self) -> None:
        self.assertTrue(is_valid_uuid("26d8db68-17c0-4e98-8463-f71c9a53c743"))
        self.assertFalse(is_valid_uuid("AI/25-154"))
        self.assertFalse(is_valid_uuid(None))

    def test_format_leave_status_supports_dict_and_list(self) -> None:
        self.assertEqual(
            format_leave_status({"data": [], "total": 0}),
            "You have no leave applications on record in the HR database.",
        )
        list_output = format_leave_status(
            [
                {
                    "startDate": "2026-12-01",
                    "endDate": "2026-12-02",
                    "leaveType": {"name": "GENERAL"},
                    "status": "PENDING",
                }
            ]
        )
        self.assertIn("GENERAL: 2026-12-01 to 2026-12-02 — Status: PENDING", list_output)

    async def test_get_leave_balance_resolves_uuid_from_user_me(self) -> None:
        captured: dict[str, str] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path.endswith("/user/me"):
                return httpx.Response(
                    200,
                    json={"id": "26d8db68-17c0-4e98-8463-f71c9a53c743", "employeeId": "AI/25-154"},
                )
            captured["url"] = str(request.url)
            captured["auth"] = request.headers.get("Authorization", "")
            return httpx.Response(
                200,
                json={
                    "leaveSummary": {
                        "GENERAL": {"annualLeaveLimit": 12, "totalLeaveDays": 2},
                        "MEDICAL": {"annualLeaveLimit": 3, "totalLeaveDays": 0},
                    }
                },
            )

        mcp = self._build_mcp(handler, settings=_make_settings(default_user_id=""))
        output = await _call_tool(mcp, "get_leave_balance", {"year": 2026, "employee_id": "AI/25-154"})

        self.assertIn("userId=26d8db68-17c0-4e98-8463-f71c9a53c743", captured["url"])
        self.assertEqual(captured["auth"], "Bearer test-jwt-token")
        self.assertIn("GENERAL: 10 days remaining (Taken: 2/12)", output)
        self.assertIn("Total Remaining: 13 days", output)

    async def test_get_leave_balance_returns_api_error_when_user_me_unauthorized(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(401, json={"message": "Firebase ID token has expired"})

        mcp = self._build_mcp(handler, settings=_make_settings(default_user_id=""))
        output = await _call_tool(mcp, "get_leave_balance", {"year": 2026, "employee_id": "AI/25-154"})
        self.assertIn("API Error (401)", output)

    async def test_apply_leave_resolves_alias_and_includes_empty_cc_emails(self) -> None:
        posted_payload: dict = {}

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path.endswith("/leaves/types"):
                return httpx.Response(
                    200,
                    json=[
                        {"id": "d86664bc-63e0-4d49-bb55-9dda745f06e0", "name": "GENERAL", "annualLeaveLimit": 12},
                        {"id": "b2c5e70a-1d18-4273-95b8-b7be77c10f38", "name": "MEDICAL", "annualLeaveLimit": 3},
                    ],
                )
            if request.url.path.endswith("/leave") and request.method == "POST":
                posted_payload.update(json.loads(request.content.decode("utf-8")))
                return httpx.Response(201, json={"id": "leave-uuid-123"})
            return httpx.Response(404, json={"message": "Not found"})

        mcp = self._build_mcp(handler)
        output = await _call_tool(
            mcp,
            "apply_leave",
            {
                "start_date": "2026-12-01",
                "end_date": "2026-12-02",
                "leave_type": "Casual Leave",
                "reason": "Family event",
            },
        )

        self.assertEqual(posted_payload["leaveType"], "d86664bc-63e0-4d49-bb55-9dda745f06e0")
        self.assertEqual(posted_payload["ccEmails"], [])
        self.assertEqual(posted_payload["halfDayLeaves"], [])
        self.assertIn("Leave ID: leave-uuid-123", output)

    async def test_connection_error_returns_clear_message(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("connection refused", request=request)

        mcp = self._build_mcp(handler)
        output = await _call_tool(mcp, "get_leave_types")
        self.assertIn("Connection Error: Could not reach aithinkers-api", output)


if __name__ == "__main__":
    unittest.main()
