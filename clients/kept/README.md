# Kept MCP Integration

Use [mcp-config.example.json](mcp-config.example.json) inside Kept's MCP JSON configuration.

## Setup
1. Open **Kept** $\rightarrow$ MCP Server settings (JSON configuration).
2. Copy the `"aithinkers-hr"` server block from `mcp-config.example.json` into your Kept `mcpServers` JSON.
3. Replace `PASTE_YOUR_FIREBASE_BEARER_TOKEN_HERE` with a fresh Firebase ID token (without or with `Bearer ` prefix — both are supported), or leave `AITHINKERS_AUTH_TOKEN` in `backend/.env` and omit it from JSON.
4. Restart or reload Kept's MCP servers and ask:
   - `"What are the available leave types?"`
   - `"What is my leave balance?"`
