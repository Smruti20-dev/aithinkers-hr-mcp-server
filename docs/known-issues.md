# Known Issues & Operational Notes

| Area | Symptom / Limitation | Current Handling / Workaround | Long-Term Fix Needed |
| :--- | :--- | :--- | :--- |
| **Firebase Auth Token Expiry** | `401 Unauthorized (auth/id-token-expired)` after 60 minutes | Refresh `AITHINKERS_AUTH_TOKEN` in `backend/.env` (or client JSON `env`) | Implement OAuth/service-account token exchange or client-passed token per user |
| **Backend `userId` UUID Requirement** | `GET /api/leaves/stats` rejects `AI/25-154` with `400 userId must be a UUID` | `get_leave_balance` automatically resolves the logged-in user's UUID via `GET /api/user/me` | Add an employee-code-to-UUID lookup endpoint in `aithinkers-api` for HR lookups of other employees |
| **Backend `ccEmails` Crash** | `LeavesService.create` throws `500` if `ccEmails` is omitted (`undefined.length`) | `apply_leave` always sends `"ccEmails": []` and `"halfDayLeaves": []` | Fix optional chaining in `aithinkers-api` (`createLeave.ccEmails?.length`) |
| **Local Backend Port** | `aithinkers-api` runs on port `4000`, while older configs used `:3000` | `config.py` reads `AITHINKERS_API_BASE_URL` (default `http://127.0.0.1:4000/api`) | Standardize environment configs across team |
