# pulse-AI — Agent & Developer Context Hub (AGENTS.md)

This file is the **written architecture rulebook and context hub** for all AI coding tools and developers working in `pulse-AI`. Read this before modifying any code.

---

## 1. Project Identity & Scope

- **Name:** `pulse-AI` (AiThinkers HR Assistant MCP Server)
- **Purpose:** A Model Context Protocol (MCP) backend server in Python that connects AI clients (**Kept** and **Claude Desktop**) via JSON MCP configuration to the live NestJS HR backend (`aithinkers-api`).
- **UI Strategy:** Client-agnostic MCP server. **Kept** and **Claude Desktop** provide the chat UI via JSON config (`clients/kept/` and `clients/claude-desktop/`). **Never add a Python UI (Streamlit/Gradio/HTML) inside `backend/`.**

---

## 2. Mandatory Directory Structure

Every file has one explicit home. Never create duplicate entry points or dump scripts in the repository root.

```text
pulse-AI/
├── backend/                    # All Python MCP server code & tests
│   ├── src/
│   │   └── pulse_ai/
│   │       ├── __init__.py
│   │       ├── main.py         # Entry point (python -m pulse_ai.main)
│   │       ├── config.py       # Env loading & validation (no hardcoded personal values in tools)
│   │       ├── logger.py       # File logger (never log to stdout; stdio uses stdout for JSON-RPC)
│   │       ├── client.py       # Async HTTP client for aithinkers-api
│   │       └── tools/
│   │           ├── __init__.py
│   │           └── leaves.py   # Leave management MCP tools
│   ├── tests/                  # Unit & protocol tests (unittest)
│   ├── .env.example            # Template of required environment variables
│   ├── pyproject.toml          # Package metadata & src-layout definition
│   └── requirements.txt        # Runtime dependencies
├── clients/                    # Client JSON integration configs (Kept & Claude Desktop)
│   ├── kept/
│   │   ├── mcp-config.example.json
│   │   └── README.md
│   └── claude-desktop/
│       ├── claude_desktop_config.example.json
│       └── README.md
├── docs/                       # AIDLC Context Hub (read before coding)
│   ├── vision-and-scope.md
│   ├── architecture.md
│   ├── research.md
│   ├── known-issues.md
│   └── aidlc-workflow.md
├── .claude/
│   └── CLAUDE.md               # Points Claude tools to AGENTS.md and docs/
├── .gitignore
├── AGENTS.md                   # This rulebook
└── README.md                   # Human quickstart + structure map
```

---

## 3. Hard Constraints & Invariants

1. **No Mock Data in Live Mode:** All MCP tools must call live `aithinkers-api` endpoints and return explicit error messages on failure (never fake leave balances).
2. **Never Write to `stdout`:** In `stdio` MCP transport, `stdout` is exclusively reserved for JSON-RPC frames. All diagnostics go to the file logger (`logger.py`) or `stderr`.
3. **Never Modify Sibling Repos Unsolicited:** Do not alter `hrms_old_portal/aithinkers-api/.env` or connect to the production database (`PULSEAI`). Adaptations belong in `pulse-AI` (`config.py` / `client.py`).
4. **One Responsibility Per File:**
   - Environment parsing $\rightarrow$ `config.py`
   - HTTP requests & auth headers $\rightarrow$ `client.py`
   - MCP tool schemas & response formatting $\rightarrow$ `tools/leaves.py`
   - Server bootstrap & local stdio transport $\rightarrow$ `main.py`
5. **No Secrets in Git or Docs:** `.env` and `logs/` are gitignored. Never paste live Firebase JWTs into `README.md`, `clients/`, or `tests/`.
6. **AIDLC Workflow:** For any new feature, update `docs/vision-and-scope.md` and `docs/architecture.md` *before* writing implementation code, then add unit tests in `backend/tests/`.
