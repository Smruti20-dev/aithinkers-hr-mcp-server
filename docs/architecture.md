# Architecture — `pulse-AI`

## 1. High-Level System Flow

```text
┌──────────────────────────────┐
│ MCP Clients (UI Layer)       │
│  - Kept (JSON MCP config)    │
│  - Claude Desktop (JSON)     │
└──────────────┬───────────────┘
               │ MCP (JSON-RPC over local stdio)
               ▼
┌───────────────────────────────────────────────────────────┐
│ pulse-AI Backend (backend/src/pulse_ai/)                  │
│                                                           │
│  main.py       -> Initializes MCPServer & transport       │
│  config.py     -> Loads env vars & validates settings     │
│  logger.py     -> File-only diagnostics (never stdout)    │
│  tools/leaves.py -> MCP tools & response formatting       │
│  client.py     -> Shared httpx AsyncClient & error guard  │
└──────────────┬────────────────────────────────────────────┘
               │ HTTPS/HTTP REST + Firebase Bearer JWT
               ▼
┌───────────────────────────────────────────────────────────┐
│ aithinkers-api (NestJS Backend, default port 4000)        │
│  - GET  /api/leaves/types                                 │
│  - GET  /api/leaves/stats?year={year}&userId={uuid}       │
│  - POST /api/leave                                        │
│  - GET  /api/leaves                                       │
└───────────────────────────────────────────────────────────┘
```

## 2. Backend Module Boundaries

| Module | Responsibility | Forbidden Concerns |
| :--- | :--- | :--- |
| `pulse_ai.config` | Load `.env`, validate required settings, provide typed `Settings` dataclass | Making network requests or registering MCP tools |
| `pulse_ai.logger` | Configure rotating/append file logger (`logs/mcp_debug.log` or `PULSE_AI_LOG_FILE`) | Printing to `stdout` (corrupts MCP `stdio`) |
| `pulse_ai.client` | Wrap `httpx.AsyncClient`, inject `Bearer` header, normalize timeouts and connection/HTTP errors | Formatting human-readable tool output |
| `pulse_ai.tools.leaves` | Define MCP tools (`get_leave_types`, `get_leave_balance`, `apply_leave`, `get_leave_status`), resolve leave aliases/UUIDs, format responses | Reading raw env files or managing sockets directly |
| `pulse_ai.main` | Wire `MCPServer`, `Settings`, `AithinkersClient`, and start the local `stdio` transport | Business logic or API parsing |

## 3. API Contracts with `aithinkers-api`

1. **`GET /api/user/me`**
   - Resolves the authenticated employee's UUID (`id`) directly from their Firebase Bearer token so no hardcoded user ID is required in `.env`.
2. **`GET /api/leaves/types`**
   - Returns list of leave types: `[{ "id": uuid, "name": str, "annualLeaveLimit": int | null }]`.
3. **`GET /api/leaves/stats?year={year}&userId={uuid}`**
   - `LeavesStatsQueryParams` strictly validates `@IsUUID() userId` and `@IsString() year`.
   - Non-UUID employee codes (e.g., `AI/25-154`) fail DTO validation with `400 Bad Request`, so `tools/leaves.py` automatically resolves the logged-in user's UUID via `GET /api/user/me`.
   - Returns `{ "leaveSummary": { "<TYPE>": { "totalLeaveDays": number, "annualLeaveLimit": number } }, "financialYear": number }`.
4. **`POST /api/leave`**
   - `CreateLeaveDto` expects `{ "startDate": "YYYY-MM-DD", "endDate": "YYYY-MM-DD", "description": str, "leaveType": uuid, "ccEmails": string[], "halfDayLeaves": string[] }`.
   - `ccEmails` must be sent as `[]` (never omitted) because `LeavesService.create` reads `createLeave.ccEmails.length`.
   - Common aliases (`casual` $\rightarrow$ `GENERAL`, `sick` $\rightarrow$ `MEDICAL`) are mapped dynamically against `/api/leaves/types`.
5. **`GET /api/leaves`**
   - Returns `{ "data": [...], "total": number }` (or array in older revisions); client handles both shapes safely.
