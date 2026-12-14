# Claude Desktop MCP Integration

## Setup
1. Open your Claude Desktop config file:
   - **Microsoft Store install (Windows):** `%LOCALAPPDATA%\Claude-Data\anthropicpbc.claude_fnn82j28hfe8t\claude_desktop_config.json` (or in Claude Desktop: **Settings $\rightarrow$ Developer $\rightarrow$ Edit Config**).
   - **Standard installer:** `%APPDATA%\Claude\claude_desktop_config.json`.
2. Copy the `"aithinkers-hr"` entry from [claude_desktop_config.example.json](claude_desktop_config.example.json).
3. Replace `PASTE_YOUR_FIREBASE_BEARER_TOKEN_HERE` with your active Firebase Bearer token (or omit `AITHINKERS_AUTH_TOKEN` to read it from `backend/.env`).
4. Fully quit Claude Desktop from the Windows system tray and reopen it so the updated config is loaded.
