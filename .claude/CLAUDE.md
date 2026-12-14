# Claude Code / Claude Context Entry

Read [../AGENTS.md](../AGENTS.md) and the context hub in [../docs/](../docs/) before planning or editing files.

## Quick Rules
1. Follow the `backend/` + `clients/` + `docs/` + `infra/` layout defined in `AGENTS.md`.
2. Never duplicate `server.py` at the root. Entry point is `backend/src/pulse_ai/main.py` (`python -m pulse_ai.main`).
3. Never write logs to `stdout` (breaks MCP `stdio` JSON-RPC).
4. Update `docs/architecture.md` and `docs/known-issues.md` when contracts or behavior change.
5. Run `E:\mhrms\pulse-AI\venv\Scripts\python.exe -m unittest discover -s backend/tests -t backend` after every backend change.
