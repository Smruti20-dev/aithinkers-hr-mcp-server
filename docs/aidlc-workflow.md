# AIDLC Workflow & Context Management Guide

This project follows an **AI-Driven Development Lifecycle (AIDLC)** control-hub workflow so context stays small, modular, and preserved across AI sessions.

## 1. Before Writing Code (Plan First)
1. Read `AGENTS.md` and `docs/architecture.md`.
2. If changing scope, endpoints, or folder structure, update `docs/vision-and-scope.md` or `docs/architecture.md` first.
3. Confirm one responsibility per file before creating new modules.

## 2. During Implementation (Small Traceable Steps)
1. Keep module changes scoped to one layer (`config.py`, `client.py`, or `tools/`).
2. Add or update unit tests under `backend/tests/` for every new tool or payload edge case.
3. Never commit `.env` or runtime logs (`logs/`, `*.log`).

## 3. Verification (Definition of Done)
1. Run all automated tests:
   ```powershell
   E:\mhrms\pulse-AI\venv\Scripts\python.exe -m unittest discover -s backend/tests -t backend -v
   ```
2. Verify MCP stdio handshake (`initialize` and `tools/list`) succeeds without stray `stdout` output.
3. Document any remaining limitations in `docs/known-issues.md`.
