# Technical Research & Structure Decisions

## 1. Why MCP Server Instead of a Custom FastAPI + LangChain Chatbot
An earlier draft of `pulse-AI` (reflected in the legacy `README.md`) planned a standalone FastAPI server with LangChain and a custom JS/CSS widget. We shifted to an **MCP (Model Context Protocol) server** (`mcp>=2.0.0`) because:
- **Zero duplicated LLM orchestration:** Clients like **Kept** and **Claude Desktop** already handle intent parsing, multi-turn memory, and tool selection natively.
- **Pluggable JSON integration:** Adding `pulse-AI` to Kept or Claude Desktop only requires a single JSON MCP entry (`clients/kept/` and `clients/claude-desktop/`).
- **Comparable industry pattern:** Standard MCP servers (Anthropic official Python MCP SDK v2 `MCPServer`, `pyproject.toml` `src/` layout) separate configuration, HTTP API clients, and tool registrations cleanly so each tool is unit-testable without running an LLM.

## 2. Package Layout Choice (`src/` Layout)
- Follows PEP 517/518 Python `src/` layout inside `backend/src/pulse_ai/`.
- Prevents accidental imports from the repository root and cleanly separates source code (`backend/src/`), automated tests (`backend/tests/`), client configs (`clients/`), and docs (`docs/`).

## 3. Comparison with Other MHRM Repos in Workspace
- `mhrms_BE/thinkersnova_api` uses `architecture.md`, `.claude/`, and strict module boundaries.
- `pulse-AI` adopts the same separation of concerns (`docs/`, `backend/src/`, `backend/tests/`, `AGENTS.md`) tailored for local Python MCP.
