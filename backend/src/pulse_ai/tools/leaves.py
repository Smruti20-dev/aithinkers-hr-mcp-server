"""Leave management MCP tool definitions for pulse-AI."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from pulse_ai.client import AithinkersClient
from pulse_ai.config import Settings

_LEAVE_TYPE_ALIASES = {
    "casual": "general",
    "sick": "medical",
}


def is_valid_uuid(value: str | None) -> bool:
    """Return True if value is a valid UUID string."""
    if not value:
        return False
    try:
        uuid.UUID(value.strip())
        return True
    except (ValueError, AttributeError):
        return False


def _normalize_leave_query(leave_type: str | None) -> str:
    """Normalize user leave type aliases (e.g., Casual -> general, Sick -> medical)."""
    query = (leave_type or "").lower().strip()
    for alias, target in _LEAVE_TYPE_ALIASES.items():
        if alias in query:
            return target
    return query


async def _resolve_user_id(
    client: AithinkersClient,
    employee_id: str | None,
    fallback_id: str,
) -> tuple[str | None, str]:
    """Resolve user UUID directly, via GET /api/user/me, or optional fallback."""
    if employee_id and is_valid_uuid(employee_id):
        return employee_id.strip(), ""

    me_result = await client.request_json("GET", "/user/me")
    if me_result.ok and isinstance(me_result.data, dict):
        me_id = me_result.data.get("id")
        if is_valid_uuid(me_id):
            return str(me_id).strip(), ""

    if is_valid_uuid(fallback_id):
        return fallback_id.strip(), ""

    if not me_result.ok:
        return None, me_result.error_message

    return None, (
        "API Error: Could not resolve user UUID from /api/user/me. "
        "Please verify your Bearer token is valid."
    )


async def _resolve_leave_type_id(
    client: AithinkersClient,
    leave_type: str | None,
    leave_type_id: str | None,
    fallback_id: str,
) -> str | None:
    """Resolve a leave type UUID either directly, via /leaves/types, or configured fallback."""
    if leave_type_id and is_valid_uuid(leave_type_id):
        return leave_type_id.strip()

    lt_query = _normalize_leave_query(leave_type)
    result = await client.request_json("GET", "/leaves/types")
    if result.ok and isinstance(result.data, list):
        for item in result.data:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).lower()
            if lt_query and (lt_query in name or name in lt_query):
                return item.get("id")
        for item in result.data:
            if isinstance(item, dict) and str(item.get("name", "")).upper() == "GENERAL":
                return item.get("id")
        if result.data and isinstance(result.data[0], dict):
            return result.data[0].get("id")

    return fallback_id or None


def format_leave_types(types_list: Any) -> str:
    """Format active leave types into readable text."""
    if not types_list or not isinstance(types_list, list):
        return "No leave types found in the database."

    lines = ["Active Company Leave Types (Live from Database):"]
    for item in types_list:
        if not isinstance(item, dict):
            continue
        name = item.get("name", "Unknown")
        type_id = item.get("id", "N/A")
        limit = item.get("annualLeaveLimit", "N/A")
        lines.append(f"• {name} (Limit: {limit} days/yr, ID: {type_id})")
    return "\n".join(lines)


def format_leave_balance(data: Any, year: int) -> str:
    """Format leave stats payload into remaining/taken summary."""
    summary = data.get("leaveSummary", {}) if isinstance(data, dict) else {}
    if not summary or not isinstance(summary, dict):
        return f"No leave balance records found for FY {year} in the database."

    lines = [f"Live Leave Balance for FY {year} (from aithinkers-api):"]
    total_remaining = 0
    for name, stat in summary.items():
        if not isinstance(stat, dict):
            continue
        limit = stat.get("annualLeaveLimit", 0) or 0
        taken = stat.get("totalLeaveDays", 0) or 0
        remaining = max(0, limit - taken)
        total_remaining += remaining
        lines.append(f"• {name}: {remaining} days remaining (Taken: {taken}/{limit})")

    lines.append(f"\nTotal Remaining: {total_remaining} days")
    return "\n".join(lines)


def format_leave_status(body: Any) -> str:
    """Format /leaves response (supports both {data: [...]} and [...] shapes)."""
    if isinstance(body, dict):
        records = body.get("data", [])
    elif isinstance(body, list):
        records = body
    else:
        records = []

    if not records:
        return "You have no leave applications on record in the HR database."

    lines = ["Live Leave Applications (from aithinkers-api):"]
    for record in records:
        if not isinstance(record, dict):
            continue
        start_date = record.get("startDate") or record.get("start_date") or "N/A"
        end_date = record.get("endDate") or record.get("end_date") or start_date
        leave_type_obj = record.get("leaveType")
        leave_type_name = (
            leave_type_obj.get("name")
            if isinstance(leave_type_obj, dict)
            else (record.get("leave_type") or "Leave")
        )
        status = record.get("status", "Pending")
        lines.append(f"• {leave_type_name}: {start_date} to {end_date} — Status: {status}")
    return "\n".join(lines)


_READ_ONLY_ANNOTATIONS = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
)
_WRITE_ANNOTATIONS = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=False,
    idempotentHint=False,
)


def register_leave_tools(
    mcp: MCPServer,
    client: AithinkersClient,
    settings: Settings,
    logger: logging.Logger,
) -> None:
    """Register all HR leave tools on the provided MCPServer instance."""

    @mcp.tool(annotations=_READ_ONLY_ANNOTATIONS, structured_output=False)
    async def get_leave_types() -> str:
        """Fetch all active company leave types and annual limits from aithinkers-api."""
        logger.info("LIVE CALL: get_leave_types")
        result = await client.request_json("GET", "/leaves/types")
        if not result.ok:
            return result.error_message
        formatted = format_leave_types(result.data)
        logger.info("get_leave_types SUCCESS")
        return formatted

    @mcp.tool(annotations=_READ_ONLY_ANNOTATIONS, structured_output=False)
    async def get_leave_balance(
        year: int = 0,
        employee_id: str = "",
    ) -> str:
        """Fetch live remaining leave balances for the authenticated employee.

        Args:
            year: Calendar year (use 0 for the current year).
            employee_id: Optional employee UUID (leave empty to auto-resolve current user).
        """
        target_year = year if year > 0 else datetime.now().year
        logger.info("LIVE CALL: get_leave_balance (year=%s, employee_id=%s)", target_year, employee_id)

        resolved_user_id, error_msg = await _resolve_user_id(
            client,
            employee_id or None,
            settings.default_user_id,
        )
        if not resolved_user_id:
            return error_msg

        params = {"year": str(target_year), "userId": resolved_user_id}
        result = await client.request_json("GET", "/leaves/stats", params=params)
        if not result.ok:
            return result.error_message
        formatted = format_leave_balance(result.data, target_year)
        logger.info("get_leave_balance SUCCESS")
        return formatted

    @mcp.tool(annotations=_WRITE_ANNOTATIONS, structured_output=False)
    async def apply_leave(
        start_date: str,
        end_date: str,
        leave_type: str = "General",
        leave_type_id: str = "",
        reason: str = "Personal Leave",
    ) -> str:
        """Submit a real leave application directly into aithinkers-api.

        Args:
            start_date: Start date in YYYY-MM-DD format.
            end_date: End date in YYYY-MM-DD format.
            leave_type: Leave category name (e.g. General, Medical, Optional).
            leave_type_id: Optional leave type UUID.
            reason: Reason for the leave request.
        """
        logger.info("LIVE CALL: apply_leave (start=%s, end=%s, type=%s)", start_date, end_date, leave_type)
        resolved_id = await _resolve_leave_type_id(
            client,
            leave_type or None,
            leave_type_id or None,
            settings.default_leave_type_id,
        )
        if not resolved_id:
            return (
                "Configuration Error: Could not resolve a valid leaveType UUID from /api/leaves/types "
                "and AITHINKERS_DEFAULT_LEAVE_TYPE_ID is not set."
            )

        payload = {
            "startDate": start_date,
            "endDate": end_date,
            "description": reason,
            "leaveType": resolved_id,
            "ccEmails": [],
            "halfDayLeaves": [],
        }
        result = await client.request_json(
            "POST",
            "/leave",
            json_body=payload,
            expected_statuses=(200, 201),
        )
        if not result.ok:
            return f"API Rejected Leave Submission: {result.error_message}"

        data = result.data if isinstance(result.data, dict) else {}
        leave_id = data.get("id") or data.get("leaveId") or "Submitted"
        formatted = (
            "Leave Applied Successfully in HR Database!\n"
            f"• Leave ID: {leave_id}\n"
            f"• Type: {leave_type}\n"
            f"• Dates: {start_date} to {end_date}\n"
            "• Status: Pending approval"
        )
        logger.info("apply_leave SUCCESS (leave_id=%s)", leave_id)
        return formatted

    @mcp.tool(annotations=_READ_ONLY_ANNOTATIONS, structured_output=False)
    async def get_leave_status() -> str:
        """Fetch the employee's real leave applications and approval statuses."""
        logger.info("LIVE CALL: get_leave_status")
        result = await client.request_json("GET", "/leaves")
        if not result.ok:
            return result.error_message
        formatted = format_leave_status(result.data)
        logger.info("get_leave_status SUCCESS")
        return formatted
