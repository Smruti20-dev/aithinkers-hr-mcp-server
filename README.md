# pulse-AI — AiThinkers HR MCP Server

**pulse-AI** is a modular Python **Model Context Protocol (MCP)** backend server that connects **Kept** and **Claude Desktop** (via JSON MCP configuration) directly to the live NestJS **`aithinkers-api`** HR backend.

---

## Architecture

```text
Kept / Claude Desktop (UI & LLM Client via JSON MCP config)
        │
        │ MCP JSON-RPC over local stdio
        ▼
pulse-AI Backend (backend/src/pulse_ai/)
  ├── main.py         -> Entrypoint & MCP transport bootstrap
  ├── config.py       -> Env loading & validation
  ├── logger.py       -> File + stderr diagnostics (stdout reserved for MCP)
  ├── client.py       -> Shared async httpx client + Bearer auth
  └── tools/leaves.py -> get_leave_types, get_leave_balance, apply_leave, get_leave_status
        │
        │  REST + Firebase Bearer JWT
        ▼
aithinkers-api (NestJS Backend @ http://127.0.0.1:4000/api)
```

---

## Structure Map

```text
pulse-AI/
├── backend/                          # Python MCP backend package & tests
│   ├── src/pulse_ai/
│   │   ├── __init__.py
│   │   ├── main.py                   # Entry point (`python -m pulse_ai.main`)
│   │   ├── config.py                 # Loads backend/.env + client JSON env vars
│   │   ├── logger.py                 # File/stderr logging setup
│   │   ├── client.py                 # Shared httpx AsyncClient wrapper
│   │   └── tools/
│   │       ├── __init__.py
│   │       └── leaves.py             # 4 HR leave MCP tools
│   ├── tests/
│   │   └── test_leaves.py            # Unit & contract tests
│   ├── .env.example                  # Required env variable template
│   ├── pyproject.toml                # Package configuration (src layout)
│   └── requirements.txt              # Runtime dependencies
├── clients/                          # Client JSON integration templates
│   ├── kept/                         # Kept JSON config & instructions
│   └── claude-desktop/               # Claude Desktop JSON config & instructions
├── docs/                             # Context hub & AIDLC docs
│   ├── vision-and-scope.md           # Problem statement, scope & non-goals
│   ├── architecture.md               # Module boundaries & API contracts
│   ├── research.md                   # Design decisions & MCP vs FastAPI rationale
│   ├── known-issues.md               # Active caveats (1h token expiry, DTO rules)
│   └── aidlc-workflow.md             # AI workflow & verification checklist
├── .claude/CLAUDE.md                 # Context entry for Claude-based tools
├── .gitignore                        # Excludes .env, venv/, logs/, __pycache__/
├── AGENTS.md                         # Written architecture rules for AI assistants
└── README.md                         # This file
```

---

## Quickstart

### 1. Environment Setup

Create/activate the virtual environment and install dependencies:

```powershell
cd E:\mhrms\pulse-AI
python -m venv venv
.\venv\Scripts\activate
pip install -r backend\requirements.txt
pip install -e backend
```

### 2. Configure Environment Variables

Copy `backend/.env.example` to `backend/.env` and fill in your active values:

```env
AITHINKERS_API_BASE_URL=http://127.0.0.1:4000/api
AITHINKERS_AUTH_TOKEN=your_firebase_bearer_token_here
MCP_TRANSPORT=stdio
```

> **Note:** Make sure `aithinkers-api` is running on port `4000` (`npm run dev`). Your employee UUID is resolved automatically from your token via `GET /api/user/me`.

### Run the MCP server from PowerShell

```powershell
cd E:\mhrms\pulse-AI
$env:MCP_TRANSPORT = "stdio"
$env:PYTHONPATH = "$PWD\backend\src"
.\venv\Scripts\python.exe -m pulse_ai.main
```

The server waits for an MCP client over stdio. Kept or Claude Desktop normally starts it through the client JSON configuration.

---

## Connecting Clients via JSON

### Option A: Kept

Use the template in [clients/kept/mcp-config.example.json](clients/kept/mcp-config.example.json) in Kept's MCP JSON settings:

```json
{
  "mcpServers": {
    "aithinkers-hr": {
      "command": "E:\\mhrms\\pulse-AI\\venv\\Scripts\\python.exe",
      "args": ["-m", "pulse_ai.main"],
      "env": {
        "PYTHONPATH": "E:\\mhrms\\pulse-AI\\backend\\src",
        "AITHINKERS_API_BASE_URL": "http://127.0.0.1:4000/api",
        "AITHINKERS_AUTH_TOKEN": "PASTE_YOUR_FIREBASE_BEARER_TOKEN_HERE"
      }
    }
  }
}
```

### Option B: Claude Desktop

Use [clients/claude-desktop/claude_desktop_config.example.json](clients/claude-desktop/claude_desktop_config.example.json) in `%APPDATA%\Claude\claude_desktop_config.json`, then quit Claude from the system tray and reopen it.

---

## Running Tests & Verification

Run the automated test suite:

```powershell
E:\mhrms\pulse-AI\venv\Scripts\python.exe -m unittest discover -s backend/tests -t backend -v
```

The PowerShell command above can also be used for a local startup smoke test.

## Demo Video

[▶ Watch MCP Server Demo](https://www.loom.com/share/509c65aacffc4a75b7f3dab0d4b5ba79)
