# Vision and Scope — `pulse-AI`

## 1. Problem Statement
Employees using **Kept** or **Claude Desktop** want to query their leave balances, inspect company leave policies, check pending/approved leave applications, and submit leave requests using natural language — without manually navigating the HR web portal forms.

## 2. Vision
`pulse-AI` serves as a lightweight, modular **MCP (Model Context Protocol) backend bridge** that securely translates natural-language HR tool calls from MCP-compatible AI clients (**Kept**, **Claude Desktop**) into authenticated REST calls against `aithinkers-api`.

## 3. Target Users & Clients
- **Primary Clients (UI Layer):**
  - **Kept** (configured via MCP JSON in Kept settings — see `clients/kept/`)
  - **Claude Desktop** (configured via `claude_desktop_config.json` — see `clients/claude-desktop/`)
- **Backend Target:**
  - `aithinkers-api` (NestJS HRMS REST API)

## 4. In Scope (Current Release)
1. `get_leave_types` — Fetch active company leave categories and annual limits (`GET /api/leaves/types`).
2. `get_leave_balance` — Fetch yearly leave quota, taken days, and remaining days for a user (`GET /api/leaves/stats`).
3. `apply_leave` — Submit a leave request with automatic leave-type resolution and DTO-safe defaults (`POST /api/leave`).
4. `get_leave_status` — Fetch the employee's leave applications and approval statuses (`GET /api/leaves`).
5. Local-only `stdio` execution through Kept or Claude Desktop.

## 5. Out of Scope (Non-Goals)
- Building a Python-based UI (Streamlit/Gradio/HTML templates). If a custom web UI is ever introduced, it must live in a separate TypeScript/React `frontend/` project.
- Implementing mock/fake leave data fallbacks.
- Storing a separate HR database or vector database inside `pulse-AI` (`aithinkers-api` is the single source of truth).
